---
title: "Web Configurator Case Study: WebHID Peripheral Configuration and VIA/QMK"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/05-网页配置器案例-WebHID与VIA.md
---
# Web Configurator Case Study: WebHID Peripheral Configuration and VIA/QMK

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Browser] → leaf [Configurator design]
> ⬆️ Back: [WebHID in Detail](03-WebHID详解.md)

More and more keyboard, mouse, and headset vendors turn the "driver assistant" into a web page: plug in the device, open the URL, click "Connect," and you can remap keys, adjust DPI, set lighting, and update firmware. This article takes apart the design of that kind of **browser peripheral configurator**, and uses open-source **QMK Raw HID + VIA** as a checkable example.

## 1. Supported scope: what a web configurator can do

| Capability | Feasibility | Channel |
|---|---|---|
| Read and write configuration (DPI steps, report rate, key map, lighting) | ✅ | Feature reports, or input/output reports, on a WebHID vendor collection |
| Live status (battery, current DPI, key test) | ✅ | Input reports (`inputreport` event) |
| Firmware update | ✅ conditional | After entering DFU/bootloader, finish with WebUSB (vendor interface or DFU class) or WebHID (HID bootloader) |
| Wireless receiver + device pairing | ✅ conditional | The receiver exposes a vendor HID collection, and the protocol forwards to the wireless side |
| Background residency, switching configuration by foreground application | ❌ | Closing the page disconnects; the only option is to write the configuration into on-device storage |
| Access reports of the mouse/keyboard collection itself | ❌ | Blocked by the WebHID blocklist |

## 2. Architecture and implementation

```mermaid
sequenceDiagram
    autonumber
    %% size: large — one complete configurator interaction
  participant U as User
  participant P as Web configurator
  participant B as Browser (WebHID)
  participant OS as OS HID class driver
  participant FW as Device firmware (vendor TLC 0xFFxx)
  U->>P: Click "Connect"
  P->>B: requestDevice({filters:<br/>[{vendorId, usagePage:0xFF00}]})
  B->>U: Device chooser
  U->>B: Select the device
  B-->>P: HIDDevice (collections already parsed)
  P->>B: open()
  P->>B: sendFeatureReport(id, [CMD_GET_DPI,...])
  B->>OS: HidD_SetFeature / HIDIOCSFEATURE
  OS->>FW: SET_REPORT(Feature) control transfer
  P->>B: receiveFeatureReport(id)
  B->>OS: HidD_GetFeature / HIDIOCGFEATURE
  OS->>FW: GET_REPORT(Feature)
  FW-->>P: [STATUS_OK, dpi_lo, dpi_hi,...]
```

### Design point 1: put the configuration channel in its own vendor top-level collection

In the report descriptor, the keyboard/mouse function collection (Generic Desktop / Mouse) and the configuration collection **must be separate top-level collections** (they may share one interface, or be separate interfaces). The configuration collection uses Usage Page 0xFF00–0xFFFF (the vendor-defined range specified by the HID Usage Tables). Then:

- The WebHID blocklist hits only the Mouse collection, and the configuration collection is usable;
- Windows will not treat the configuration collection as a system mouse and seize it, so a native tool and a web page can both open it shared;
- `requestDevice` filters on `usagePage`, and the chooser lists only configurable devices.

### Design point 2: feature reports vs input/output reports

| Approach | Advantages | Disadvantages | Examples |
|---|---|---|---|
| **Feature reports** (SET/GET_REPORT Feature, on the control endpoint) | Request and response are naturally paired; no extra interrupt endpoint; they do not mix with the input stream | Every round trip is one control transfer; the firmware must have the data ready before GET | Most commercial mouse/headset configuration protocols |
| **Output + input reports** (interrupt OUT/IN endpoints) | High throughput; the device can report on its own | Request and response must be paired by a protocol field; events are mixed into the input stream | QMK Raw HID / VIA |

### Design point 3: a suggested protocol frame

```text
Example: a 64-byte feature report (Report ID 0x05)
Byte 0      : Report ID (present only in a native API buffer; WebHID passes it as a separate argument)
Byte 1      : transaction ID (the host increments it; the device echoes it unchanged, to detect loss or reordering)
Byte 2      : command class (0x01=system 0x02=DPI 0x03=lighting ...)
Byte 3      : command ID
Byte 4      : status (the host sends 0x00; the device returns 0x01=busy 0x02=success 0x03=failure 0x04=unsupported)
Byte 5      : payload length N
Byte 6–6+N : payload
Last 1 byte : checksum (XOR or CRC8)
```

This is the shared shape of many vendor-private protocols: a "request–busy–done" three-state machine + a transaction ID + a checksum. If the firmware needs a slow operation after receiving SET (writing Flash), GET returns "busy" first, and the host polls until "success."

## 3. Worked example: QMK Raw HID and VIA

After QMK firmware enables `RAW_ENABLE = yes`, it adds a separate HID interface (QMK docs: default Usage Page **0xFF60**, Usage **0x61**, changeable with `RAW_USAGE_PAGE`/`RAW_USAGE_ID`). In the QMK source `tmk_core/protocol/usb_descriptor.c`, that interface's report descriptor is: one Application collection, containing a 32-byte **input** report with Usage 0x62 and a 32-byte **output** report with Usage 0x63, **with no report ID**, and the interface has a pair of interrupt endpoints. The QMK docs are explicit: every report, in both directions, is a fixed `RAW_EPSIZE` (currently 32) bytes.

