---
title: "WebUSB and Vendor-Specific Class (Vendor Class 0xFF / WinUSB / WebUSB)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md
---
# WebUSB and Vendor-Specific Class (Vendor Class 0xFF / WinUSB / WebUSB)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [vendor class/WebUSB]
> ⬆️ Parent: Branch [Device class], at the same level as sibling sub-branches such as [../HID-人机接口设备/00-HID概述与定位.md]; user-space access details are in [../../60-枝干-主机侧与实现/04-libusb与用户态访问.md]

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("WebUSB<br/>and the vendor-specific class"))
    Vendor-specific class: freedom and the cost
    An old representative: USB serial-bridge chips
    The WinUSB scheme: let<br/>Windows go driverless automatically
      MS OS 1.0 descriptors
      MS OS 2.0 descriptors
      Byte-level example
    WebUSB:<br/>the browser reaches a USB device directly
      Device-side declaration
      Host-side JavaScript API
      Security model
    libusb: driverless access on the desktop
    Comparison of driverless/low-driver schemes
    Practical points
```

## 1. Vendor-specific class: freedom and the cost

When a device does not fit any standard class, the interface can be declared as a **vendor-specific class**:

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0xFF | Vendor Specific |
| bInterfaceSubClass | Arbitrary | Defined by the vendor |
| bInterfaceProtocol | Arbitrary | Defined by the vendor |

**Freedom**: endpoint count/type, request semantics, and data format are entirely self-defined, and the firmware implementation cost is the lowest (one bulk OUT + one bulk IN is enough to do the job).

**The cost**: the operating system will not automatically bind any function driver — the vendor must supply a driver itself, or use the driverless mechanisms below. What the host side can see is only an "unknown device". Without a `VID:PID → driver` mapping, it can only wait for the user to install a driver.

## 2. An old representative: USB serial-bridge chips

The oldest army of vendor-class parts is the USB-to-serial bridge (UART bridge) chips. Each defines a private bulk protocol (register read/write + data stream) and relies on a kernel/vendor driver to expose a serial port:

| Chip | Vendor | Linux kernel driver | Notes |
|---|---|---|---|
| FT232 series | FTDI | ftdi_sio | An industry veteran. The protocol is private, and the driver has a large built-in PID table |
| CP210x | Silicon Labs | cp210x | A common small-package bridge. Configuration is stored in the chip |
| CH340/CH341 | WCH (Qinheng) | ch341 | A low-cost domestic bridge, used in large numbers on Arduino-compatible boards |
| PL2303 | Prolific | pl2303 | A veteran bridge; counterfeits have flooded the market in recent years, and new drivers block clones |

Contrast: if these chips were implemented with **CDC-ACM** (the Abstract Control Model of the USB communications device class), they could enumerate as a standard serial port, driverless, on all three major systems — the cost is that the firmware has to implement CDC's management/notification mechanism. The tradeoff between the two (private protocol + a driver table vs a standard class + driverless) is a miniature of this file's theme. CDC details are in [../CDC-通信设备类/](../CDC-通信设备类/).

## 3. The WinUSB scheme: let Windows go driverless automatically

Microsoft provides two generations of mechanism so a device can **declare in firmware** "please bind winusb.sys for me" (the generic USB client driver). The application accesses it through the WinUSB API, and the vendor ships zero drivers.

### 3.1 MS OS 1.0 descriptors

The first-generation mechanism has three parts:

1. **MS OS 1.0 string descriptor**: hung on string index **0xEE**, read automatically when the device is plugged into Windows:

```
bLength=0x12  bDescriptorType=0x03 (string)
qwSignature="MSFT100"(UTF-16LE: 4D 00 53 00 46 00 54 00 31 00 30 00 30 00)
bMS_VendorCode=0x01   bPad=0x00
```

2. **Extended Compat ID OS Feature Descriptor**: the host requests it through the vendor code in the manner of GET descriptor (wIndex=0x0004), and the function-level entry gives the compatible ID `"WINUSB"`;
3. **Extended Properties OS Feature Descriptor** (wIndex=0x0005): declares the registry property `DeviceInterfaceGUID` (REG_SZ) / `DeviceInterfaceGUIDs` (REG_MULTI_SZ, type 7), so an application can open the device interface by GUID.

### 3.2 MS OS 2.0 descriptors

The second-generation mechanism hangs on the Platform Capability of the **BOS descriptor**, avoiding some systems misreading the 0xEE string, and it supports more capability declarations:

- Platform capability UUID: `D8DD60DF-4589-4CC7-9CD2-659D9E648A9F` (Microsoft OS 2.0 Platform Capability ID);
- The host reads the descriptor set through the vendor code (MS OS 2.0 Descriptor Set, wIndex=0x0007). The set contains a header descriptor, configuration/function subsets, and feature entries: the **compatible ID entry** (type number in the MS OS 2.0 spec) declares `"WINUSB"`, and the **registry property entry** declares DeviceInterfaceGUID;
- The descriptor framework is based on the USB 2.0 BOS/platform-capability extension and belongs to the USB 2.1+ ecosystem (the BOS mechanism is in [../../10-树干-USB核心/07-描述符详解.md]).

The two generations can be implemented at the same time (new systems read 2.0, old systems fall back to 1.0). This is the standard practice of mainstream firmware libraries (such as TinyUSB, libopencm3, and ESP-IDF).

### 3.3 Byte-level example

Typical contents of an MS OS 1.0 Extended Compat ID descriptor (a single-interface device bound to WinUSB):

```
Header:  28 00 00 00                 ; dwLength = 0x28(40)
     00 01                          ; bcdVersion = 0x0100
     04 00                          ; wIndex = 0x0004 (Extended Compat ID)
     01                             ; bCount = 1 function entry
     00*7                           ; reserved
