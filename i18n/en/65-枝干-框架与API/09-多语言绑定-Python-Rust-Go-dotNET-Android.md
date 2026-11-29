---
title: "Multi-Language Bindings: Python, Rust, Go, .NET, Android, and Cross-Platform Frameworks"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/09-多语言绑定-Python-Rust-Go-dotNET-Android.md
---
# Multi-Language Bindings: Python, Rust, Go, .NET, Android, and Cross-Platform Frameworks

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Multi-language] → leaf
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

Most languages' USB/HID libraries are bindings to libusb, hidapi, or an OS native API. Once you know "who is underneath," you can predict its platform limits, driver requirements, and license. A few libraries (such as Rust's nusb and .NET's HidSharp) are pure implementations in that language that call OS APIs directly.

## 1. Supported scope and what is underneath

| Language | Library | Underneath | Transfers | License |
|---|---|---|---|---|
| Python | **pyusb** (`usb.core`) | Pluggable backends: libusb 1.0 / libusb 0.1 / OpenUSB | Control/bulk/interrupt/isochronous (depends on the backend) | BSD-3-Clause |
| Python | **hidapi** (PyPI package name `hidapi`, cython-hidapi, `import hid`, `hid.device()`) | Bundled hidapi | HID reports | One of three (GPLv3 / BSD / original HIDAPI license) |
| Python | **hid** (PyPI package name `hid`, a ctypes wrapper, `import hid`, `hid.Device`) | The hidapi shared library already installed on the system | HID reports | See the project repository |
| Python | **pyserial** (`serial.Serial`) | OS serial API | Serial | BSD-3-Clause |
| Rust | **rusb** | libusb (`libusb1-sys`) | Control/bulk/interrupt, hotplug | MIT |
| Rust | **nusb** | **Pure Rust**, calls OS APIs directly, and also supports WebUSB | Control/bulk/interrupt; async-first, does not depend on a particular runtime | Apache-2.0 or MIT |
| Rust | **hidapi** (hidapi-rs) | hidapi | HID reports | MIT |
| Go | **gousb** (google/gousb) | libusb (cgo) | Control/bulk/interrupt/isochronous | Apache-2.0 |
| .NET | **LibUsbDotNet** | libusb | Control/bulk/interrupt | LGPL-3.0 |
| .NET | **HidSharp** | Pure C#, native HID APIs of each platform | HID reports, serial | Apache-2.0 |
| .NET | **Device.Net** (includes Hid.Net / Usb.Net) | Native APIs of each platform (Windows/Android/UWP and others) | HID / USB | MIT |
| .NET | `System.IO.Ports` (official) | OS serial API | Serial | MIT (.NET runtime) |
| Java/Kotlin | **android.hardware.usb** (official SDK) | Android kernel usbfs | Control/bulk/interrupt (no isochronous transfer API) | Android SDK |
| C++/Qt | **QtSerialPort** (official module) | OS serial API | Serial | Qt license |
| Dart/JS | Flutter, React Native | No official USB module; community plugins wrap platform APIs | Depends on the plugin | Depends on the plugin |

**Qt has no official USB module**: Qt officially provides only Qt Serial Port and Qt Bluetooth; USB/HID means using libusb/hidapi directly or a community project. **Flutter / React Native** likewise have no official USB support. Community plugins mostly cover only Android (via `android.hardware.usb`) or serial, so check the platform matrix and maintenance status before you choose.

## 2. Architecture and implementation

```mermaid
flowchart LR
  subgraph Bind["Binding libraries"]
    PY["pyusb"] --> LU
    GO["gousb"] --> LU
    RU["rusb"] --> LU
    LD["LibUsbDotNet"] --> LU
    PH["Python hidapi / hid"] --> HA
    RH["hidapi-rs"] --> HA
  end
  subgraph Native["Pure implementations in the language itself"]
    NU["nusb (Rust)"]
    HS["HidSharp (C#)"]
    AU["android.hardware.usb (Java)"]
  end
  LU["libusb"] --> OS
  HA["hidapi"] --> OS
  NU --> OS
  HS --> OS
  AU --> OS["OS: WinUSB/HID.dll<br/>IOKit · usbfs/hidraw"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class NU,HS,AU host
    class PY,LU,GO,RU,LD,PH,HA,RH,OS os
```

