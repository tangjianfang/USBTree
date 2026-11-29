---
title: "Device-Side Frameworks and WebUSB Firmware Bridging"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/10-设备端框架与WebUSB固件桥接.md
---
# Device-Side Frameworks and WebUSB Firmware Bridging

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Device side] → leaf
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

Whether a host-side framework can be "plug and play" is largely decided by the **firmware**: whether the device declares a WebUSB platform capability, whether it carries an MS OS 2.0 descriptor so Windows binds WinUSB automatically, and whether the HID configuration collection sits on a vendor Usage Page. This article first sketches three device-side frameworks, then gives the complete descriptors that connect the firmware to a web page and to WinUSB.

## 1. A quick look at device-side frameworks

| Framework | Role | WebUSB / MS OS 2.0 support | Detail page |
|---|---|---|---|
| **TinyUSB** | A cross-chip USB device/host stack for MCUs | Provides the `TUD_BOS_WEBUSB_DESCRIPTOR` and `TUD_BOS_MS_OS_20_DESCRIPTOR` macros and the official `webusb_serial` example | [TinyUSB device firmware in practice](../60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md) |
| **Zephyr USB device_next** (the new device stack, UDC API) | The device stack built into the RTOS | The official `samples/subsys/usb/webusb` example: BOS + MS OS 2.0 + WebUSB, registering the vendor-request descriptor with `usbd_add_descriptor()` | [Device-side firmware stacks](../60-枝干-主机侧与实现/03-设备端固件栈.md) |
| **Linux USB Gadget (configfs)** | The Linux device side (an SoC acting as a USB device) | `os_desc/` (since kernel 3.16, the MS OS 1.0-style OS String extension); `webusb/` (**since kernel 6.3**, attributes `use`, `bcdVersion`, `bVendorCode`, `landingPage`) | [Linux Gadget and usbip in practice](../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) |

## 2. Architecture and implementation: how one device serves a web page, WinUSB, and native libraries at once

```mermaid
sequenceDiagram
    autonumber
  participant H as Host (Windows 8.1+/Chrome)
  participant D as Device firmware
  H->>D: GET_DESCRIPTOR(DEVICE)
  D-->>H: bcdUSB = 0x0210 (BOS is read only at ≥2.01)
  H->>D: GET_DESCRIPTOR(BOS)
  D-->>H: BOS: [WebUSB platform capability (bVendorCode=0x01, iLandingPage=1)]<br/>[MS OS 2.0 platform capability (bMS_VendorCode=0x02)]
  Note over H: Windows reads the MS OS 2.0 capability
  H->>D: 0xC0 bRequest=0x02 wValue=0<br/>wIndex=0x0007 (MS_OS_20_DESCRIPTOR_INDEX)
  D-->>H: Descriptor set: CompatibleID="WINUSB"<br/>+ DeviceInterfaceGUIDs
  Note over H: winusb.sys binds automatically, no INF, no user action
  Note over H: Chrome reads the WebUSB capability
  H->>D: 0xC0 bRequest=0x01 wValue=1<br/>wIndex=0x0002 (GET_URL)
  D-->>H: URL descriptor (bDescriptorType=3,<br/>bScheme=1 https://)
  Note over H: A web page / libusb / a WinUSB application can all open this interface directly
```

Key conditions:

1. **`bcdUSB` at least 0x0201** (0x0210 is commonly used). Only then does the host request the BOS descriptor (the BOS mechanism is in [Descriptors in detail](../10-树干-USB核心/07-描述符详解.md)).
2. **Each of the two platform capabilities uses its own vendor request code**: WebUSB's `bVendorCode` and MS OS 2.0's `bMS_VendorCode` may be the same or different, but the firmware must distinguish them by `wIndex`: WebUSB `GET_URL` has `wIndex = 2`; the MS OS 2.0 descriptor set has `wIndex = 7`.
3. **Windows queries OS descriptors only the first time it sees a given VID/PID/bcdDevice combination**, and caches the result in the registry at `HKLM\SYSTEM\CurrentControlSet\Control\usbflags\VVVVPPPPRRRR`. If you change the descriptors while iterating firmware and they do not take effect, either increment `bcdDevice` or delete that key and replug.

## 3. Byte-level descriptors

### 3.1 BOS (two platform capabilities, 57 bytes in total)

