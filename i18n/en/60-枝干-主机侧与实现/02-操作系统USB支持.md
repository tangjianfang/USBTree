---
title: "Operating System USB Support"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/02-操作系统USB支持.md
---
# Operating System USB Support

> 🌿 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Back: [../10-树干-USB核心/02-体系架构与分层模型.md](../10-树干-USB核心/02-体系架构与分层模型.md)

The USB subsystems of the three desktop systems plus Android are each their own design, but they all follow the same layered skeleton (see [Host Controller Stack Overview](01-主机控制器栈全景.md)). This article walks through each platform's key components, driver-binding mechanism, and toolchain as they are used in current mainstream practice.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Operating System USB Support"))
    Windows
      Driver-model evolution
      Device installation and driver-binding rules
      Device Manager error-code lookup
      Writing a USB driver with WDF
    Linux
      Kernel component map
      udev rules: permissions and names
      Driver bind and unbind
      The Gadget stack: Linux<br/>becomes a USB device
    macOS
    Android
    Four-platform capability comparison
```

## 1. Windows

### 1.1 Driver-model evolution

| Stage | Stack shape | Key components | Notes |
|---|---|---|---|
| XP–7 | WDM USB 2.0 stack | `usbport.sys` (USB core) + `usbuhci.sys`/`usbohci.sys`/`usbehci.sys` + `usbhub.sys` | One miniport driver per HCI class, minidriver style |
| 8 onward | Native USB 3.0 stack | `usbxhci.sys` + **UCX (USB Host Controller Extension, `ucx01000.sys`)** + `usbhub3.sys` | UCX is an HCI-independent controller extension. A vendor controller driver only has to talk to UCX. Microsoft has shipped built-in xHCI support since Win8 |
| 10 onward | User-mode framework WinUSB matures | `winusb.sys` (kernel) + `winusb.dll` (user-mode API) | The preferred way to reach a custom device without writing a kernel driver. On the device side, MS OS descriptors (WCID/MS OS 2.0) can bind automatically with no INF |
| 10 onward | USB dual-role and Type-C framework | Dual-role controller stack (URS) + USB connector management (UCM) + UCSI client | OTG/dual-role support for SoC platforms. UCSI (USB Type-C Connector System Software Interface) talks to the Type-C manager in the EC/retimer |

Current mainstream practice: custom devices all go through **WinUSB (user mode)**. When a vendor needs its own kernel functionality, write the driver in **KMDF**. If you only configure or collect data, do not touch the kernel at all.

### 1.2 Device installation and driver-binding rules

The Windows PnP manager matches drivers in the order "Hardware ID → Compatible ID":

- **Hardware ID** examples: `USB\VID_1234&PID_5678&REV_0100` (device level). Each interface of a composite device also generates `USB\VID_1234&PID_5678&MI_00`;
- **Compatible IDs** narrow by interface class: `USB\Class_03&SubClass_01&Prot_01` → `USB\Class_03` → `USB\`. Standard classes (HID/Mass Storage/printer/CDC-ACM on Win10+) hit a built-in driver this way (`hidusb.sys`, `usbstor.sys`, `usbprint.sys`, `usbser.sys`);
- A composite device is split by `usbccgp.sys` into several child devices by IAD/interface and each is installed separately. **A CDC composite device that lacks an IAD often fails to bind on Windows (code 10).** That is a device-firmware problem, not a system problem;
- The core sections of an INF: `[Manufacturer]`/`[Models]` (the match lines) plus the `Install` section (`AddReg` names the service, `CopyFiles` deploys files). On Win10+ a custom device is better served by a **MS OS 2.0 descriptor** on the device (a Platform Capability in the BOS) that declares compatibleID="WINUSB", for a **zero-INF** bind.

### 1.3 Device Manager error-code lookup

| Code | Meaning | Common causes and where to look |
|---|---|---|
| 10 | This device cannot start (CM_PROB_FAILED_START) | Driver does not match the device or descriptors (typical: CDC with no IAD, interface count does not match the INF), firmware suspends after configuration, driver start path fails |
| 28 | The drivers for this device are not installed | No INF matches: VID/PID is wrong, compatible IDs do not cover it, or an unsigned driver was blocked by policy |
| 43 | Windows has stopped this device because it has reported problems | The driver reported a fatal error or the device behaved abnormally (a protocol-level failure after enumeration). Common with bad firmware or unstable power |
| 1 | This device is not configured correctly | The INF configuration does not match the actual hardware |
| 19 | Registry information is corrupted or conflicting | Upper or lower filters have piled up. Uninstall the driver, delete the device, and reinstall |
| 22 | This device is disabled | Disabled by the user or by policy (the typical result of a Group Policy device-installation restriction; see [70/04](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)) |
| 45 | Currently, this hardware device is not connected to the computer | A ghost device left behind. Unplug and plug it back in and it disappears |

To see the real problem code: `Device Manager → Properties → General/Events`, or PowerShell: `Get-PnpDevice -InstanceId "USB\VID_1234*" | Format-List Problem,FriendlyName`.

### 1.4 Writing a USB driver with WDF

- **KMDF** (Kernel-Mode Driver Framework): the standard framework for a kernel USB driver. Core objects: `WDFUSBDEVICE` / `WDFUSBINTERFACE` / `WDFUSBPIPE`. Synchronous and asynchronous reads and writes are wrapped on top of `WDF_REQUEST_SEND_OPTIONS`. The **continuous reader** is the usual pattern for an interrupt endpoint: preallocate buffers so you do not allocate at high rate.
- **UMDF 2.x** (User-Mode Driver Framework): a user-mode driver that reaches the device through a WinUSB channel underneath. It is stable, and a crash does not take down the kernel. Prefer it when throughput requirements are modest.
- General advice: interrupt endpoints use the continuous reader; bulk uses queue parallelism depth to apply backpressure; control transfers use the framework USB Target API directly; debug with WPP tracing plus the `!wdfkd` debugger extension.

### 1.5 Toolchain

| Tool | Use | Notes |
|---|---|---|
| PnPUtil | `pnputil /enum-devices /connected`, export/import drivers, disable a device | The preferred command-line tool for bulk management |
| USBView | Tree view of every controller, hub, and device, plus descriptors | Ships with the WDK; open-source GUI equivalents exist |
| UsbTreeView (Uwe Sieber) | An enhanced USBView: speed, power, capabilities, re-enumeration | Free single file; a practical workhorse |
| Wireshark + USBPcap | Software-layer capture (Message Analyzer is retired; the official suggestion is the Wireshark ecosystem) | See [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md) |

## 2. Linux

### 2.1 Kernel component map

```
usbcore (USB core: usb_devices, hub events, driver matching)
 ├─ Host side: xhci-hcd / ehci-hcd / ohci-hcd / uhci-hcd (HCD layer)
 ├─ Hub driver hub.ko (kmalloc probe, port power management)
 ├─ Class drivers: usb-storage.ko / usbhid.ko / cdc-acm.ko / cdc_ether.ko / uvcvideo.ko ...
 ├─ Device side (gadget): libcomposite.ko + each function driver
 └─ User-space interface: usbfs (/dev/bus/usb/BB/DD) + /sys/bus/usb
