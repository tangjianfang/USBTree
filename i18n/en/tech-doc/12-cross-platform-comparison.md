# Architecture document: cross-platform USB stack similarities and differences (Linux, ARM, macOS, iOS, Android, and Windows)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `documents 07–11 and learn.microsoft.com (checked 2026-11-28)` ｜ Last checked: 2026-11-28 ｜ Scope: `07-linux-usb-stack.md, 08-arm-embedded-usb.md, 09-macos-usb.md, 10-ios-ipados-usb.md, 11-android-usb.md` ｜ lang: en

## Overview

In a comparison of **5 platforms + a Windows reference**, only the Linux family (including Android and ARM boards) opens the USB **device side** fully to developers; third-party drivers on Apple platforms are forced into user space (DriverKit); Android’s distinctive feature is AOA. This document only summarizes. The fact in each cell links back to the citation tags of documents 07–11 (`[Lx]` `[Ax]` `[Mx]` `[Ix]` `[Dx]`) and to `[Wx]` on learn.microsoft.com. Points marked **to be verified** in each platform document stay **to be verified** here.

**TL;DR**

- Linux and Android share the same kernel USB stack; ARM’s differences are in controller IP, the device tree, and role management.
- Linux is the first choice for virtual-USB research: dummy_hcd + ConfigFS / Raw Gadget; USB/IP details are in [06-linux-virtual-usb.md](06-linux-virtual-usb.md).
- Virtual HID: Linux uhid, macOS CoreHID, Windows VHF, Android AOAv2; iOS has no public API.
- Apple’s barrier is authorization (entitlement, notarization, MFi), not technology.

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

## Key conclusions

| # | Conclusion | Basis |
|---|---|---|
| 1 | Linux and Android **share the same kernel USB stack** (usbcore/HCD/HID core/gadget); Android adds a framework-layer permission model, the Gadget HAL, and AOA on top | [L1][D8][D12] |
| 2 | “ARM” is not an independent OS stack: the differences concentrate in controller IP (DWC2/DWC3/ChipIdea/MUSB/Cadence), the device tree, dual role, and Type-C management | [A1]–[A13] |
| 3 | Where the driver lives: Linux/Android drivers are in the kernel; third-party drivers on macOS/iPadOS are in **user space** (DriverKit), and the IOUSBFamily/IOHIDFamily KPIs in kexts are no longer supported as of Big Sur; Windows has both (KMDF / UMDF 2) | [L17][M2][M8][W9] |
| 4 | Device mode (turn the host into a USB peripheral): Linux/Android/ARM boards officially support it (gadget/ConfigFS/FunctionFS); macOS/iOS have no third-party API (**to be verified**); Windows has UFX (aimed at function-controller drivers)| [L3][D11][M1][W6] |
| 5 | Virtual USB with no hardware: Linux has dummy_hcd, vhci-hcd (USB/IP), and Raw Gadget; Windows has UDE; macOS/iOS have no public equivalent (the use of IOUSBHostControllerInterface is **to be verified**) | [L19][L20][L5][W5][M18] |
| 6 | Virtual HID: Linux uhid; macOS CoreHID HIDVirtualDevice (15+)/HIDDriverKit; Windows VHF; Android has AOAv2 HID (injected by the accessory); iOS has no public API | [L9][M6][W4][D6][I13] |
| 7 | Permissions: Linux node permissions + udev + authorized; Android per-device user authorization; macOS DriverKit entitlement approval + notarization + Apple silicon accessory permission; iOS MFi/wired-accessory authorization; Windows driver signing | [L13][L27][D1][M7][M12][M13][I10] |

## The big comparison table