```text
Example: BOS descriptor
05 0F 39 00 02                         ; bLength=5, BOS, wTotalLength=0x0039, bNumDeviceCaps=2

; WebUSB Platform Capability (24 bytes, WebUSB specification §4.1)
18 10 05 00                            ; bLength=24, DEVICE CAPABILITY, PLATFORM, bReserved
38 B6 08 34 A9 09 A0 47 8B FD A0 76 88 15 B6 65   ; UUID {3408B638-09A9-47A0-8BFD-A0768815B665} (GUID little-endian byte order)
00 01                                  ; bcdVersion = 0x0100
01                                     ; bVendorCode = 0x01
01                                     ; iLandingPage = 1 (0 means no landing page)

; Microsoft OS 2.0 Platform Capability (28 bytes)
1C 10 05 00                            ; bLength=28, DEVICE CAPABILITY, PLATFORM, bReserved
DF 60 DD D8 89 45 C7 4C 9C D2 65 9D 9E 64 8A 9F   ; UUID {D8DD60DF-4589-4CC7-9CD2-659D9E648A9F}
00 00 03 06                            ; dwWindowsVersion = 0x06030000 (Windows 8.1)
A2 00                                  ; wMSOSDescriptorSetTotalLength = 0x00A2 (162)
02                                     ; bMS_VendorCode = 0x02
00                                     ; bAltEnumCode = 0
```

### 3.2 MS OS 2.0 descriptor set (single function, non-composite device, 162 bytes)

```text
Example: MS OS 2.0 descriptor set
0A 00 00 00 00 00 03 06 A2 00          ; set header: wLength=10, MS_OS_20_SET_HEADER_DESCRIPTOR(0x00), Win8.1, wTotalLength=162
14 00 03 00 57 49 4E 55 53 42 00 00    ; compatible ID: wLength=20, MS_OS_20_FEATURE_COMPATBLE_ID(0x03), "WINUSB\0\0"
00 00 00 00 00 00 00 00                ;          SubCompatibleID all zeros
84 00 04 00 07 00 2A 00                ; registry property: wLength=132, MS_OS_20_FEATURE_REG_PROPERTY(0x04),
                                       ;   wPropertyDataType=7 (REG_MULTI_SZ), wPropertyNameLength=42
44 00 65 00 76 00 69 00 63 00 65 00 49 00 6E 00 74 00 65 00 72 00
66 00 61 00 63 00 65 00 47 00 55 00 49 00 44 00 73 00 00 00   ; L"DeviceInterfaceGUIDs\0"
50 00                                  ; wPropertyDataLength = 80
; L"{xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx}\0\0" (38 characters + 2 terminators = 40 UTF-16 code units = 80 bytes; generate the GUID yourself)
```

For a composite device, insert a **configuration subset header** (`MS_OS_20_SUBSET_HEADER_CONFIGURATION`, 0x01) and a **function subset header** (`MS_OS_20_SUBSET_HEADER_FUNCTION`, 0x02, with `bFirstInterface` pointing at the vendor interface) after the set header, and put the compatible ID and the registry property inside the function subset. The TinyUSB `webusb_serial` example (CDC + vendor interface) uses exactly this layout, with a total length of 0xB2.

### 3.3 URL descriptor

```text
Example: URL descriptor (WebUSB specification §4.3.1)
13 03 01 65 78 61 6D 70 6C 65 2E 63 6F 6D 2F 63 66 67 2F
│  │  │  └─ "example.com/cfg/" (UTF-8, without the scheme prefix)
│  │  └─ bScheme: 0x00=http://  0x01=https://  0xFF=the URL field is the complete URL
│  └─ bDescriptorType = WEBUSB_URL (3)
└─ bLength = 3 + URL byte count
```

## 4. Firmware callback (TinyUSB style, example)

```c
/* Example: handle WebUSB GET_URL and the MS OS 2.0 descriptor-set request (based on the TinyUSB device API) */
#include "tusb.h"

enum { VENDOR_REQUEST_WEBUSB = 0x01, VENDOR_REQUEST_MICROSOFT = 0x02 };
#define WEBUSB_REQUEST_GET_URL      2   /* WebUSB specification: GET_URL */
#define MS_OS_20_DESCRIPTOR_INDEX   7

extern uint8_t const desc_ms_os_20[];   /* the 162 bytes from section 3.2 */
static const tusb_desc_webusb_url_t desc_url = {
  .bLength = 3 + sizeof("example.com/cfg/") - 1,
  .bDescriptorType = 3,                 /* WEBUSB_URL */
  .bScheme = 1,                         /* https:// */
  .url = "example.com/cfg/"
};

bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage, tusb_control_request_t const *req) {
  if (stage != CONTROL_STAGE_SETUP) return true;
  if (req->bmRequestType_bit.type != TUSB_REQ_TYPE_VENDOR) return false;

  switch (req->bRequest) {
    case VENDOR_REQUEST_WEBUSB:
      if (req->wIndex == WEBUSB_REQUEST_GET_URL && req->wValue == 1)
        return tud_control_xfer(rhport, req, (void *)(uintptr_t)&desc_url, desc_url.bLength);
      return false;                     /* any other index → STALL */
    case VENDOR_REQUEST_MICROSOFT:
      if (req->wIndex == MS_OS_20_DESCRIPTOR_INDEX) {
        uint16_t total; memcpy(&total, desc_ms_os_20 + 8, 2);
        return tud_control_xfer(rhport, req, (void *)(uintptr_t)desc_ms_os_20, total);
      }
      return false;
    default:
      return false;
  }
}
```