**VIA** (usevia.app) is the web configurator that runs on this Raw HID channel: the page opens the 0xFF60/0x61 collection through WebHID and sends and receives 32-byte messages under the VIA protocol. QMK `quantum/via.h` defines the command table, for example:

| Command | Value |
|---|---|
| `id_get_protocol_version` | 0x01 |
| `id_get_keyboard_value` / `id_set_keyboard_value` | 0x02 / 0x03 |
| `id_dynamic_keymap_get_keycode` / `set_keycode` | 0x04 / 0x05 |
| `id_custom_set_value` / `get_value` / `save` | 0x07 / 0x08 / 0x09 |
| `id_bootloader_jump` | 0x0B |
| `id_unhandled` | 0xFF |

(In the current source, `VIA_PROTOCOL_VERSION` is 0x000D.)

## 4. Permissions and security model

- A web page can access only the non-blocklisted collections of the one device the user selected in the chooser;
- Each origin is granted separately: the vendor deploys the configurator on a fixed domain, and the user only has to grant it the first time;
- **The firmware side must defend itself too**: any script on the page can send commands once it has the grant. Dangerous commands such as `bootloader_jump` and writing the serial number should require physical confirmation (a key combination) or signature verification. See [USB security and BadUSB](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md).

## 5. Platform differences

| Platform | Notes |
|---|---|
| Windows | A vendor collection can be opened shared by multiple processes: when the web configurator and the vendor's native client run at the same time they **contend for replies**, and the transaction ID in the protocol can recognize "this reply is not mine" |
| macOS | Some input collections need the "Input Monitoring" grant; a vendor collection usually does not |
| Linux | A hidraw udev rule is required; VIA and similar projects provide example rules in their docs |
| Android / iOS | No WebHID, so a web configurator is unavailable |

## 6. Limits and pitfalls

- **With multiple TLCs on one interface, report IDs must be globally unique**: the report ID is an interface-level namespace, and a configuration report ID cannot collide with the mouse input report ID.
- **Report length**: a USB full-speed interrupt endpoint is at most 64 bytes. A feature report can be longer (split across packets on a control transfer), but Windows strictly checks the buffer against the length in the descriptor.
- **Wireless receiver**: the link between receiver and device is a private radio protocol. The web page can talk only to the receiver's vendor collection, and the protocol must carry a "target device" field.
- **A firmware update** switches into bootloader mode. The device re-enumerates with a new VID/PID, and the page must call `requestDevice` **again** (the new device has no grant).

## 7. Practical code: a firmware-side template and the web-side call

Firmware side (example, a fragment of an HID report descriptor: mouse TLC + vendor configuration TLC, sharing one interface):

```c
// Example: two top-level collections in the same HID interface; report ID 0x01 is mouse input, 0x05 is a vendor feature
static const uint8_t hid_report_desc[] = {
  0x05, 0x01,        // Usage Page (Generic Desktop)
  0x09, 0x02,        // Usage (Mouse)            ← hits the WebHID blocklist
  0xA1, 0x01,        // Collection (Application)
  0x85, 0x01,        //   Report ID (1)
  0x09, 0x01,        //   Usage (Pointer)
  0xA1, 0x00,        //   Collection (Physical)
  0x05, 0x09, 0x19, 0x01, 0x29, 0x05, 0x15, 0x00, 0x25, 0x01,
  0x95, 0x05, 0x75, 0x01, 0x81, 0x02,             // 5 buttons
  0x95, 0x01, 0x75, 0x03, 0x81, 0x01,             // padding
  0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x16, 0x01, 0x80, 0x26, 0xFF, 0x7F,
  0x75, 0x10, 0x95, 0x02, 0x81, 0x06,             // X/Y, 16-bit relative
  0xC0,              //   End Collection
  0xC0,              // End Collection

  0x06, 0x00, 0xFF,  // Usage Page (Vendor Defined 0xFF00)  ← configuration channel
  0x09, 0x01,        // Usage (0x01)
  0xA1, 0x01,        // Collection (Application)
  0x85, 0x05,        //   Report ID (5)
  0x09, 0x02,        //   Usage (0x02)
  0x15, 0x00, 0x26, 0xFF, 0x00,
  0x75, 0x08, 0x96, 0x3F, 0x00,                   //   Report Size 8, Report Count 63
  0xB1, 0x02,        //   Feature (Data,Var,Abs)   → 63-byte payload + 1-byte report ID = 64
  0xC0               // End Collection
};
```

Web side: the complete DPI read/write flow is in [article 12, case 1](12-实战案例-外设控制七例.md).

## References

- QMK Raw HID documentation: <https://docs.qmk.fm/features/rawhid>
- QMK source (report descriptor and VIA command table): <https://github.com/qmk/qmk_firmware/blob/master/tmk_core/protocol/usb_descriptor.c> · <https://github.com/qmk/qmk_firmware/blob/master/quantum/via.h>
- VIA project: <https://github.com/the-via/app>
- WebHID specification and blocklist: <https://hid.spec.whatwg.org/> · <https://hid.spec.whatwg.org/blocklist.txt>
- HID Usage Tables (vendor-defined Usage Page 0xFF00–0xFFFF): <https://www.usb.org/hid>

## Related nodes

- [03-WebHID详解](03-WebHID详解.md) · [12-实战案例-外设控制七例](12-实战案例-外设控制七例.md)
- HID report design: [A complete report descriptor in practice](../20-枝干-设备类协议/HID-人机接口设备/11-实战完整报告描述符.md) · [Mouse in detail](../20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md)
- Firmware update: [DFU firmware update](../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md)