| Dimension | Linux | ARM/embedded | macOS | iOS / iPadOS | Android | Windows (reference) |
|---|---|---|---|---|---|---|
| Kernel/framework | usbcore + HCD (xhci-hcd and others) [L1][L22] | Same as Linux; controller IP drivers dwc2/dwc3/ci_hdrc/musb/cdns3 [A1]–[A5] | XNU IOKit + IOUSBHostFamily (internal details to be verified) [M8][M14] | Same XNU, not visible to third parties | Linux kernel (GKI + vendor modules) [D14] | Usbxhci.sys + Ucx01000.sys + Usbhub3.sys (KMDF) [W1] |
| Third-party driver model | Kernel module `usb_driver` [L17] | Same as Linux; TinyUSB/vendor stacks on an MCU [A14][A18] | DriverKit dext (USBDriverKit/HIDDriverKit, user space) [M3][M4] | M-series iPad only: DriverKit/USBDriverKit [I5][I6] | The App layer uses the Host API [D1]; kernel modules are provided by the OEM as GKI vendor modules [D14] (that a third-party App cannot install a kernel driver is industry common knowledge, **to be verified**) | KMDF / UMDF 2 / WinUSB [W2][W9] |
| Direct user-space access | usbfs / libusb [L1][L26] | Same as Linux | IOUSBHost framework [M1] | ExternalAccessory (MFi only) [I1] | `android.hardware.usb` Host API + user authorization [D1] | WinUSB [W2] |
| Driver matching | `id_table` (`usb_device_id`) [L17]; udev handles nodes and rules [L27] | Same as Linux + DT compatible [A7] | entitlement `transport.usb` (by device-descriptor fields) + IOKitPersonalities [M9] | The system discovers the dext automatically with the App [I4] | `device_filter.xml` + intent [D1] | INF (hardware ID/compatible ID) [W13] |
| HID path | usbhid → HID core → input/hidraw/hiddev [L11][L8][L10] | Same as Linux | IOHIDFamily (kernel) → IOHIDManager / CoreHID; HIDDriverKit customizes [M5][M6][M4] | Built into the system → GameController [I12] | HID core → evdev → EventHub/InputReader [D12] | hidclass.sys + hidusb.sys → HidD_* [W3][W14] |
| Raw HID report access | hidraw ioctl [L8] | Same as Linux | IOHIDDevice / CoreHID [M5][M6] | No public API (to be verified) | No dedicated API; the interface can be accessed through the Host API (to be verified)| HidD_Get/SetFeature, ReadFile [W14] |
| BLE HID (HoG) host | BlueZ user-space HoG + uhid [L23] | Same as Linux | System Bluetooth stack (implementation to be verified); a custom GATT uses CoreBluetooth [M17] | Same as the cell to the left, CoreBluetooth [I14] | System Bluetooth stack (implementation to be verified), BLE central-role API [D17] | HidBthLE.dll (since Windows 8) [W3] |
| Device mode/gadget | ConfigFS / FunctionFS / GadgetFS / Raw Gadget [L3][L4][L5] | Any board with a UDC (DWC2/DWC3/ChipIdea/MUSB/Cadence) [A1]–[A5] | No third-party API (to be verified) | No third-party API (to be verified) | Gadget HAL + ConfigFS (adb/MTP/PTP/NCM/UVC), AOA [D8][D11][D5] | UFX (function-controller driver) [W6] |
| Virtual USB with no hardware | dummy_hcd, vhci-hcd, Raw Gadget [L20][L19][L5] | Same as Linux | No public equivalent (to be verified)| None | Same as Linux (needs root/an engineering device, to be verified)| UDE (UdeCx) [W5] |
| Virtual HID | uhid [L9] | Same as Linux | CoreHID HIDVirtualDevice (15+) / HIDDriverKit + entitlement [M6][M9] | None [I13] | AOAv2 HID (accessory side) [D6] | VHF (a filter under Vhf.sys) [W4] |
| Network virtual USB | USB/IP (TCP 3240) [L19] | Same as Linux | Not built in (to be verified)| None | Not built in (to be verified)| Not built in (to be verified)|
| Power management | runtime PM autosuspend, default 2 s [L2][L16] | Same as Linux | Managed by the system, DriverKit power interface (to be verified) | Managed by the system | Same Linux kernel + USB HAL role switch [D8] | Selective Suspend [W7] |
| Type-C/PD | typec class, TCPM, UCSI [L15][L24] | DT `usb-c-connector` + TCPM/Role Switch [A11][A12][A13] | Inside the system | Inside the system | USB HAL role switch + kernel typec [D8] | UCSI (UcmUcsiCx.sys) [W11] |
| Security/permissions | File permissions + udev, `authorized_default` [L13][L27] | Same as Linux | Entitlement approval, Developer ID + notarization, accessory permission (Apple silicon notebooks) [M7][M12][M13] | MFi authorization, wired-accessory settings, the 1 hour / 30 day / 3 day rules [I3][I10][I11] | Per-device runtime authorization, CDD requirements [D1][D7] | Driver signing (details to be verified) |
| Capture/debug | usbmon + Wireshark, xHCI DbC [L7][L28][L25] | Same as Linux; JTAG/vendor tools (to be verified) | Wireshark XHC20 (a new system may need SIP off, to be verified), IORegistryExplorer (to be verified), systemextensionsctl [M21][M10] | An external analyzer (to be verified) | usbmon (root), dumpsys usb (to be verified)| USB ETW (logman), USBView, USBPcap [W8][W12][L28] |