The equivalent Linux gadget configuration (configfs, example):

```bash
# Example: a Linux 6.3+ gadget enables the WebUSB landing page; os_desc supplies the MS OS 1.0-style OS String
G=/sys/kernel/config/usb_gadget/g1
echo 0x0210 > $G/bcdUSB
echo 1      > $G/webusb/use
echo 0x0100 > $G/webusb/bcdVersion
echo 0x01   > $G/webusb/bVendorCode
echo "https://example.com/cfg/" > $G/webusb/landingPage
echo 1      > $G/os_desc/use
echo 0x02   > $G/os_desc/b_vendor_code
echo MSFT100 > $G/os_desc/qw_sign
```

## 5. Permissions and security model (from the device side)

- Declaring a WebUSB capability in firmware **is not** granting a web page access: the browser still requires the user to select the device in the chooser; the landing page is only a link the UA "may" suggest.
- The interface class decides whether the browser can reach it: WebUSB can access only a non-protected-class interface (typically 0xFF), and WebHID can access only a non-blocklisted collection. **A function that needs to be reached from a web page must be placed in the right class/collection when the firmware is designed.**
- Dangerous commands (enter the bootloader, write the serial number, turn off write protection) should require physical confirmation, and should not rely only on host-side permission.

## 6. Platform differences

| Platform | WebUSB platform capability | MS OS 2.0 | Notes |
|---|---|---|---|
| Windows 8.1+ | Read by Chrome | Read by the system, which binds WinUSB automatically | MS OS 1.0 (the 0xEE string) as a fallback for older systems |
| macOS | Read by Chrome | Ignored | A vendor interface has no kernel driver and can be accessed directly |
| Linux | Read by Chrome | Ignored | A udev rule is still required |
| Android | Read by Chrome | Ignored | Through the system USB permission dialog |

## 7. Limits and pitfalls

- **When `bcdUSB = 0x0200`, the host does not read the BOS**: the most common reason "WinUSB did not install automatically."
- **Registry cache**: see point 3 of section 2.
- **A composite device that omits the function subset**: Windows applies the WINUSB compatible ID to the whole device, and the CDC/HID interface drivers disappear.
- **GUID byte order**: a UUID is stored in the descriptor in the little-endian GUID layout (the first three fields have their bytes reversed). Writing the string order directly makes the capability unrecognizable.
- **Length fields**: `wMSOSDescriptorSetTotalLength` must match the actual length of the descriptor set and the set header's `wTotalLength`, otherwise Windows gives up silently.

## References

- WebUSB specification §4 (device requirements, platform capability, GET_URL, URL descriptor): <https://wicg.github.io/webusb/>
- Microsoft OS 2.0 descriptor specification: <https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-os-2-0-descriptors-specification>
- Microsoft OS descriptor query and cache (usbflags/osvc): <https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-defined-usb-descriptors> · <https://learn.microsoft.com/windows-hardware/drivers/usbcon/usb-device-specific-registry-settings>
- Automatic WinUSB installation: <https://learn.microsoft.com/windows-hardware/drivers/usbcon/automatic-installation-of-winusb>
- TinyUSB `webusb_serial` example: <https://github.com/hathach/tinyusb/tree/master/examples/device/webusb_serial>
- Zephyr WebUSB example: <https://github.com/zephyrproject-rtos/zephyr/tree/main/samples/subsys/usb/webusb>
- Linux configfs gadget ABI (`os_desc`, `webusb`): <https://www.kernel.org/doc/Documentation/ABI/testing/configfs-usb-gadget>

## Related nodes

- [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md) (how MS OS 1.0/2.0 works)
- [02-WebUSB详解](02-WebUSB详解.md) · [12-实战案例-外设控制七例](12-实战案例-外设控制七例.md) (case 2)
- [Descriptors in detail](../10-树干-USB核心/07-描述符详解.md) · [Enumeration and standard requests](../10-树干-USB核心/08-枚举流程与标准请求.md)
- [Getting started with firmware development](../60-枝干-主机侧与实现/固件开发入门/00-固件开发入门索引.md) (a from-scratch path for device firmware: architecture, enumeration, descriptors, protocol-stack selection)
