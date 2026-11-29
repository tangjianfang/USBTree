# Architecture document: the Linux USB stack (host, HID, gadget, and virtual USB)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `docs.kernel.org (pages marked Linux 7.4.0-rc4); torvalds/linux master` ｜ Last checked: 2026-11-28 ｜ Scope: `docs.kernel.org/driver-api/usb, docs.kernel.org/usb, docs.kernel.org/hid, drivers/usb` ｜ lang: en

## Overview

Linux uses one in-kernel USB stack to cover the host side (usbcore + HCD), the HID subsystem, and the device side (the gadget framework): a new device’s default autosuspend delay is **2 seconds**, USB/IP uses TCP **3240**, and `/dev/uhid`, ConfigFS, and dummy_hcd can all create a “real” device with no hardware. The reader is an engineer who knows Windows WinUSB/KMDF/hidclass and wants to study virtual USB and drivers. Sources are limited to kernel.org documentation and the torvalds/linux source, plus the official sites of libusb, systemd, BlueZ, and Wireshark.

**TL;DR**

- Host side: a URB goes through usbcore to the HCD; user space uses usbfs/libusb or hidraw.
- Virtual HID uses uhid, a virtual device uses ConfigFS + dummy_hcd, and network export uses USB/IP.
- Raw Gadget is officially positioned for debugging and fuzzing; production uses FunctionFS.
- Protocol messages and the item-by-item definitions of ConfigFS/FunctionFS/Raw Gadget are in [06-linux-virtual-usb.md](06-linux-virtual-usb.md). This document covers only stack structure and tradeoffs.

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

Content marked **to be verified** could not be confirmed from an official source. Do not cite it as fact.

## Key Facts (verified)

| # | Fact | Value / notes | Source |
|---|---|---|---|
| 1 | Basic unit of host-side I/O | URB (USB Request Block), executed by the HCD | [L1] |
| 2 | usbfs device node | `/dev/bus/usb/BBB/DDD` (bus number/device number), accessed through `USBDEVFS_*` ioctls, such as `USBDEVFS_CLAIMINTERFACE` | [L1] |
| 3 | Default autosuspend delay for a new device | `usbcore.autosuspend=` defaults to **2 seconds** | [L2][L16] |
| 3.2 | Default autosuspend delay for a new device | sysfs `power/autosuspend_delay_ms` defaults to 2000 | [L2][L16] |
| 3.3 | Default autosuspend delay for a new device | A negative value means do not autosuspend | [L2][L16] |
| 4 | quirks kernel-parameter format | `usbcore.quirks=VID:PID:Flags`, VID/PID are 4 hex digits, Flags are letters (for example `b`=RESET_RESUME, `g`=DELAY_INIT), comma-separated | [L16] |
| 5 | hidraw node and key ioctls | `/dev/hidrawN`; `HIDIOCGRDESCSIZE`/`HIDIOCGRDESC` read the report descriptor, `HIDIOCSFEATURE`/`HIDIOCGFEATURE` send and receive Feature reports | [L8] |
| 6 | uhid (user-space HID transport driver) | Character device `/dev/uhid`; open once per virtual device, write `UHID_CREATE2` first, then inject input reports with `UHID_INPUT2` | [L9] |
| 7 | Transports the HID core supports | USB, I2C, Bluetooth L2CAP, user-space I/O (uhid), and others | [L11] |
| 8 | USB/IP port | TCP **3240** | [L19] |
| 9 | Device authorization | `/sys/bus/usb/devices/DEVICE/authorized` (0/1); `usbX/authorized_default` controls whether a new device is authorized by default | [L13] |
| 10 | ConfigFS gadget bind | Writing a controller name from `/sys/class/udc/*` into `UDC` under the gadget directory enables it; writing an empty string unbinds | [L3] |
| 11 | ConfigFS HID function | Module `usb_f_hid.ko`, function directory name `hid` | [L3] |
| 12 | Raw Gadget | `/dev/raw-gadget`, an ioctl interface, `CONFIG_USB_RAW_GADGET`; officially stated to be **for debugging only, not for production** (production uses GadgetFS) | [L5] |
| 13 | dummy_hcd | `CONFIG_USB_DUMMY_HCD` loops host-side requests back to a gadget driver on the same host; module parameters `is_super_speed`, `is_high_speed` (HS by default), `num` | [L20][L21] |
| 14 | usbmon interface | Text API and binary API; debugfs path `/sys/kernel/debug/usb/usbmon/`, `0u` captures every bus | [L7] |
| 15 | Where BLE HID (HoG) is implemented on Linux | The HoG profile in user-space BlueZ injects the device into the kernel HID subsystem through `src/shared/uhid` | [L23] |
| 16 | Type-C software stack | typec class (registers each Type-C port) | [L15][L24] |
| 16.2 | Type-C software stack | TCPM (`CONFIG_TYPEC_TCPM`, automatically selects `USB_ROLE_SWITCH`) | [L15][L24] |
| 16.3 | Type-C software stack | UCSI (`CONFIG_TYPEC_UCSI`) | [L15][L24] |

