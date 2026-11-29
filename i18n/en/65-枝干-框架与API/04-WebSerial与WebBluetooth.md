---
title: "Web Serial and Web Bluetooth"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/04-WebSerial与WebBluetooth.md
---
# Web Serial and Web Bluetooth

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Browser] → leaf [Serial and BLE]
> ⬆️ Back: [Browser Device APIs: Overview and Security Model](01-浏览器设备API总览与安全模型.md)

These two APIs do not operate the USB protocol directly, but they are closely tied to USB peripheral development: Web Serial is the browser entry point for a **CDC-ACM virtual serial port** and for USB-to-serial bridge chips; Web Bluetooth is the browser entry point for **BLE GATT**, and is often used to build a web configurator for a wireless peripheral.

## Part 1 · Web Serial

### 1. Supported scope

| Item | Support |
|---|---|
| Ports | Serial ports the OS has already created: motherboard UARTs, CDC-ACM devices, bridge chips such as FTDI/CH34x/CP210x, Bluetooth RFCOMM serial ports |
| Capabilities | Byte-stream read/write (WHATWG Streams), baud rate/data bits/stop bits/parity/flow control, DTR/RTS/BREAK output signals, DCD/CTS/RI/DSR input signals |
| Browsers | Chromium desktop from 89; Chrome for Android: Bluetooth RFCOMM since 138, wired serial since 148 (depends on the Android system serial API; the first wave is only some devices) |
| Context | Window, DedicatedWorker |
| Specification | WHATWG Living Standard: <https://serial.spec.whatwg.org/> |

API surface (specification IDL summary): `navigator.serial.requestPort({filters, allowedBluetoothServiceClassIds})`, `getPorts()`; `SerialPortFilter { usbVendorId, usbProductId, bluetoothServiceClassId }`; `SerialPort.open({ baudRate, dataBits=8, stopBits=1, parity="none", bufferSize=255, flowControl="none" })` (only `baudRate` is required), `readable` / `writable`, `setSignals({dataTerminalReady, requestToSend, break})`, `getSignals()`, `getInfo()`, `close()`, `forget()`.

### 2. Architecture and implementation

```mermaid
flowchart TB
  JS["JS: port.open({baudRate:115200})<br/>port.setSignals<br/>({dataTerminalReady:true})"] --> DS["Device Service · SerialIoHandler"]
  DS --> W["Windows: CreateFile(\\\\.\\COMx)<br/>SetCommState / EscapeCommFunction"]
  DS --> P["macOS/Linux: open<br/>(/dev/cu.* or /dev/ttyACM*)<br/>termios tcsetattr / ioctl TIOCMSET"]
  W --> DRV["usbser.sys / bridge-chip vendor driver"]
  P --> DRV2["cdc_acm / AppleUSBCDC / bridge-chip driver"]
  DRV --> REQ["CDC class requests<br/>SET_LINE_CODING 0x20<br/>SET_CONTROL_LINE_STATE 0x22"]
  DRV2 --> REQ
  REQ --> FW["Device firmware CDC-ACM"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class JS host
    class DS,W,P os
    class DRV,DRV2 driver
    class REQ hw
    class FW device
```

The baud rate and other parameters in `open()` become CDC `SET_LINE_CODING` through the OS serial driver; `setSignals({dataTerminalReady})` becomes `SET_CONTROL_LINE_STATE` (request encoding is in [CDC-ACM](../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md)). Firmware often treats DTR being set as the signal that "the host has opened the serial port"; TinyUSB's `webusb_serial` example simulates that too.

### 3. Permissions and security model

User gesture + chooser + grant per origin; the permissions-policy feature name is `serial`. Chromium maintains a serial blocklist (Electron can turn it off with `disable-serial-blocklist`). Bluetooth serial ports: a custom RFCOMM service-class ID other than standard SPP must be listed in `allowedBluetoothServiceClassIds` before it appears in the chooser.

### 4. Platform differences and pitfalls

- **macOS uses `/dev/cu.*`** rather than `/dev/tty.*` (opening the latter waits for DCD).
- **Linux permissions**: the user must be added to `dialout` (the group name differs by distribution) or a udev rule must be configured.
- **ModemManager**: on some Linux distributions ModemManager actively probes a CDC-ACM device with AT commands when it is plugged in, which interferes with a custom protocol; exclude it with the udev property `ID_MM_DEVICE_IGNORE=1`.
- **A streaming read must keep being consumed**: not reading `readable` triggers backpressure, and data is dropped once `bufferSize` is full; before closing the port you must `reader.cancel()` and release the lock, otherwise `close()` errors.
- **USB disconnect**: `readable` ends with an error; listen for `disconnect` and reopen.

### 5. Sample code

```javascript
// Example: Web Serial line-protocol read and write (call this from a click callback)
const port = await navigator.serial.requestPort({ filters: [{ usbVendorId: 0x2e8a }] }); // example VID
await port.open({ baudRate: 115200 });
await port.setSignals({ dataTerminalReady: true });   // the firmware treats this as "connected"

const writer = port.writable.getWriter();
await writer.write(new TextEncoder().encode('version\r\n'));
writer.releaseLock();

const reader = port.readable.pipeThrough(new TextDecoderStream()).getReader();
let buf = '';
while (true) {
  const { value, done } = await reader.read();
  if (done) break;
  buf += value;
  const lines = buf.split('\n'); buf = lines.pop();
  for (const line of lines) console.log('RX:', line.trim());
}
```

## Part 2 · Web Bluetooth

### 1. Supported scope

