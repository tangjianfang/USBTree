---
title: "WebUSB in Detail: libusb in the Browser"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/02-WebUSB详解.md
---
# WebUSB in Detail: libusb in the Browser

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Browser] → leaf [WebUSB]
> ⬆️ Back: [Browser Device APIs: Overview and Security Model](01-浏览器设备API总览与安全模型.md)

WebUSB moves the libusb-style model — "open the device → select a configuration → claim an interface → send and receive on endpoints" — into JavaScript unchanged. The device-side BOS declarations (landing page, platform capability) are in [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md) and [article 10](10-设备端框架与WebUSB固件桥接.md). This article is only the host-side API and implementation.

## 1. Supported scope

| Item | Support |
|---|---|
| Transfer types | Control (`controlTransferIn/Out`), bulk and interrupt (`transferIn/Out`, distinguished automatically by endpoint type), isochronous (`isochronousTransferIn/Out`) |
| Devices | Any device that **does not fall into a protected interface class** and is not on the USB blocklist; the most common case is a vendor-class interface 0xFF |
| Browsers | Chromium desktop + Chrome for Android; Firefox and Safari do not support it |
| Context | Window, Worker (specification `[Exposed=(Worker, Window)]`); `requestDevice()` is Window only |

### API surface (specification IDL summary)

| Object | Members |
|---|---|
| `navigator.usb` | `getDevices()`, `requestDevice({filters, exclusionFilters})`, `connect` / `disconnect` events |
| `USBDeviceFilter` | `vendorId`, `productId`, `classCode`, `subclassCode`, `protocolCode`, `serialNumber` |
| `USBDevice` | Descriptor fields (`vendorId`, `productId`, `deviceClass`, `usbVersionMajor`…, `configurations`); `open()`, `close()`, `forget()`, `selectConfiguration()`, `claimInterface()`, `releaseInterface()`, `selectAlternateInterface()`, `controlTransferIn()`, `controlTransferOut()`, `clearHalt()`, `transferIn()`, `transferOut()`, `isochronousTransferIn()`, `isochronousTransferOut()`, `reset()` |
| `USBControlTransferParameters` | `requestType` (`"standard"`/`"class"`/`"vendor"`), `recipient` (`"device"`/`"interface"`/`"endpoint"`/`"other"`), `request`, `value`, `index` |
| Result | `USBInTransferResult { data, status }`, `status` ∈ `"ok"` / `"stall"` / `"babble"` |

`requestType` + `recipient` + direction together are the SETUP packet's `bmRequestType` (see [Enumeration and standard requests](../10-树干-USB核心/08-枚举流程与标准请求.md)); `request`/`value`/`index` correspond to `bRequest`/`wValue`/`wIndex`, and `wLength` is given by the `length` of `controlTransferIn(setup, length)` or by the length of the OUT data.

## 2. Architecture and implementation

```mermaid
flowchart TB
    %% size: large — full architecture; splitting it would lose the cross-layer comparison
  JS["JS: device.transferIn(1, 64)"] --> BL["Blink USBDevice<br/>(state checks: opened /<br/>claimed / protected class)"]
  BL -->|"Mojo device.mojom.UsbDevice"| DS["Device Service · UsbService"]
  DS --> W["Windows backend<br/>SetupAPI enumeration + WinUSB<br/>WinUsb_ReadPipe /<br/>WinUsb_ControlTransfer"]
  DS --> M["macOS backend<br/>IOKit user-space USB interface"]
  DS --> L["Linux/ChromeOS backend<br/>usbfs: /dev/bus/usb/BBB/DDD<br/>ioctl USBDEVFS_SUBMITURB"]
  DS --> A["Android backend<br/>UsbManager / UsbDeviceConnection"]
  W --> HC["xHCI host controller"]
  M --> HC
  L --> HC
  A --> HC
  HC --> DEV["Device vendor-class interface 0xFF"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class JS host
    class BL,DS,W,M,L,A os
    class HC hw
    class DEV device
```

Key points:

1. **Windows**: the browser does not install a driver; it only opens a device interface already bound to **WinUSB**. If the device declares the MS OS 2.0 compatible ID `WINUSB`, Windows 8.1 and later bind it automatically and the user does nothing; otherwise it is recognized as an "unknown device" and a tool such as Zadig is needed to rebind it by hand — unacceptable for an end user.
2. **Linux**: it reads and writes the usbfs node directly. By default only root can write, so a udev rule is required (for example `TAG+="uaccess"` or `MODE="0660", GROUP="plugdev"`); if the interface is already bound by a kernel driver (such as `cdc_acm`), claim fails.
3. **macOS**: an interface already matched by a kernel driver (HID, audio, mass storage, and so on) cannot be claimed; a vendor-class interface has no kernel-driver match and can be used directly.
4. **The blocklist is checked in two places**: before the chooser lists devices (the USB device blocklist, matched by VID/PID/bcdDevice), and at `claimInterface()` (protected interface classes).

## 3. Permissions and security model

