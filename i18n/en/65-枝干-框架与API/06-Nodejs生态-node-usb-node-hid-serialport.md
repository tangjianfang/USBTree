---
title: "The Node.js Ecosystem: node-usb, node-hid, and serialport"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/06-Nodejs生态-node-usb-node-hid-serialport.md
---
# The Node.js Ecosystem: node-usb, node-hid, and serialport

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Node.js] → leaf
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

Three packages are the de facto standards for USB peripherals in Node.js: **`usb` (node-usb)**, **`node-hid`**, and **`serialport`**. All three are N-API native addons, wrapping libusb, hidapi, and the per-platform serial APIs. Inside Electron they also have to be weighed against the WebUSB/WebHID/Web Serial that Chromium already ships.

## 1. Supported scope

| Package | Underneath | Capability | License |
|---|---|---|---|
| `usb` (node-usb/node-usb) | Bundled libusb | Control/interrupt/bulk (including async polling), hotplug `attach`/`detach`, a **WebUSB-compatible API** (`webusb`, `WebUSB`, `WebUSBDevice`) | MIT (the build product contains libusb, which is under LGPL) |
| `node-hid` (node-hid/node-hid) | Bundled hidapi | Enumeration, input/output/feature reports; two APIs, synchronous `HID.HID` and asynchronous `HID.HIDAsync` | MIT or X11 |
| `serialport` (serialport/node-serialport) | Per-platform serial APIs | Port enumeration, read/write, flow control, parsers (`ReadlineParser` and others) | MIT |

## 2. Architecture and implementation

```mermaid
flowchart TB
  subgraph Node["Node.js process"]
    JS1["usb: webusb.requestDevice /<br/>usb.on('attach')"]
    JS2["node-hid: HID.HIDAsync.open /<br/>sendFeatureReport"]
    JS3["serialport: new SerialPort<br/>({path, baudRate})"]
    NAPI["N-API native addon<br/>(prebuildify /<br/>prebuild prebuilt binaries)"]
  end
  JS1 --> NAPI
  JS2 --> NAPI
  JS3 --> NAPI
  NAPI --> LU["libusb<br/>Win: WinUSB/libusbK/UsbDk<br/>mac: IOKit · Linux: usbfs"]
  NAPI --> HA["hidapi<br/>Win: hid.dll · mac: IOHIDManager<br/>Linux: hidraw or libusb"]
  NAPI --> SP["Serial bindings<br/>Win: Win32 COM API · POSIX: termios"]
  LU --> K["Kernel USB stack"]
  HA --> K
  SP --> K
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class JS1,JS2,JS3,NAPI,LU,HA,SP os
    class K driver
```

- **N-API** lets one binary stay compatible across Node/Electron versions (node-hid README: "since node-hid is now based on NAPI"). `usb` packages prebuilt artifacts with `prebuildify`, so a normal `npm install` does not need a local compile.
- **Event-loop integration**: node-usb's async transfers and hotplug are driven by the libusb event thread, and callbacks return to the JS main thread; node-hid's `HIDAsync` puts every read and write on a work queue and runs them in order.
- **The WebUSB compatibility layer of the `usb` package** means the same `requestDevice → open → claimInterface → transferIn` code can be reused in the browser and in Node; `getWebUsb()` returns `navigator.usb` in the browser and the built-in implementation in Node.

## 3. Permissions and security model

A Node process has the current user's full OS permissions. There is no browser chooser and no blocklist:

- **Windows**: libusb needs the device bound to WinUSB (or libusbK/UsbDk). The node-usb README says that `LIBUSB_ERROR_NOT_SUPPORTED` usually means the WinUSB driver is missing; install it with Zadig, or call `usb.useUsbDkBackend()`.
- **Linux**: both the usbfs and hidraw nodes need udev rules. On Linux, node-hid can choose the backend with `HID.setDriverType('hidraw' | 'libusb')` (hidraw is the default).
- **macOS**: keyboard-class devices are constrained by privacy authorization. node-hid supports `{ nonExclusive: true }` to open non-exclusively (a macOS-only option).
- The node-hid README is explicit: **keyboards, mice, and barcode scanners, RFID readers, and similar devices that operate in keyboard mode are exclusively owned by the OS, and node-hid cannot read them.**

## 4. Platform differences