| Item | Support |
|---|---|
| Role | The web page is a **GATT Client (Central)** and connects to a BLE peripheral |
| Capabilities | Scan and select, connect, discover services/characteristics/descriptors, read, write (with response/without response), notifications/indications |
| Platforms | Chrome needs no flag on Android, ChromeOS, macOS, or Windows (Windows 10 1703+ required); **Linux is only partly implemented and requires an experimental flag** |
| Specification | Web Bluetooth CG Draft Community Group Report: <https://webbluetoothcg.github.io/web-bluetooth/> |

Classic Bluetooth (BR/EDR) profiles are out of scope; `getDevices()` and `watchAdvertisements()` are still behind experimental flags (see implementation-status).

### 2. Architecture and implementation

```mermaid
flowchart TB
  JS["JS:<br/>navigator.bluetooth.requestDevice<br/>({filters:[{services:[uuid]}]})"] --> BP["Browser process<br/>Bluetooth chooser + GATT blocklist"]
  BP --> AD["device/bluetooth adaptation layer"]
  AD --> WIN["Windows: WinRT<br/>Windows.Devices.Bluetooth<br/>.GenericAttributeProfile"]
  AD --> MAC["macOS: CoreBluetooth"]
  AD --> LNX["Linux/ChromeOS: BlueZ (D-Bus)"]
  AD --> AND["Android: BluetoothGatt"]
  WIN & MAC & LNX & AND --> HCI["HCI → controller (commonly a USB Bluetooth adapter<br/>HCI over USB)"]
  HCI --> PER["BLE peripheral GATT Server"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class JS host
    class BP,AD,WIN,MAC,LNX,AND os
    class HCI hw
    class PER device
```

USB and BLE meet here: most Bluetooth controllers on a PC are USB Bluetooth controller-class devices (0xE0/0x01/0x01); see [Bluetooth controller class, HCI over USB](../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md).

### 3. Permissions and security model

- You **must list the service UUIDs you want to access** in `filters` or `optionalServices`; a service that is not listed is unavailable even after the connection.
- **GATT blocklist** (WebBluetoothCG/registries `gatt_blocklist.txt`):
  - Entire services blocked: `0x1812` **HID Service** (the original reason: "Direct access to HID devices like keyboards would let web pages become keyloggers"), `0xFFFD` (FIDO), and others;
  - Characteristics blocked: `0x2A25` serial-number string, `0x2A03`;
  - Writes only blocked: `0x2A02`, `0x2902` (CCCD, written by the browser itself), `0x2903`.
- Consequence: **HOGP keyboard/mouse configuration cannot be done through the HID service**. The firmware must open an extra vendor-defined 128-bit UUID service to carry the configuration characteristics (HOGP is in [HOGP](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md)).

### 4. Platform differences and pitfalls

- The Linux desktop build is unavailable by default; a product aimed at Linux users cannot rely on Web Bluetooth alone.
- Some GATT operations cannot run in parallel and must be serialized in the application.
- When the device is already paired by the OS as a HID peripheral, vendor services on the same connection are still accessible (the HID service itself is blocked).
- Characteristic writes have a length limit (constrained by ATT_MTU); large data must be fragmented. See [ATT and GATT](../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md).

### 5. Sample code

```javascript
// Example: Web Bluetooth connects to a vendor configuration service, writes a command, and subscribes to notifications
const SVC = '0000ff00-0000-1000-8000-00805f9b34fb';   // example: replace with your 128-bit vendor service UUID
const CMD = '0000ff01-0000-1000-8000-00805f9b34fb';
const EVT = '0000ff02-0000-1000-8000-00805f9b34fb';

const device = await navigator.bluetooth.requestDevice({
  filters: [{ namePrefix: 'MyMouse' }],
  optionalServices: [SVC],          // if it is not listed, there is no permission to access it
});
const server = await device.gatt.connect();
const svc = await server.getPrimaryService(SVC);
const evt = await svc.getCharacteristic(EVT);
await evt.startNotifications();
evt.addEventListener('characteristicvaluechanged', e =>
  console.log('notification', new Uint8Array(e.target.value.buffer)));
const cmd = await svc.getCharacteristic(CMD);
await cmd.writeValueWithResponse(new Uint8Array([0x01, 0x20, 0x03])); // example command
device.addEventListener('gattserverdisconnected', () => console.log('disconnected'));
```

## References

- Web Serial: <https://serial.spec.whatwg.org/> · Chrome docs <https://developer.chrome.com/docs/capabilities/serial>
- Chrome release notes: <https://developer.chrome.com/release-notes/138> · <https://developer.chrome.com/release-notes/148>
- Web Bluetooth: <https://webbluetoothcg.github.io/web-bluetooth/> · implementation status <https://github.com/WebBluetoothCG/web-bluetooth/blob/main/implementation-status.md> · GATT blocklist <https://github.com/WebBluetoothCG/registries/blob/master/gatt_blocklist.txt>
- USB CDC 1.2 and the PSTN subclass specification: <https://www.usb.org/document-library/class-definitions-communication-devices-12>
- Bluetooth Core specification (GATT): <https://www.bluetooth.com/specifications/specs/core-specification/>

## Related nodes

- [CDC-ACM virtual serial port](../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md) · [CDC specification-level request and notification tables](../20-枝干-设备类协议/CDC-通信设备类/03-CDC规范级-请求与通知全表.md)
- [ATT and GATT](../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) · [Standard UUID tables](../50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md)
- Serial on the Node side: [06-Nodejs生态-node-usb-node-hid-serialport](06-Nodejs生态-node-usb-node-hid-serialport.md)