Entry: 00                            ; bFirstInterfaceNumber = 0
     00                             ; reserved
     57 49 4E 55 53 42 53 00        ; compatibleID = "WINUSB"
     00*8                           ; subCompatibleID = empty
```

The complete bytes of the 0xEE string descriptor (0x12 = 18 bytes in all):

```
12 03 4D 00 53 00 46 00 54 00 31 00 30 00 30 00 01 00
│  │  └─"MSFT100" UTF-16LE──────────────────────┘  │  └─bPad
│  └─string descriptor                              └─bMS_VendorCode=0x01
└─bLength
```

## 4. WebUSB: the browser reaches a USB device directly

**WebUSB** is a W3C/WHATWG-ecosystem proposal specification put forward by Google: it lets web-page JavaScript send and receive USB data directly under user authorization. The goal is "plug in the device → open a web page → configure/upgrade/debug", moving vendor tools (including DFU flashing; see [01-DFU固件升级.md]) into the browser.

### 4.1 Device-side declaration

WebUSB reuses the same BOS Platform Capability mechanism as MS OS 2.0, but uses its own capability UUID `3408B638-09A9-47A0-8BFD-A0768815B665`. The fields include:

| Field | Description |
|---|---|
| bcdVersion | 0x0100 |
| bVendorCode | Vendor request code (the host uses it to send two extra requests) |
| iLandingPage | Landing-page URL descriptor index (0 means none) |

The host then sends a **GET_URL** request with that vendor code (`bmRequestType=0xC0`, `bRequest=bVendorCode`, `wValue=` descriptor index, `wIndex=0x0002`), and the device returns a **URL descriptor** (`bDescriptorType=WEBUSB_URL=3`): `bScheme` is the scheme prefix (0x00=`http://`, 0x01=`https://`, 0xFF=the URL field is the complete URL), followed by a UTF-8 URL. The "allowed origins" list from the early draft has been removed from the current spec (request code 1 is now a reserved value). The byte-level layout and the firmware callback are in [../../65-枝干-框架与API/10-设备端框架与WebUSB固件桥接.md](../../65-枝干-框架与API/10-设备端框架与WebUSB固件桥接.md).

### 4.2 Host-side JavaScript API

```javascript
// Must be called from a user gesture (a click, and so on)
const device = await navigator.usb.requestDevice({
  filters: [{ vendorId: 0x2e8a, productId: 0x000a }]
});
await device.open();
await device.claimInterface(0);            // like libusb claim
await device.transferOut(0x01, data);      // bulk OUT
const res = await device.transferIn(0x81, 64); // bulk IN
await device.controlTransferOut({          // control transfer (vendor request)
  requestType: 'vendor', recipient: 'interface',
  request: 0x01, value: 0x00, index: 0
}, payload);
```

### 4.3 Security model