## Architecture layers: host side, HID, and device side

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    subgraph US["User space"]
        LIB["<b>libusb / application</b>"]
        HA["<b>HID application</b>"]
        VH["<b>BlueZ HoG / virtual HID process</b>"]
        GD["<b>gadget daemon</b>"]
    end
    subgraph K["Kernel"]
        CORE["<b>usbcore + usbfs</b>"]
        HIDC["<b>HID core</b>"]
        COMP["<b>composite + function drivers</b>"]
        HCD["<b>HCD: xhci / ehci / ohci</b>"]
        UDC["<b>UDC driver</b>"]
    end
    HW1[("<b>Host controller</b>")]
    HW2[("<b>Device controller</b>")]
    LIB -->|"<b>①</b> /dev/bus/usb"| CORE
    HA -->|"<b>②</b> /dev/hidrawN"| HIDC
    VH -->|"<b>③</b> /dev/uhid"| HIDC
    GD -->|"<b>④</b> ConfigFS / FunctionFS"| COMP
    CORE -->|"<b>⑤</b> usbhid"| HIDC
    CORE -->|"<b>⑥</b> URB"| HCD
    HCD --> HW1
    COMP -->|"<b>⑦</b> gadget API"| UDC
    UDC --> HW2
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef outside fill:#f3f4f6,stroke:#6b7280,color:#374151
    class LIB,HA,VH,GD renderer
    class CORE,HIDC,COMP,HCD,UDC driver
    class HW1,HW2 outside
    %% fix-style: generated below, do not edit
    style K fill:#fee2e255,stroke:#dc2626,stroke-opacity:0.5,color:#7f1d1d
    style US fill:#dbeafe55,stroke:#2563eb,stroke-opacity:0.5,color:#1e3a8a