## Architecture overview

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    %% size: large
    subgraph LNX["Linux / Android / ARM"]
        LA["<b>libusb / hidraw / Host API</b>"]
        LK["<b>kernel usbcore + HID core</b>"]
        LG["<b>ConfigFS / FunctionFS / Raw Gadget</b>"]
        LU["<b>UDC driver</b>"]
    end
    subgraph MAC["macOS / M-series iPad"]
        MA["<b>IOUSBHost / IOHIDManager / CoreHID</b>"]
        MD["<b>DriverKit dext</b>"]
        MK["<b>XNU IOKit</b>"]
    end
    subgraph IOS["iPhone / other iPads"]
        IA["<b>ExternalAccessory / GameController</b>"]
        IS["<b>built-in system drivers</b>"]
    end
    subgraph WIN["Windows reference"]
        WA["<b>WinUSB / HidD_*</b>"]
        WD["<b>KMDF / UMDF 2 / VHF / UDE</b>"]
        WK["<b>Usbhub3 / Ucx01000</b><br/><span style='color:#6b7280;font-size:12px'>Usbxhci / hidclass</span>"]
    end
    %% invisible links: stack the four platform groups vertically, to avoid being too wide horizontally
    LNX ~~~ MAC
    MAC ~~~ IOS
    IOS ~~~ WIN
    LA --> LK
    LG --> LU
    MA --> MK
    MD --> MK
    IA --> IS
    WA --> WK
    WD --> WK
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef service fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef main fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class LA,MA,IA,WA renderer
    class LK,LU,MK,IS,WK driver
    class MD,WD service
    class LG main