```

- **usbcore**: device lifecycle (attach/configure/detach), URB submission, driver binding, bandwidth arbitration.
- **usbfs**: one node per device, `/dev/bus/usb/<bus>/<dev>`, which is libusb's backend. For high throughput, watch the `usbfs_memory_mb` memory cap (see [libusb and User-Space Access](04-libusb与用户态访问.md)).
- **sysfs**: nodes of the form `1-2.1` under `/sys/bus/usb/devices/` expose every descriptor field (`idVendor`, `bcdDevice`, `bMaxPower`, …), readable from a shell script.

### 2.2 udev rules: permissions and names

```
# /etc/udev/rules.d/99-mydevice.rules
# 1) Open serial-port permission and pin an alias (ATTRS walks up to the USB device node)
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", \
  MODE="0666", SYMLINK+="my_serial"

# 2) General: let the plugdev group access a specified USB device
SUBSYSTEM=="usb", ATTRS{idVendor}=="1234", ATTRS{idProduct}=="5678", \
  MODE="0660", GROUP="plugdev"

# 3) Deny access to a device except through sudo (security case; see 70/04)
SUBSYSTEM=="usb", ATTRS{idVendor}=="0781", MODE="0000"
```

Commands:

```bash
udevadm info --attribute-walk -n /dev/ttyUSB0   # Dump the full attribute chain, the basis for writing rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Matching rules: `SUBSYSTEM` selects the event type, and `ATTRS{}` (with an S) walks up to parent devices. After writing a rule, rehearse it with `udevadm test`.

### 2.3 Driver bind and unbind

```bash
# Show the current binding
lsusb -t                          # Tree: driver name, speed, bandwidth use
readlink /sys/bus/usb/devices/1-2/driver   # -> ../../../../../../bus/usb/drivers/usb-storage

# Unbind / rebind by hand (no replug)
echo 1-2 | sudo tee /sys/bus/usb/devices/1-2/driver/unbind
echo 1-2 | sudo tee /sys/bus/usb/drivers/usbserial/bind

# Add a new VID/PID to an existing driver (no code change or rebuild)
echo "1234 5678" | sudo tee /sys/bus/usb/drivers/usb-storage/new_id
```

### 2.4 The Gadget stack: Linux becomes a USB device

On the device side (UDC mode) the current mainstream is to build a composite device dynamically with **configfs + libcomposite**. Example: an HID mouse plus a CDC-ACM serial port.