| Mechanism | Description |
|---|---|
| User gesture + chooser | `requestDevice` must be triggered by a click, and it pops up a device-chooser dialog for the user to tick explicitly |
| Origin binding | Permission is granted per website origin and persisted (`getDevices()` returns only devices this origin has already authorized). Even if a strange site knows the VID:PID, it cannot connect silently |
| Browser support | Implemented by the Chromium family (Chrome/Edge/Opera); not implemented by Firefox/Safari |
| Responsibility boundary | Protected interface classes cannot be claimed: 0x01 audio, 0x03 HID, 0x08 mass storage, 0x09 hub, 0x0B smart card, 0x0E video, 0x10 audio/video, 0xE0 wireless controller (WebUSB spec §6.4); there is also a USB blocklist by VID/PID |

## 5. libusb: driverless access on the desktop

libusb is a cross-platform user-space USB library. The interface-matching strategy for driverless access differs by system:

| Platform | Driverless condition |
|---|---|
| Linux | Direct access is possible as long as the device interface is not occupied by a kernel driver; if it is occupied, `detach_kernel_driver` can be used (a udev permission rule is needed to authorize an ordinary user) |
| Windows | The device needs to be bound to a WinUSB/libusb/winusb-compatible driver — exactly where the MS OS descriptors of section 3 are useful; existing devices can be rebound by hand with the Zadig tool |
| macOS | The system will not automatically load a driver for an unknown vendor class, so libusb can open it directly by nature |

libusb's API (open/claimInterface/bulk transfer) is highly isomorphic with WebUSB — WebUSB is essentially "libusb that entered the browser". Engineering details are in [../../60-枝干-主机侧与实现/04-libusb与用户态访问.md].

## 6. Comparison of driverless/low-driver schemes

| Scheme | How driverless | Throughput/latency | Firmware cost | Suitable scene |
|---|---|---|---|---|
| HID | Driverless on every platform | Limited by the report rate and endpoint polling (on the order of kilobytes per millisecond, far below bulk) | Needs a report descriptor | Configuration tools, low-rate sensing, sensor panels (see [../HID-人机接口设备/00-HID概述与定位.md]) |
| CDC-ACM | Driverless on Linux/macOS/Win10+ | Bulk-class throughput | Needs a CDC interface group implemented | Virtual serial port, log port, AT-command channel |
| WinUSB + MS OS descriptors | Driverless on Windows (other systems pair it with libusb) | Bulk-class | Small descriptor workload | Custom-protocol devices, production-test/debug tools |
| WebUSB | Driverless inside a Chromium browser | Bulk-class | BOS capability + vendor code | Web flashing/configurator, online oscilloscope |
| Vendor class + a proprietary driver | A driver must be installed | Unlimited (isochronous/high-speed large packets can be used) | The protocol is free, but driver development is expensive | High-throughput proprietary devices (capture cards, debuggers) |

Selection rule of thumb: **use a standard class if you can; when a custom protocol is truly required, add WinUSB descriptors + (optional) WebUSB capability**, so the same device is covered three ways: libusb on the desktop, WebUSB in the browser, and an OTG application on a phone.

## 7. Practical points

- The 0xEE string descriptor is "superfluous" to non-Windows systems. Some Linux tools print it as garbage — that is normal.
- The compatible-ID entry of MS OS 2.0 is **function-level**. It must be hung correctly under the corresponding interface subset, otherwise Windows will only bind the device-level default driver.
- WebUSB `claimInterface` is mutually exclusive with a kernel driver: if the device is occupied by a CDC/HID kernel driver, the browser cannot claim it. When designing firmware, set the WebUSB interface to 0xFF.
- The landing page is only a link the browser MAY prompt the user to visit (the spec's word is MAY). It does not constitute any access authorization; web access to the device always requires the user to authorize it in the chooser. Before release, test the descriptors with `chrome://usb-internals`.

## Related nodes

- [../../60-枝干-主机侧与实现/04-libusb与用户态访问.md]（libusb engineering details）
- [../../10-树干-USB核心/07-描述符详解.md]（BOS/platform capability/string descriptors）
- [../../10-树干-USB核心/08-枚举流程与标准请求.md]（vendor control requests）
- [01-DFU固件升级.md]（one of WebUSB's killer applications）
- [../HID-人机接口设备/00-HID概述与定位.md]（comparison of driverless schemes）
- [../CDC-通信设备类/](../CDC-通信设备类/)（the driverless alternative to a serial bridge）