- User gesture + chooser + persistent grant per origin (the common parts are in [article 01](01-浏览器设备API总览与安全模型.md)).
- **Protected interface classes**: 0x01 Audio, 0x03 HID, 0x08 Mass Storage, 0x09 Hub, 0x0B Smart Card, 0x0E Video, 0x10 Audio/Video, 0xE0 Wireless Controller. The specification's reason is that these classes already have higher-level, more private APIs (WebHID, Web Audio, `getUserMedia`, WebAuthn, and so on). In a composite device only the protected interface cannot be claimed; the other vendor-class interfaces work as usual.
- **USB blocklist**: `blocklist.txt` in the `WICG/webusb` repository, matched by VID, PID, and a bcdDevice upper bound, mainly blocking security-key-class devices whose firmware can be rewritten.
- **Landing page**: the WebUSB platform capability in the device BOS may declare `iLandingPage`; the specification only says the UA **MAY** suggest that the user visit that URL when the device is attached. The "allowed origins" allowlist from early drafts of the specification has been removed; `bRequest`/`wIndex` encoding 1 is now a reserved value, and only `GET_URL = 2` remains.

## 4. Platform differences

| Platform | When the device is visible | Typical failure |
|---|---|---|
| Windows | The interface is bound to WinUSB | It shows up in the chooser, and `open()` reports `SecurityError`/`NetworkError`: usually WinUSB is not bound, or another process has it exclusively |
| macOS | The interface has no kernel driver | `claimInterface()` fails: the interface is taken by a system class driver |
| Linux | The usbfs node is writable, and the interface is not taken by a kernel driver | `open()` reports Access denied: missing udev rule |
| Android | Through the system USB permission dialog | The device needs OTG power; isochronous transfers depend on support underneath |

## 5. Limits and pitfalls

- **WebUSB is not a substitute for WebHID**: a HID interface is a protected class, and WebUSB cannot touch it; either use WebHID, or add an extra 0xFF interface in the firmware.
- **The length of `transferIn(length)` should be an integer multiple of the endpoint `wMaxPacketSize`**, otherwise a full packet from the other end produces `babble` (data overflow).
- **Short packets and ZLP**: when a bulk OUT sends data whose length is a multiple of the full packet, whether a zero-length packet is appended is decided by the host stack; the protocol layer is better off carrying its own length field.
- **Throughput**: every `transferIn` is one Mojo round trip. To fill high-speed bulk bandwidth you must **have several `transferIn` Promises in flight at once** (the equivalent of queueing multiple URBs in libusb); see the comparison in [article 12, case 4](12-实战案例-外设控制七例.md).
- **`reset()` triggers re-enumeration**. On some platforms the device object then becomes invalid, and you need to listen for `connect` and acquire it again.
- **Exclusive access**: the same interface can be claimed by only one process at a time; a browser tab and a native tool on the machine will contend with each other.

## 6. Practical code sample

```javascript
// Example: WebUSB enumerate → open → read the device descriptor (standard request) → vendor request → bulk send and receive
// Environment: an https or localhost page; call main() from a button's click callback
async function main() {
  const device = await navigator.usb.requestDevice({
    filters: [{ vendorId: 0xcafe }],          // example VID; replace it with your device
  });
  await device.open();
  if (device.configuration === null) await device.selectConfiguration(1);

  // 1) standard request GET_DESCRIPTOR(DEVICE): bmRequestType=0x80, bRequest=6, wValue=0x0100
  const dd = await device.controlTransferIn(
    { requestType: 'standard', recipient: 'device', request: 0x06, value: 0x0100, index: 0 },
    18,
  );
  console.log('bcdUSB=', dd.data.getUint16(2, true).toString(16), 'idVendor=', dd.data.getUint16(8, true).toString(16));

  // 2) find the first vendor-class interface and claim it
  const iface = device.configuration.interfaces.find(
    i => i.alternate.interfaceClass === 0xff);
  await device.claimInterface(iface.interfaceNumber);
  const epOut = iface.alternate.endpoints.find(e => e.direction === 'out' && e.type === 'bulk');
  const epIn  = iface.alternate.endpoints.find(e => e.direction === 'in'  && e.type === 'bulk');

  // 3) vendor control request (firmware-defined bRequest=0x01)
  await device.controlTransferOut(
    { requestType: 'vendor', recipient: 'interface', request: 0x01, value: 0, index: iface.interfaceNumber },
    new Uint8Array([0xaa]),
  );

  // 4) bulk loopback
  await device.transferOut(epOut.endpointNumber, new TextEncoder().encode('ping'));
  const r = await device.transferIn(epIn.endpointNumber, epIn.packetSize);
  console.log(r.status, new TextDecoder().decode(r.data));

  await device.releaseInterface(iface.interfaceNumber);
  await device.close();
}
```

Note that `endpointNumber` is the endpoint number **without the direction bit** (1, not 0x81). Direction is decided by calling `transferIn`/`transferOut` — this differs from the libusb habit of passing `0x81`, and it is the most common mistake when porting code.

## References

- WebUSB specification: <https://wicg.github.io/webusb/> (§4 device requirements, §6 device use, §7 blocklist, §8.1 permissions policy)
- USB blocklist: <https://github.com/WICG/webusb/blob/main/blocklist.txt>
- Chrome documentation *Access USB Devices on the Web*: <https://developer.chrome.com/docs/capabilities/usb>
- Microsoft OS 2.0 descriptors: <https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-os-2-0-descriptors-specification>
- Automatic WinUSB installation: <https://learn.microsoft.com/windows-hardware/drivers/usbcon/automatic-installation-of-winusb>

## Related nodes

- Firmware side: [10-设备端框架与WebUSB固件桥接](10-设备端框架与WebUSB固件桥接.md) · [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)
- Comparison: [07-C与C++-libusb与hidapi](07-C与C++-libusb与hidapi.md) (WebUSB and libusb correspond API for API)
- The isomorphic API on the Node side: [06-Nodejs生态-node-usb-node-hid-serialport](06-Nodejs生态-node-usb-node-hid-serialport.md)