| Scenario | Windows | macOS | Linux |
|---|---|---|---|
| node-usb opens a vendor device | WinUSB is required | Usable directly | A udev rule is required; when a kernel driver holds the interface it detaches automatically (the WebUSB API enables `setAutoDetachKernelDriver` by default on non-Windows platforms) |
| node-hid backend | hid.dll | IOHIDManager | hidraw (default) / libusb |
| Hotplug | `usb.on('attach')` (node-usb's own implementation) | same as the cell to the left | same as the cell to the left |
| serialport path | `COM3` | `/dev/tty.usbmodem*` / `/dev/cu.*` | `/dev/ttyACM0` / `/dev/ttyUSB0` |

## 5. Limits and pitfalls

- **node-hid has no hotplug events.** The README specifically warns: repeatedly polling `HID.devices()` / `HID.devicesAsync()` triggers USB (and even Bluetooth) enumeration and slows down devices that are already communicating; use node-usb's `attach`/`detach` for hotplug detection, then open with node-hid. See [article 12, case 3](12-实战案例-外设控制七例.md).
- **The report ID byte**: the first byte of the array passed to `write()` and `sendFeatureReport()` must be the report ID (0x00 when the device does not use report IDs), so the array is 1 longer than the report; the return value is "bytes written + 1". The `length` of `getFeatureReport(reportId, length)` must also count the report ID byte.
- **`device.read()` and `on('data')` are mutually exclusive**: calling `read()` after a `data` listener has been registered fails.
- **Packaging**: when webpack/Vite bundles Electron, set `node-hid`, `usb`, and `serialport` as external (the node-hid README gives `externals: { "node-hid": 'commonjs node-hid' }`), and put the native `.node` file in the asar unpack directory.
- **Electron version jumps**: although N-API is compatible across versions, a missing prebuild falls back to a local node-gyp compile, so the CI image needs the compiler toolchain and, on Linux, the libudev development package.
- **Threads**: using the synchronous API of node-hid from multiple `worker_thread`s makes them wait on each other (there is an internal lock).

## 6. Electron: WebHID or node-hid?

| Dimension | Electron + WebHID (renderer process) | Electron + node-hid (main process / utility process) |
|---|---|---|
| Dependencies | No native module | A native `.node`, which must be packaged per platform/architecture |
| Blocklist | Inherits the Chromium blocklist by default; can be turned off with `disable-hid-blocklist` | No blocklist, but the OS exclusive-access rules still apply |
| Device selection | Must handle `select-hid-device` or `setDevicePermissionHandler` | Open directly by VID/PID/Usage |
| Hotplug | `connect`/`disconnect` events on `navigator.hid` | Needs node-usb alongside |
| Reuse on the web | The same code can be deployed as a web page | It cannot |
| Control of the layer underneath | Report-level operations only | Can obtain the path, interface number, and the raw descriptor from `hid_get_report_descriptor` |

The decision in detail, and the code, are in [article 12, case 7](12-实战案例-外设控制七例.md).

## 7. Practical code samples

```javascript
// Example: node-usb (WebUSB-compatible API) — run, in Node, code that is isomorphic with the browser
import { WebUSB } from 'usb';

const webusb = new WebUSB({ allowAllDevices: true });  // Node has no chooser; it lists every device directly
const devices = await webusb.getDevices();
const dev = devices.find(d => d.vendorId === 0xcafe);  // example VID
await dev.open();
await dev.selectConfiguration(1);
await dev.claimInterface(0);
const r = await dev.controlTransferIn(
  { requestType: 'standard', recipient: 'device', request: 0x06, value: 0x0100, index: 0 }, 18);
console.log('device descriptor', Buffer.from(r.data.buffer));
await dev.close();
```

```javascript
// Example: node-hid async API — find the vendor collection by Usage Page and read and write a feature report
import HID from 'node-hid';

const list = await HID.devicesAsync();
const info = list.find(d => d.vendorId === 0x1532 && d.usagePage === 0xff00); // example VID
const dev = await HID.HIDAsync.open(info.path);
await dev.sendFeatureReport([0x05, 0x01, 0x02, 0x01, 0x00, 0x00]); // first byte = report ID
const buf = await dev.getFeatureReport(0x05, 64);                    // length includes the report ID
console.log(buf);
dev.on('data', d => console.log('input', d));
dev.on('error', e => console.error(e));
```

```javascript
// Example: serialport line protocol
import { SerialPort, ReadlineParser } from 'serialport';

const ports = await SerialPort.list();
const p = ports.find(x => x.vendorId?.toLowerCase() === '2e8a'); // example VID (string form)
const port = new SerialPort({ path: p.path, baudRate: 115200 });
const parser = port.pipe(new ReadlineParser({ delimiter: '\n' }));
parser.on('data', line => console.log('RX', line));
port.write('version\r\n');
```

## References

- node-usb: <https://github.com/node-usb/node-usb> (README: WebUSB-compatible API, `usb.on('attach')`, `useUsbDkBackend()`, prebuildify)
- node-hid: <https://github.com/node-hid/node-hid> (README: `HIDAsync`, report ID as the first byte, hotplug advice, devices exclusively owned by the OS)
- serialport: <https://serialport.io/docs/> · <https://github.com/serialport/node-serialport>
- Node-API: <https://nodejs.org/api/n-api.html>
- Electron device access and native modules: <https://www.electronjs.org/docs/latest/tutorial/devices> · <https://www.electronjs.org/docs/latest/tutorial/using-native-node-modules>

## Related nodes

- The libraries underneath: [07-C与C++-libusb与hidapi](07-C与C++-libusb与hidapi.md)
- The isomorphic browser APIs: [02-WebUSB详解](02-WebUSB详解.md) · [03-WebHID详解](03-WebHID详解.md)
- Selection: [11-框架横向对比与选型指南](11-框架横向对比与选型指南.md)