```

In the figure, ①–④ are user-space entry points, ⑤–⑥ are the host-side call path, and ⑦ is the device side; the red kernel blocks all live in the same kernel image.

- Host side: usbcore handles enumeration, configuration selection, hubs, and power management; a device driver (`struct usb_driver`) submits URBs for the HCD to execute [L1].
- HCD: `drivers/usb/host/Kconfig` has options such as `USB_XHCI_HCD`, `USB_XHCI_PCI`, `USB_XHCI_PLATFORM` (SoC-platform xHCI), EHCI/OHCI [L22]. xHCI also has `USB_XHCI_DBGCAP` (xHCI Debug Capability, DbC) for a debug port [L22][L25].
- Device side (gadget): UDC driver ↔ gadget API ↔ gadget driver (usually a function driver on the composite framework), which can form a composite device [L14].

## User-space access to host-side devices

| Method | Notes | Source |
|---|---|---|
| usbfs | `/dev/bus/usb/BBB/DDD`, the `USBDEVFS_*` ioctl family (claim an interface, control/bulk transfers, asynchronous URBs, and so on) | [L1] |
| libusb | A cross-platform user-space library; on Linux it is based on usbfs | [L26] (project official site)|
| hidraw | Raw report read/write for HID devices, bypassing input-subsystem parsing | [L8] |
| hiddev | An event/usage interface for “non-input” HID uses (such as a UPS or a power supply) | [L10] |

> Compared with Windows: usbfs ≈ WinUSB (user space sends Control/Bulk/Interrupt directly); hidraw ≈ the raw-report path of `HidD_*`/`ReadFile` through hidclass.

**Permissions**: device-node permissions are set by udev rules (match `SUBSYSTEM=="usb"`/`"hidraw"` + `ATTRS{idVendor}` and similar, then set MODE/GROUP) [L27]. The default rules of a specific distribution are **to be verified** (they differ by distribution).

## HID subsystem

- The HID core is separate from the transport drivers: a transport driver (USB, I2C, Bluetooth L2CAP, uhid) handles raw data transfer and device management, and the HID core parses the report descriptor and dispatches upward (input, hidraw, hiddev) [L11].
- **uhid**: user space implements an “HID transport driver”, and what the kernel sees is a real HID device; the sample program is `samples/uhid/uhid-example.c` [L9]. This is the most direct official way to make a **virtual HID** on Linux (without going through USB), the counterpart of Windows VHF.
- **HID-BPF**: use an eBPF program to patch or rewrite HID reports and descriptors inside the kernel, instead of writing a small quirk driver [L12].
- **BLE HID (HoG)**: the kernel HID transports list Bluetooth L2CAP (classic BR/EDR HID) [L11]; BLE HID over GATT is implemented by BlueZ in user space and injected into the kernel through uhid [L23].

## USB/IP (network virtual USB)

Message format, command codes, and UNLINK semantics are in [06-linux-virtual-usb.md](06-linux-virtual-usb.md). The “items to be confirmed” in that document say the kernel documentation page does not state the port number; the 3240 in this document comes from `tools/usb/usbip/README` in the kernel source tree.

- The server exports a device and the client imports it; the client opens a TCP connection and sends messages such as `OP_REQ_DEVLIST` [L6].
- The TCP port in current use is 3240 [L19].
- The kernel drivers are in `drivers/usb/usbip/` (`usbip-host` on the server, `vhci-hcd` the client virtual host controller) [L19]. `vhci-hcd` is the “virtual host controller”, the Linux version of the “UDE host side”.

## Power management

- Runtime PM: sysfs `power/control` (`on`/`auto`), `power/autosuspend_delay_ms` (default 2000; 0 means suspend immediately) [L2].
- Global default: `usbcore.autosuspend=` (seconds, default 2, a negative value disables it) [L16].
- A driver must support `supports_autosuspend`, and manage the reference count with `usb_autopm_get_interface()`/`usb_autopm_put_interface()` [L2].
- Remote wakeup, reset-resume, and related details are in [L2]; `USB_QUIRK_RESET_RESUME` (quirk letter `b`) is for devices that cannot resume correctly [L16].

## Quirks and security

- `usbcore.quirks=` can append or flip a built-in quirk-table entry at runtime [L16].
- The authorization mechanism: `authorized`/`authorized_default` can implement “deny new devices by default, admit them manually” (a foundation similar to USBGuard) [L13].

## Device side: the gadget framework (the core of virtual-USB research)

The item-by-item definitions of ConfigFS attributes, the FunctionFS mount flow, and Raw Gadget ioctls are in [06-linux-virtual-usb.md](06-linux-virtual-usb.md). This section covers only selection and composition.

### 7.1 Composition
- **UDC driver**: the controller hardware driver (dwc3, dwc2, chipidea, cdns3, musb, and others) [L14].
- **Composite framework + function drivers**: one device can combine several functions (HID, NCM/ECM, ACM, MSC, UVC, UAC, FunctionFS…) [L14][L18].

### 7.2 ConfigFS (the recommended way to assemble)
Minimal HID gadget flow (paths and attribute names follow the official documentation) [L3]:
```sh
modprobe libcomposite
cd /sys/kernel/config/usb_gadget && mkdir g1 && cd g1
echo 0x1d6b > idVendor; echo 0x0104 > idProduct   # example IDs
mkdir -p strings/0x409 configs/c.1 functions/hid.usb0
echo 1 > functions/hid.usb0/protocol      # 1=keyboard
echo 1 > functions/hid.usb0/subclass      # 1=Boot
echo 8 > functions/hid.usb0/report_length
cat my_report_desc.bin > functions/hid.usb0/report_desc
ln -s functions/hid.usb0 configs/c.1/
echo <udc name> > UDC                      # the name is taken from /sys/class/udc/
```
The gadget side then writes input reports through `/dev/hidgN` [L18].

### 7.3 FunctionFS / GadgetFS / Raw Gadget comparison

| Interface | Position | Descriptor / request handling | Use | Source |
|---|---|---|---|---|
| FunctionFS | One function inside composite; user space implements that function (write descriptors on ep0, read and write data on epN) | User space supplies the descriptors; the kernel composite handles standard requests | Production (Android adb/MTP both use it) | [L4] |
| GadgetFS | User space implements the whole gadget | The kernel checks descriptors for validity, answers some requests internally, and binds the first available UDC | Production | [L5] |
| Raw Gadget | The lowest level: every USB request is handed to user space, which may return arbitrary (including malformed) data, choose which UDC to bind, and run multiple instances | No checking | **Debugging / fuzzing only** | [L5] |

### 7.4 dummy_hcd: a virtual USB loopback with no hardware
- A “fake HCD + fake UDC” pair: host-side transfer requests loop back to a gadget driver on the same machine, so a gadget can be developed on a PC with no OTG hardware [L20].
- Supports HS (the default) and SuperSpeed (`is_super_speed=1`); `num` can create multiple instances [L21].
- A typical combination: `dummy_hcd` + ConfigFS HID → a “real” USB HID device appears on the local machine, which can be captured with usbmon and used to test a host-side driver; `dummy_hcd` + Raw Gadget → fuzzing the host USB stack (the official documentation says Raw Gadget is suitable for fuzzing) [L5].

## Type-C / role switch (summary; details are in the ARM document)

- The typec class models each Type-C port in sysfs (port, partner, cable, Alt Mode) [L15].
- TCPM: a software implementation of the Type-C/PD state machine, paired with a port controller such as TCPCI; Kconfig automatically selects `USB_ROLE_SWITCH` [L24].
- UCSI: policy is implemented by EC/PD-controller firmware, and the OS obtains status through the UCSI interface (common on PC platforms) [L24].
- USB Role Switch: the abstraction that selects a port as host or device (`drivers/usb/roles/`) [L24].

## Debug tools

| Tool | Use | Source |
|---|---|---|
| usbmon | In-kernel USB capture, text/binary API, `/sys/kernel/debug/usb/usbmon/Nu` | [L7] |
| Wireshark + usbmon | Graphical decoding; some distributions use a udev rule to hand `/dev/usbmonX` to the `usbmon` group | [L28] |
| xHCI DbC | Kernel debug/console through a USB3 debug port | [L25] |
| `lsusb -v`, `/sys/bus/usb/devices/*` | View descriptors and attributes | usbutils project (**to be verified**: its official documentation was not checked item by item)|
| ftrace/dynamic debug | `dyndbg` turns on usbcore/xhci logs | **to be verified** (not checked line by line against official documentation in this pass)|

## Mapping to Windows (quick reference)

| Windows | Linux counterpart | Notes |
|---|---|---|
| Usbxhci.sys / UcxCx / Usbhub3.sys | xhci-hcd / usbcore hub driver | [L22][W1] |
| WinUSB.sys + WinUsb_* | usbfs + libusb | [L1][W2] |
| KMDF USB client driver | `struct usb_driver` kernel module | [L17] |
| hidclass + hidusb | HID core + usbhid | [L11][W3] |
| VHF (Virtual HID Framework) | uhid | [L9][W4] |
| UDE/UdeCx (emulated host controller + device) | dummy_hcd / vhci-hcd(usbip) | [L20][L19][W5] |
| UFX (USB function controller) | gadget/UDC framework | [L14][W6] |
| Selective Suspend | runtime PM autosuspend | [L2][W7] |
| USB ETW / USBPcap | usbmon + Wireshark | [L7][W8] |

## References

### Source group 1

- [L1] Linux USB API (usbcore, URB, usbfs) https://docs.kernel.org/driver-api/usb/usb.html
- [L2] USB power management https://docs.kernel.org/driver-api/usb/power-management.html
- [L3] Linux USB gadget configured through configfs https://docs.kernel.org/usb/gadget_configfs.html
- [L4] How FunctionFS works https://docs.kernel.org/usb/functionfs.html
- [L5] USB Raw Gadget https://docs.kernel.org/usb/raw-gadget.html
- [L6] USB/IP protocol https://docs.kernel.org/usb/usbip_protocol.html
- [L7] usbmon https://docs.kernel.org/usb/usbmon.html
- [L8] HIDRAW https://docs.kernel.org/hid/hidraw.html

### Source group 2

- [L9] UHID https://docs.kernel.org/hid/uhid.html
- [L10] HIDDEV https://docs.kernel.org/hid/hiddev.html
- [L11] HID I/O Transport Drivers https://docs.kernel.org/hid/hid-transport.html
- [L12] HID-BPF https://docs.kernel.org/hid/hid-bpf.html
- [L13] Authorizing (or not) your USB devices https://docs.kernel.org/usb/authorization.html
- [L14] USB Gadget API for Linux https://docs.kernel.org/driver-api/usb/gadget.html
- [L15] USB Type-C connector class https://docs.kernel.org/driver-api/usb/typec.html
- [L16] kernel-parameters.txt (usbcore.autosuspend / usbcore.quirks) https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/kernel-parameters.txt

### Source group 3

- [L17] Writing USB Device Drivers https://docs.kernel.org/driver-api/usb/writing_usb_driver.html
- [L18] Gadget testing (usage of each ConfigFS function, including hid) https://docs.kernel.org/usb/gadget-testing.html
- [L19] tools/usb/usbip/README (TCP 3240) https://github.com/torvalds/linux/blob/master/tools/usb/usbip/README ; driver directory https://github.com/torvalds/linux/tree/master/drivers/usb/usbip
- [L20] drivers/usb/gadget/udc/Kconfig (USB_DUMMY_HCD) https://github.com/torvalds/linux/blob/master/drivers/usb/gadget/udc/Kconfig
- [L21] drivers/usb/gadget/udc/dummy_hcd.c (module parameters) https://github.com/torvalds/linux/blob/master/drivers/usb/gadget/udc/dummy_hcd.c
- [L22] drivers/usb/host/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/host/Kconfig
- [L23] BlueZ profiles/input/hog.c (includes src/shared/uhid.h) https://github.com/bluez/bluez/blob/master/profiles/input/hog.c
- [L24] drivers/usb/typec/tcpm/Kconfig, typec/ucsi/Kconfig, drivers/usb/roles/Kconfig https://github.com/torvalds/linux/tree/master/drivers/usb/typec

### Source group 4

- [L25] USB3 debug port (xHCI DbC) https://docs.kernel.org/driver-api/usb/usb3-debug-port.html
- [L26] libusb official site https://libusb.info/
- [L27] systemd udev manual https://www.freedesktop.org/software/systemd/man/latest/udev.html
- [L28] Wireshark Wiki: CaptureSetup/USB https://wiki.wireshark.org/CaptureSetup/USB
- [W1]–[W8] See the Windows references in `12-cross-platform-comparison.md`.

## Items to be confirmed

- [ ] …Content marked **to be verified** could not be confirmed from an official source. Do not cite it as fact.…
- [ ] …"`/`"hidraw"` + `ATTRS{idVendor}` and similar matches, then set MODE/GROUP) [L27]. Default rules of a specific distribution are **to be verified** (they differ by distribution).…
- [ ] …`lsusb -v`, `/sys/bus/usb/devices/*` | View descriptors and attributes | usbutils project (**to be verified**: its official documentation was not checked item by item)…
- [ ] …ftrace/dynamic debug | `dyndbg` turns on usbcore/xhci logs | **to be verified** (not checked line by line against official documentation in this pass)…