```bash
sudo modprobe libcomposite
cd /sys/kernel/config/usb_gadget
mkdir g1 && cd g1

echo 0x1d6b > idVendor            # Linux Foundation
echo 0x0104 > idProduct           # Multifunction Composite Gadget
echo 0x0200 > bcdUSB              # USB 2.0
mkdir -p strings/0x409
echo "Demo Corp" > strings/0x409/manufacturer
echo "HID+CDC Demo" > strings/0x409/product
mkdir -p configs/c.1/strings/0x409
echo "hid+acm" > configs/c.1/strings/0x409/configuration
echo 100 > configs/c.1/MaxPower   # Unit is 2 mA → 200 mA

# Function 1: HID mouse
mkdir functions/hid.usb0
echo 1 > functions/hid.usb0/protocol      # 1=mouse
echo 1 > functions/hid.usb0/subclass      # 1=Boot
echo 8 > functions/hid.usb0/report_length
printf '\x05\x01\x09\x02\xa1\x01\x05\x09\x19\x01\x29\x03\x15\x00\x25\x01\x95\x03\x75\x01\x81\x02\x95\x01\x75\x05\x81\x01\x05\x01\x09\x30\x09\x31\x15\x81\x25\x7f\x75\x08\x95\x02\x81\x06\xc0\xc0' \
  > functions/hid.usb0/report_desc

# Function 2: CDC-ACM virtual serial port
mkdir functions/acm.usb1

ln -s functions/hid.usb0 configs/c.1/
ln -s functions/acm.usb1 configs/c.1/

UDC=$(ls /sys/class/udc | head -1)
echo "$UDC" > UDC                 # Bind the controller and start enumeration
```

The resulting device looks like a "composite device" on the host: a `/dev/ttyGS0` on the gadget side, plus an HID interface and a serial interface on the host. USB/IP and embedded applications depend heavily on this stack.

### 2.5 USB/IP: passing a device across machines

- Kernel modules `usbip-core.ko` plus the server `usbip-host.ko`, and the user-space `usbip` tool. On Linux the `usbipd` daemon shares a device; after a remote `usbip attach` the device appears as if it were local.
- **usbipd-win**: the server implementation on Windows, used mainly for **USB device passthrough into WSL2** (Windows shares it → `usbip attach` inside WSL). It is currently the most common cross-system passthrough scheme.

## 3. macOS

| Layer | Description |
|---|---|
| Framework | **IOKit** `IOUSBHostFamily` (IOUSBHostDevice/IOUSBHostInterface), replacing the old IOUSBFamily. Driver development uses **DriverKit (DEXT)**; kernel extensions (kexts) are being phased out |
| Viewing descriptors | `system_profiler SPUSBDataType`, `ioreg -p IOUSB -l`, and the graphical IORegistryExplorer (an Xcode tool) |
| Sandbox permission | A sandboxed app that touches USB needs the entitlement `com.apple.security.device.usb`, together with a usage-description string |
| Driver binding | The system binds from an IOKit matching dictionary (IOProviderMergeProperties / personalities). A custom device can use DriverKit `USBDriverKit`, or an app can talk to it directly through IOKit |
| Permission prompt | Recent macOS asks the user to authorize a newly attached USB device (especially cameras and audio) |

## 4. Android

- **USB Host API** (since Android 3.1): `UsbManager` enumerates devices → request permission (`requestPermission` plus a broadcast receiver) → `controlTransfer`/`bulkTransfer` on a `UsbDeviceConnection`, at interface granularity through `UsbInterface`/`UsbEndpoint`.
- Declarative matching: an intent-filter `android.hardware.usb.action.USB_DEVICE_ATTACHED` in the manifest plus `res/xml/device_filter.xml` (vendor-id/product-id) launches the app on insertion.
- **OTG (On-The-Go)**: for the phone to be the host you need an A-to-A adapter cable (an OTG cable), and the phone supplies VBUS on the device side. In the USB4/Type-C era this is done by DRP role swap (see the related chapters under [../30-枝干-接口与供电/](../30-枝干-接口与供电/)).
- A debug channel that does not need root: adb itself is a private protocol on a USB interface, a typical case of "USB multiplexing."

## 5. Four-platform capability comparison

| Capability | Windows | Linux | macOS | Android |
|---|---|---|---|---|
| Driverless user-space access | WinUSB / libusb | usbfs / libusb | IOKit / libusb | UsbDeviceConnection |
| Hotplug notification | WM_DEVICECHANGE / CFG registration | udev / netlink | IOKit notification | Broadcast ACTION_USB_DEVICE_* |
| Device side (gadget) | Limited (few manufacturer stacks beyond WCID) | Complete (configfs) | Rare | Some devices can enable it |
| Capture | USBPcap | usbmon | No native capture (see 70/01) | No native capture (root + kernel patch / hardware) |

## Related nodes

- [Host Controller Stack Overview](01-主机控制器栈全景.md): the hardware contract shared by every platform
- [Device-Side Firmware Stack](03-设备端固件栈.md): how the device side cooperates with enumeration and composite devices
- [libusb and User-Space Access](04-libusb与用户态访问.md): the cross-platform user-space access abstraction
- [../70-枝干-调试测试与安全/04-USB安全与BadUSB.md](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md): device-admission control on the platform side
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): the standard-request sequence the OS runs during enumeration