- **A binding library** inherits every feature and every limit of the C library underneath: for example, pyusb, gousb, and rusb on Windows likewise need the device bound to WinUSB.
- The **nusb** README states how it differs from rusb/libusb: pure Rust, no libusb dependency; async-first but does not require a particular async runtime; no context object, and opening the first device starts a global event-loop thread; it is a thinner wrapper over OS APIs.
- **Android**'s USB Host API is governed by a system service: the app first gets the user's grant through `UsbManager.requestPermission()`, then `openDevice()` yields a `UsbDeviceConnection`; underneath is kernel usbfs.

## 3. Permissions and security model

| Platform/library | Where permission comes from |
|---|---|
| Desktop binding libraries | The same as libusb/hidapi: Windows driver binding, Linux udev, macOS kernel-driver occupancy and privacy authorization |
| Android | A runtime user-authorization dialog; or, in the manifest, configure `device_filter.xml` for the `android.hardware.usb.action.USB_DEVICE_ATTACHED` intent so the user picks the default app when the device is plugged in; the device must support the `android.hardware.usb.host` feature |
| HID devices on Android | The kernel `usbhid` is already bound; `force=true` in `claimInterface(intf, true)` disconnects the kernel driver and then claims the interface |

## 4. Platform differences and pitfalls

- **Python's two `hid` packages share a name and differ in API**: `pip install hidapi` gives cython-hidapi (`hid.device()`, a lowercase class; construct first, then `open(vid, pid)`); `pip install hid` gives the ctypes version (`hid.Device(vid, pid)` or `hid.Device(path=...)`, which needs the hidapi shared library installed on the system). The QMK documentation examples use the latter, and warn not to install the similarly named `pyhidapi` by mistake.
- **A missing pyusb backend**: if the libusb DLL cannot be found on Windows it raises `NoBackendError`. Put `libusb-1.0.dll` on PATH, or point at it with `usb.backend.libusb1.get_backend(find_library=...)`.
- **gousb depends on cgo**: cross-compilation needs the target platform's libusb and a C toolchain.
- **Android has no isochronous transfers**: `UsbDeviceConnection` has only `controlTransfer`, `bulkTransfer` (interrupt endpoints use it too), and the asynchronous `UsbRequest`; audio and video class devices need the NDK to operate the usbfs file descriptor itself (`getFileDescriptor()` can be handed to libusb's `libusb_wrap_sys_device`).
- **HidSharp**: the `GetFeature`/`SetFeature` buffer likewise starts with the report ID, and the length comes from `GetMaxFeatureReportLength()`.

## 5. Practical code samples

```python
# Example: pyusb reads the device descriptor and strings (standard requests)
import usb.core, usb.util

dev = usb.core.find(idVendor=0xcafe, idProduct=0x4000)   # example VID/PID
if dev is None:
    raise SystemExit("not found")
# bmRequestType=0x80 (IN|Standard|Device), bRequest=6 GET_DESCRIPTOR, wValue=(DEVICE<<8)|0
raw = dev.ctrl_transfer(0x80, 0x06, 0x0100, 0x0000, 18)
print("bLength", raw[0], "bcdUSB %04x" % (raw[2] | raw[3] << 8))
print("product:", usb.util.get_string(dev, dev.iProduct))
```

```python
# Example: the PyPI package hidapi (cython-hidapi) reads and writes a feature report
import hid
h = hid.device()
h.open(0x1532, 0x0001)                       # example VID/PID
h.send_feature_report([0x05, 0x01, 0x02])    # first byte = report ID
print(h.get_feature_report(0x05, 65))        # length includes the report ID
h.close()
```

```rust
// Example: nusb 0.2.x control transfer (adapted from nusb's official examples/control.rs)
use std::time::Duration;
use nusb::{transfer::{ControlIn, ControlType, Recipient}, MaybeFuture};

fn main() {
    let info = nusb::list_devices().wait().unwrap()
        .find(|d| d.vendor_id() == 0xcafe)            // example VID
        .expect("device not connected");
    let device = info.open().wait().unwrap();
    // On Windows, claim the interface first, then send the control request on the Interface
    let interface = device.claim_interface(0).wait().unwrap();
    let data = interface.control_in(ControlIn {
        control_type: ControlType::Vendor, recipient: Recipient::Interface,
        request: 0x01, value: 0, index: 0, length: 64,
    }, Duration::from_millis(100)).wait();
    println!("{data:?}");
}
```

```go
// Example: gousb sends a vendor control request
package main

import ("fmt"; "log"; "github.com/google/gousb")

func main() {
	ctx := gousb.NewContext()
	defer ctx.Close()
	dev, err := ctx.OpenDeviceWithVIDPID(0xcafe, 0x4000) // example VID/PID
	if err != nil || dev == nil { log.Fatal("open failed: ", err) }
	defer dev.Close()
	buf := make([]byte, 64)
	// rType 0xC0 = IN | Vendor | Device
	n, err := dev.Control(0xC0, 0x01, 0, 0, buf)
	fmt.Println(n, err, buf[:n])
}
```

```csharp
// Example: HidSharp reads and writes a feature report
using HidSharp;
var dev = DeviceList.Local.GetHidDevices(0x1532)            // example VID
            .First(d => d.GetMaxFeatureReportLength() > 0);
if (dev.TryOpen(out HidStream s)) using (s) {
    var buf = new byte[dev.GetMaxFeatureReportLength()];
    buf[0] = 0x05; buf[1] = 0x01;                            // [report ID, command]
    s.SetFeature(buf);
    Array.Clear(buf); buf[0] = 0x05;
    s.GetFeature(buf);
    Console.WriteLine(BitConverter.ToString(buf));
}
```

```kotlin
// Example: Android USB Host control transfer (must run in an Activity, after permission is granted)
val mgr = getSystemService(Context.USB_SERVICE) as UsbManager
val dev = mgr.deviceList.values.first { it.vendorId == 0xcafe }   // example VID
if (!mgr.hasPermission(dev)) {
    val pi = PendingIntent.getBroadcast(this, 0, Intent("com.example.USB_PERMISSION"),
                                        PendingIntent.FLAG_IMMUTABLE)
    mgr.requestPermission(dev, pi); return
}
val conn = mgr.openDevice(dev)
val buf = ByteArray(18)
// requestType 0x80, GET_DESCRIPTOR(DEVICE)
val n = conn.controlTransfer(0x80, 0x06, 0x0100, 0, buf, buf.size, 1000)
Log.i("usb", "read $n bytes, bcdUSB=%04x".format((buf[3].toInt() and 0xff shl 8) or (buf[2].toInt() and 0xff)))
conn.close()
```

## References

- pyusb: <https://github.com/pyusb/pyusb> (tutorial `docs/tutorial.rst`) · cython-hidapi: <https://github.com/trezor/cython-hidapi> · hid (ctypes): <https://github.com/apmorton/pyhidapi> · pyserial: <https://pyserial.readthedocs.io/>
- rusb: <https://github.com/a1ien/rusb> · nusb: <https://github.com/kevinmehall/nusb> (`examples/`) · hidapi-rs: <https://github.com/ruabmbua/hidapi-rs>
- gousb: <https://github.com/google/gousb> · <https://pkg.go.dev/github.com/google/gousb>
- LibUsbDotNet: <https://github.com/LibUsbDotNet/LibUsbDotNet> · HidSharp: <https://github.com/IntergatedCircuits/HidSharp> · Device.Net: <https://github.com/MelbourneDeveloper/Device.Net> · System.IO.Ports: <https://learn.microsoft.com/dotnet/api/system.io.ports.serialport>
- Android USB Host: <https://developer.android.com/develop/connectivity/usb/host> · <https://developer.android.com/reference/android/hardware/usb/UsbDeviceConnection>
- Qt Serial Port: <https://doc.qt.io/qt-6/qtserialport-index.html>
- QMK Raw HID (Python `hid` example): <https://docs.qmk.fm/features/rawhid>

## Related nodes

- Underneath: [07-C与C++-libusb与hidapi](07-C与C++-libusb与hidapi.md) · [08-操作系统原生API-Windows-macOS-Linux](08-操作系统原生API-Windows-macOS-Linux.md)
- Selection: [11-框架横向对比与选型指南](11-框架横向对比与选型指南.md)
- Python case: [12-实战案例-外设控制七例](12-实战案例-外设控制七例.md) (case 6)