```

The figure shows only the “application → driver layer” layering difference of each platform, and does not include device-side detail; the differences in device mode and virtual USB are in the big table below.

## What is the same

1. **The protocol layer is completely the same**: descriptors, enumeration, the four transfers, and HID report descriptors all follow the USB-IF specifications; each platform’s API is only a wrapper (Android’s `UsbConstants` corresponds directly to Linux `ch9.h`) [D1].
2. **HID is everywhere a split between “class driver + transport layer”**: Linux HID core + transport drivers [L11], Windows hidclass + transport minidrivers [W3][W14], and macOS HIDDriverKit also distinguishes an HID device provider from an event service [M4].
3. **Mainstream platforms all provide user-space access that does not require writing a driver**: libusb/usbfs, WinUSB, IOUSBHost, the Android Host API [L1][W2][M1][D1].
4. **All of them are tightening the USB attack surface**: Linux `authorized_default` [L13], Apple accessory permission and USB Restricted Mode [M13][I11], Android per-device authorization [D1].

## What is different (the points)

1. **Where the driver lives**: Linux/Android are in the kernel; Apple forces third-party drivers into user space (DriverKit), and the IOUSBFamily/IOHIDFamily kext KPIs are no longer supported [M8]; Windows has both.
2. **Device mode**: the Linux family (including Android and ARM boards) is the only platform that opens the “device side” fully to developers [L3][L5]; Windows has UFX, but it is aimed at hardware that has a function controller [W6].
3. **Linux is the first choice for virtual-USB research**: dummy_hcd + ConfigFS/Raw Gadget can construct an arbitrary device on one machine and capture it; the Windows counterpart is UDE [L20][L5][W5].
4. **Apple’s barrier is “authorization”, not “technology”**: a DriverKit entitlement must be requested from Apple, and Developer ID signing and notarization are required [M7][M12]; on iPhone the only path is MFi [I1].
5. **Android’s distinctive feature**: the AOA protocol lets Android communicate with an MCU accessory as the device, and AOAv2 can also have the accessory inject HID [D5][D6]; the CDD forces a peripheral port to implement AOA [D7].

## Quick reference for developers with a Windows background (mapping table)

| The Windows concept you know | Linux / Android | macOS | iOS / iPadOS |
|---|---|---|---|
| WinUSB.sys + WinUsb_* [W2] | usbfs/libusb [L1]; Android UsbDeviceConnection [D3] | IOUSBHost [M1] | ExternalAccessory (MFi) [I1]; an M-series iPad uses USBDriverKit [I6] |
| KMDF USB client driver [W1] | `usb_driver` kernel module [L17] | USBDriverKit dext [M3] | USBDriverKit (M-series iPad) [I6] |
| UMDF 2 [W9] | No direct counterpart (user space is libusb/uhid)| DriverKit (closest in idea) [M2] | Same as the cell to the left |
| hidclass.sys / hidusb.sys [W3][W14] | HID core / usbhid [L11] | IOHIDFamily + HIDDriverKit [M4][M8] | Built into the system |
| HidD_GetFeature / SetFeature | hidraw `HIDIOCGFEATURE`/`HIDIOCSFEATURE` [L8] | IOHIDDevice / CoreHID [M5][M6] | No public API (to be verified) |
| VHF (Vhf.sys) [W4] | uhid [L9] | CoreHID HIDVirtualDevice / HIDDriverKit [M6] | None |
| UDE / UdeCx [W5] | dummy_hcd, vhci-hcd [L20][L19] | No public equivalent (to be verified) | None |
| UFX [W6] | gadget/UDC + ConfigFS [L14][L3] | None (to be verified)| None |
| Usbccgp.sys (composite-device parent driver) [W10] | usbcore binds a driver per interface [L1] | IOKit matches per interface (details to be verified)| — |
| Selective Suspend [W7] | runtime PM autosuspend [L2] | Managed by the system (to be verified) | Managed by the system |
| UCSI (UcmUcsiCx.sys) [W11] | typec UCSI / TCPM [L24] | Inside the system | Inside the system |
| HidBthLE.dll (BLE HID) [W3] | BlueZ HoG + uhid [L23] | System Bluetooth stack (to be verified)| System Bluetooth stack (to be verified)|
| USB ETW / USBView [W8][W12] | usbmon / lsusb [L7] | IORegistryExplorer (to be verified) / Wireshark XHC20 [M21] | — |

## Suggested research path (virtual USB / drivers / firmware)

1. **Start on Linux**: dummy_hcd + ConfigFS HID recreates a Razer-style multi-interface HID device, and usbmon captures it to compare descriptors [L20][L3][L7].
2. **Go deeper on enumeration/robustness**: Raw Gadget constructs malformed descriptors to test the host stack (officially positioned as debug/fuzzing) [L5].
3. **Across machines**: USB/IP exports a gadget to another machine (USB/IP can also export a software device created by the gadget subsystem) [L19].
4. **The Windows counterpart**: UDE writes a virtual host controller + device, and VHF makes a virtual HID [W5][W4].
5. **macOS**: IOUSBHost user-space access → USBDriverKit/HIDDriverKit (develop locally with `systemextensionsctl developer on` first, then request the entitlement) [M1][M10][M7].
6. **Firmware**: TinyUSB (ports such as dwc2/musb/ci_hs correspond to the same IP as the Linux controller drivers) [A14].

## References

### Source group 1

- [W1] USB 3.0 driver stack architecture https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-3-0-driver-stack-architecture
- [W2] WinUSB (Winusb.sys) installation for developers https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/winusb-installation ; Using WinUSB API https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/using-winusb-api-to-communicate-with-a-usb-device
- [W3] HID transports (Hidusb.sys, Hidbth.sys, HidBthLE.dll (BLE HID since Windows 8), Hidi2c.sys, HidSpi.sys (Windows 11)) https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-transports
- [W4] Virtual HID Framework (VHF) https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/virtual-hid-framework--vhf-
- [W5] Overview of developing Windows drivers for emulated USB devices (UDE) https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/developing-windows-drivers-for-emulated-usb-host-controllers-and-devices
- [W6] Developing Windows drivers for USB function controllers (UFX) https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/developing-windows-drivers-for-usb-function-controllers
- [W7] USB selective suspend https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-selective-suspend
- [W8] USB Event Tracing for Windows https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-event-tracing-for-windows

### Source group 2

- [W9] Getting started with UMDF version 2 (a new UMDF driver should use UMDF 2) https://learn.microsoft.com/en-us/windows-hardware/drivers/wdf/getting-started-with-umdf-version-2
- [W10] USB Generic Parent Driver (Usbccgp.sys) https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-common-class-generic-parent-driver
- [W11] UCSI driver (UcmUcsiCx.sys, UcmUcsiAcpiClient.sys) https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/ucsi
- [W12] USBView https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/usbview
- [W13] USB driver installation based on compatible IDs https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-driver-installation-based-on-compatible-ids
- [W14] HID architecture (hidclass.sys) https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-architecture
- The remaining tags are in each platform file: [Lx] `07-linux-usb-stack.md`, [Ax] `08-arm-embedded-usb.md`, [Mx] `09-macos-usb.md`, [Ix] `10-ios-ipados-usb.md`, [Dx] `11-android-usb.md`

## Items to be confirmed

### Confirmation group 1

- [ ] … `[Ax]` `[Mx]` `[Ix]` `[Dx]`) and learn.microsoft.com’s `[Wx]`. Points marked **to be verified** in each platform document stay **to be verified** here.…
- [ ] …ux/Android/ARM boards officially support it (gadget/ConfigFS/FunctionFS); macOS/iOS have no third-party API (**to be verified**); Windows has UFX (aimed at function-controller drivers)| [L3][D11][M1][W6]…
- [ ] …dget; Windows has UDE; macOS/iOS have no public equivalent (the use of IOUSBHostControllerInterface is **to be verified**) | [L19][L20][L5][W5][M18]…
- [ ] …2/dwc3/ci_hdrc/musb/cdns3 [A1]–[A5] | XNU IOKit + IOUSBHostFamily (internal details to be verified) [M8][M14] | Same XNU, not visible to third parties | Linux kernel (GKI + vendor modules) [D14…
- [ ] …t API [D1]; kernel modules are provided by the OEM as GKI vendor modules [D14] (that a third-party App cannot install a kernel driver is industry common knowledge, **to be verified**) | KMDF / UMDF 2 / WinUSB [W2][W9]…
- [ ] …idraw ioctl [L8] | Same as Linux | IOHIDDevice / CoreHID [M5][M6] | No public API (to be verified) | No dedicated API; the interface can be accessed through the Host API (to be verified)| HidD_Get/SetFeature, Re…
- [ ] …BLE HID (HoG) host | BlueZ user-space HoG + uhid [L23] | Same as Linux | System Bluetooth stack (implementation to be verified); a custom GATT uses CoreBluetooth [M17] | Same as the cell to the left, CoreBluetooth [I14]…
- [ ] …][L5] | Any board with a UDC (DWC2/DWC3/ChipIdea/MUSB/Cadence) [A1]–[A5] | No third-party API (to be verified) | No third-party API (to be verified) | Gadget HAL + ConfigFS (adb/MTP/PTP/NCM…

### Confirmation group 2

- [ ] …USB | dummy_hcd, vhci-hcd, Raw Gadget [L20][L19][L5] | Same as Linux | No public equivalent (to be verified)| None | Same as Linux (needs root/an engineering device, to be verified)| UDE (UdeCx) [W5]…
- [ ] …network virtual USB | USB/IP (TCP 3240) [L19] | Same as Linux | Not built in (to be verified)| None | Not built in (to be verified)| Not built in (to be verified)…
- [ ] …ntime PM autosuspend, default 2 s [L2][L16] | Same as Linux | Managed by the system, DriverKit power interface (to be verified) | Managed by the system | Same Linux kernel + USB HAL role switch [D8] | Selective Sus…
- [ ] …settings, the 1 hour / 30 day / 3 day rules [I3][I10][I11] | Per-device runtime authorization, CDD requirements [D1][D7] | Driver signing (details to be verified)…
- [ ] …ture/debug | usbmon + Wireshark, xHCI DbC [L7][L28][L25] | Same as Linux; JTAG/vendor tools (to be verified) | Wireshark XHC20 (a new system may need SIP off, to be verified), IORegistryExplorer (to be…
- [ ] …URE`/`HIDIOCSFEATURE` [L8] | IOHIDDevice / CoreHID [M5][M6] | No public API (to be verified)…
- [ ] …UDE / UdeCx [W5] | dummy_hcd, vhci-hcd [L20][L19] | No public equivalent (to be verified) | None…
- [ ] …UFX [W6] | gadget/UDC + ConfigFS [L14][L3] | None (to be verified)| None…

### Confirmation group 3

- [ ] …Usbccgp.sys (composite-device parent driver) [W10] | usbcore binds a driver per interface [L1] | IOKit matches per interface (details to be verified)| —…
- [ ] …Selective Suspend [W7] | runtime PM autosuspend [L2] | Managed by the system (to be verified) | Managed by the system…
- [ ] …HidBthLE.dll (BLE HID) [W3] | BlueZ HoG + uhid [L23] | System Bluetooth stack (to be verified)| System Bluetooth stack (to be verified)…
- [ ] …SB ETW / USBView [W8][W12] | usbmon / lsusb [L7] | IORegistryExplorer (to be verified) / Wireshark XHC20 [M21] | —…
