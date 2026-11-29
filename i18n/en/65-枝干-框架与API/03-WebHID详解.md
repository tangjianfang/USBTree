---
title: "WebHID in Detail: Report-Level Access and the Blocklist"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/03-WebHID详解.md
---
# WebHID in Detail: Report-Level Access and the Blocklist

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Browser] → leaf [WebHID]
> ⬆️ Back: [Browser Device APIs: Overview and Security Model](01-浏览器设备API总览与安全模型.md)

WebHID lets a web page talk to a HID device in units of **reports**: receive input reports, send output reports, and read and write feature reports. It does not touch endpoints, and it does not touch descriptor requests — those are done by the operating system's HID class driver. For anyone building a configuration client for a keyboard, mouse, headset, or gamepad, it is the standard path for "moving the driver assistant into the browser." The HID protocol itself is in [HID overview](../20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md).

## 1. Supported scope

| Item | Support |
|---|---|
| Devices | HID devices the OS has already enumerated. Both USB HID and Bluetooth HID (classic HID and HOGP, turned into HID devices by the OS Bluetooth stack) work |
| Report types | Input (`inputreport` event), output (`sendReport`), feature (`sendFeatureReport` / `receiveFeatureReport`) |
| Metadata | `collections`: the parsed report-descriptor tree (Usage Page, Usage, collection type, and each report's `HIDReportItem` fields) |
| Browsers | Chromium desktop from 89; **the Android version does not support it** |
| Context | Window, DedicatedWorker, ServiceWorker (specification `[Exposed=(DedicatedWorker, ServiceWorker, Window)]`); `requestDevice()` is Window only |
| Specification status | WHATWG Living Standard: <https://hid.spec.whatwg.org/> |

### API surface (specification IDL summary)

```text
navigator.hid
  getDevices() → Promise<sequence<HIDDevice>>
  requestDevice({ filters: [HIDDeviceFilter], exclusionFilters?: [HIDDeviceFilter] })
  events: connect / disconnect  (HIDConnectionEvent.device)

HIDDeviceFilter { vendorId, productId, usagePage, usage }

HIDDevice
  opened, vendorId, productId, productName, collections
  open() / close() / forget()
  sendReport(reportId, data)                // output report
  sendFeatureReport(reportId, data)         // feature report SET
  receiveFeatureReport(reportId) → DataView // feature report GET
  events: inputreport  (HIDInputReportEvent { device, reportId, data: DataView })
```

## 2. Architecture and implementation

```mermaid
flowchart TB
  JS["JS: device.sendFeatureReport<br/>(0x05, data)"] --> BK["Blink HIDDevice<br/>report-ID validity check · blocklist check"]
  BK -->|"Mojo device.mojom.HidConnection"| HS["Device Service · HidService<br/>(parses collections with<br/>HidReportDescriptor)"]
  HS --> WIN["Windows: hid_service_win<br/>SetupAPI enumerates GUID_DEVINTERFACE_HID<br/>HidD_GetPreparsedData / HidP_GetCaps<br/>HidD_SetFeature / HidD_GetFeature<br/>ReadFile/WriteFile (OVERLAPPED)"]
  HS --> MAC["macOS: hid_service_mac<br/>IOHIDManager<br/>IOHIDDeviceSetReport/GetReport"]
  HS --> LNX["Linux: hid_service_linux<br/>udev enumeration + /dev/hidrawN<br/>ioctl HIDIOCSFEATURE /<br/>HIDIOCGFEATURE<br/>read()/write()"]
  WIN --> CD["OS HID class driver<br/>(hidclass.sys /<br/>IOHIDFamily / hid-core)"]
  MAC --> CD
  LNX --> CD
  CD --> TR["Transport miniport<br/>USB: SET_REPORT/GET_REPORT<br/>control transfer + interrupt endpoint<br/>BT: HIDP / HOGP"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class JS host
    class BK,HS,WIN,MAC,LNX os
    class CD driver
    class TR hw
```

Principles:

1. **Feature reports travel on control transfers**: `sendFeatureReport` ultimately becomes the USB class request `SET_REPORT(Feature)`, and `receiveFeatureReport` becomes `GET_REPORT(Feature)` (class-request encoding is in [HID transfers and class-specific requests](../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)); input reports come from the interrupt IN endpoint; an output report goes out the endpoint when there is an interrupt OUT endpoint, otherwise the OS uses `SET_REPORT(Output)`.
2. **`collections` is parsed by the browser itself**: Chromium reads the report descriptor and parses it into `HIDCollectionInfo`. On Windows a device is split into multiple device interfaces by top-level collection (TLC); Chromium merges those TLCs of the same HID interface back into one `HIDDevice`, so the web page sees "one device, multiple collections."
3. **The blocklist granularity is the "report"**: specification §15 defines a "blocked report" — matched by VID, PID, report ID, report type, and the Usage Page/Usage of the top-level collection it belongs to. A call on a matched report is rejected with `NotAllowedError`; as long as the device still has other unmatched collections, the device itself can still be selected and opened.

## 3. Permissions and security model

Current rules of the specification blocklist (`https://hid.spec.whatwg.org/blocklist.txt`):

| Rule | Effect |
|---|---|
| `{usagePage:0xF1D0}` | Blocks FIDO/U2F security keys and leaves them to WebAuthn |
| `{usagePage:0x0001, usage:0x0002}` | Generic Desktop / Mouse top-level collection |
| `{usagePage:0x0001, usage:0x0006}` | Generic Desktop / Keyboard |
| `{usagePage:0x0001, usage:0x0007}` | Generic Desktop / Keypad |
| `{usagePage:0x0001, usage:0x0080}` | Generic Desktop / System Control |
| `{vendor:0x0b0e, usagePage:0xff00, reportId:0x05, reportType:"output"}` | One Jabra proprietary function |
| `{vendor:0x1d50, product:0x60fc}` | All of OnlyKey |

**When a rule does not specify `reportType`, input, output, and feature reports are blocked together.** The direct consequence: if a mouse implements DPI/report-rate configuration as a feature report inside the Mouse collection, a web page **can never get it**. The workable approach is to **open a separate top-level collection on a vendor-defined Usage Page (0xFF00–0xFFFF)** in the report descriptor to carry the configuration reports — that is why QMK/VIA uses 0xFF60; see [article 05](05-网页配置器案例-WebHID与VIA.md).

Chrome's documentation adds: Chrome checks the Usage of every top-level collection, and if it is a protected Usage (such as a generic keyboard or mouse), the site cannot send or receive any report defined in that collection; FIDO devices are blocked too. An Electron app can turn this layer off with the `disable-hid-blocklist` switch (see [article 01](01-浏览器设备API总览与安全模型.md)).

## 4. Report ID semantics (the easiest thing to get wrong when porting)

The specification says (§7.4 / §7.6):

- When the device **does not use** report IDs, `reportId` must be passed as 0; when it does use report IDs, 0 is reserved and must not be used. Passing the wrong value rejects with `TypeError`.
- The `data` of `sendReport` / `sendFeatureReport` **does not include** the report ID byte; the report ID is passed separately as the first argument.
- The `DataView` returned by `receiveFeatureReport` is "the data returned by the OS, as-is": the specification notes that **if the device uses report IDs, the first byte may be the report ID**. When parsing, first test `view.getUint8(0) === reportId` and then decide the offset.
- The `data` of an `inputreport` event does not include the report ID; the report ID is in `event.reportId`.

Compared with native libraries (details in [article 12, case 5](12-实战案例-外设控制七例.md)): in the buffers of HID.dll and hidapi, **byte 0 is the report ID** (filled with 0 when there is no report ID), and the length must be 1 larger.

## 5. Platform differences

| Platform | Behavior |
|---|---|
| Windows | Keyboard and mouse TLCs are opened exclusively by the system; a native program can open them only with zero access rights; other TLCs are shared. HID report length is padded to `FeatureReportByteLength` and the other lengths from `HidP_GetCaps` |
| macOS | Goes through IOHIDManager; some keyboard-class devices require the user to authorize the browser under "Privacy & Security → Input Monitoring" |
| Linux | Accesses `/dev/hidrawN`, root-only by default, so a udev rule is required; hidraw is not exclusive, and multiple processes can all read the same input report |
| ChromeOS | permission_broker opens the hidraw node on behalf of the browser |
| Bluetooth HID | Presented as a HID device through the OS Bluetooth stack, and WebHID works as usual; the same device's GATT HID service is blocked in Web Bluetooth |

## 6. Limits and pitfalls

- **No Android support**; on mobile you can only use Web Bluetooth (and the HID service is blocked) or a native app.
- **You cannot send arbitrary control requests**: reading a string descriptor, switching into DFU, and other non-HID requests are beyond WebHID; they need a WebUSB vendor interface.
- **Report length is fixed**: you must send exactly the length declared in the report descriptor. Too short and the OS pads with zeros or reports an error; too long and it fails outright.
- **Feature-report round-trip latency**: every GET/SET is one control transfer. If the firmware prepares the GET data only after the SET, add a "busy" bit or polling to the protocol, and do not assume the operation finished synchronously.
- **A multi-TLC device appears only once in the chooser**: filtering `filters` by `usagePage` is enough to make the chooser list only devices that have a vendor collection, so the user does not pick the same-named "keyboard" entry by mistake.

## 7. Practical code sample

```javascript
// Example: WebHID opens a vendor configuration collection, reads and writes a feature report, and listens for input reports
// Assume the firmware defines a 64-byte feature report with Report ID 0x05 in the top-level collection at Usage Page 0xFF00 / Usage 0x01
const VENDOR_PAGE = 0xff00;

export async function connect() {                      // call this from a click callback
  const [device] = await navigator.hid.requestDevice({
    filters: [{ vendorId: 0x1532, usagePage: VENDOR_PAGE }], // example VID
  });
  if (!device) throw new Error('user cancelled');
  if (!device.opened) await device.open();

  // confirm from collections that the feature report exists, instead of hardcoding the report ID
  const cfg = device.collections.find(c => c.usagePage === VENDOR_PAGE);
  console.log('feature report ids =', cfg.featureReports.map(r => r.reportId));

  device.addEventListener('inputreport', e => {
    console.log(`IN id=${e.reportId}`, new Uint8Array(e.data.buffer));
  });
  return device;
}

export async function getFeature(device, reportId) {
  const view = await device.receiveFeatureReport(reportId);
  let bytes = new Uint8Array(view.buffer, view.byteOffset, view.byteLength);
  if (bytes[0] === reportId) bytes = bytes.subarray(1);  // specification: the first byte may be the report ID
  return bytes;
}

export async function setFeature(device, reportId, payload /* Uint8Array, not including the report ID */) {
  await device.sendFeatureReport(reportId, payload);
}
```

## References

- WebHID specification: <https://hid.spec.whatwg.org/> (§6 HID interface, §7 HIDDevice, §15 blocklist, §16.1 permissions policy)
- HID blocklist: <https://hid.spec.whatwg.org/blocklist.txt>
- Chrome documentation *Connecting to uncommon HID devices*: <https://developer.chrome.com/docs/capabilities/hid>
- USB HID 1.11 specification and HID Usage Tables: <https://www.usb.org/hid>
- Linux hidraw: <https://docs.kernel.org/hid/hidraw.html>

## Related nodes

- [05-网页配置器案例-WebHID与VIA](05-网页配置器案例-WebHID与VIA.md) · [12-实战案例-外设控制七例](12-实战案例-外设控制七例.md)
- HID protocol: [Report descriptors and Item encoding](../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md) · [Usage system and collections](../20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md) · [Mouse in detail](../20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md)
- Native comparison: [08-操作系统原生API-Windows-macOS-Linux](08-操作系统原生API-Windows-macOS-Linux.md)
