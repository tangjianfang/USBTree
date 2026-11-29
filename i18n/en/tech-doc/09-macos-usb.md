# Architecture document: the macOS USB stack (IOKit, DriverKit system extensions, and the HID path)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `developer.apple.com document JSON and support.apple.com (fetched 2026-11-28)` ｜ Last checked: 2026-11-28 ｜ Scope: `IOUSBHost, DriverKit, USBDriverKit, HIDDriverKit, SystemExtensions, CoreHID, IOHIDManager` ｜ lang: en

## Overview

Starting with macOS 11 (Big Sur), **all KPIs of IOUSBFamily and IOHIDFamily** are no longer supported. Third-party USB/HID drivers move to user-space DriverKit extensions (dext), and distribution goes through an entitlement request, Developer ID signing, and notarization. The reader is an engineer with a Windows driver background who wants to build a macOS virtual HID or a custom USB driver. Sources are limited to developer.apple.com and support.apple.com. Kernel implementations Apple has not published are marked **to be verified**.

**TL;DR**

- Driverless access: the IOUSBHost framework (macOS 10.15+) and IOHIDManager; CoreHID requires macOS 15+.
- Writing a driver: USBDriverKit / HIDDriverKit, which require a DriverKit entitlement requested from Apple.
- Virtual HID: CoreHID `HIDVirtualDevice` or HIDDriverKit, both needing the matching entitlement.
- There is no USB device (gadget) mode API for third parties (a negative conclusion, **to be verified**).

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

## Key Facts (verified)

| # | Fact | Value / notes | Source |
|---|---|---|---|
| 1 | IOUSBHost framework | Write a host-mode driver for a USB device **in user space** (access a custom / non-class-compliant device) | [M1] |
| 1.2 | IOUSBHost framework | macOS 10.15+, Mac Catalyst 14+ | [M1] |
| 1.3 | IOUSBHost framework | Core classes IOUSBHostDevice, IOUSBHostInterface, IOUSBHostPipe, IOUSBHostStream | [M1] |
| 2 | DriverKit | The driver runs in user space and is distributed as an extension with an App | [M2] |
| 2.2 | DriverKit | macOS 10.15+; iOS/iPadOS 16+ have the DriverKit framework | [M2] |
| 2.3 | DriverKit | macOS installs/upgrades with the SystemExtensions framework; iPadOS is discovered and upgraded automatically by the system with the host App | [M2] |
| 3 | Transports DriverKit supports | USB, PCI, HID, network, serial | [M7] |
| 4 | USBDriverKit | Develop a driver for a custom or non-class-compliant USB device | [M3] |
| 4.2 | USBDriverKit | Usable on macOS for Intel and Apple silicon, and on **iPadOS with an M-series chip** | [M3] |
| 4.3 | USBDriverKit | Provides providers such as IOUSBHostDevice / IOUSBHostInterface / IOUSBHostPipe | [M3] |
| 5 | HIDDriverKit | HID drivers for keyboards, pointing devices, digitizers, and similar; **macOS only** (10.15+) | [M4] |
| 6 | Kernel-extension retirement | Starting with macOS Big Sur, kexts that use deprecated KPIs are no longer loaded by default | [M8] |
| 6.2 | Kernel-extension retirement | **All IOUSBFamily KPIs are no longer supported on Big Sur** (move to IOUSBHostFamily or USBDriverKit) | [M8] |
| 6.3 | Kernel-extension retirement | **All IOHIDFamily KPIs are no longer supported on Big Sur** (switch to HIDDriverKit) | [M8] |
| 7 | Key entitlements | `com.apple.developer.driverkit` (allow running as a user-space driver) | [M7][M9] |
| 7.2 | Key entitlements | `com.apple.developer.driverkit.transport.usb` (an array of dictionaries, keys named after device-descriptor fields, used to declare the USB devices that match) | [M7][M9] |
| 7.3 | Key entitlements | `com.apple.developer.driverkit.transport.hid` | [M7][M9] |
| 7.4 | Key entitlements | `com.apple.developer.driverkit.family.hid.device` | [M7][M9] |
| 7.5 | Key entitlements | `com.apple.developer.driverkit.family.hid.eventservice` | [M7][M9] |
| 7.6 | Key entitlements | `com.apple.developer.driverkit.userclient-access` | [M7][M9] |
| 7.7 | Key entitlements | `com.apple.developer.driverkit.allow-any-userclient-access` | [M7][M9] |
| 7.8 | Key entitlements | The installing App needs `com.apple.developer.system-extension.install` | [M7][M9] |
| 8 | Virtual HID entitlements | `com.apple.developer.hid.virtual.device` (a driver creates a virtual HID device); `com.apple.developer.driverkit.family.hid.virtual.device` (an App creates and manages a virtual HID device) | [M9] |
| 9 | Entitlement request | A DriverKit entitlement must be requested from Apple, with the hardware vendor ID and a description of the device and the installing App | [M7] |
| 9.2 | Entitlement request | The entitlements of one product must belong to the same group | [M7] |
| 9.3 | Entitlement request | Before approval, security checks can be turned off for local development | [M7] |
| 10 | Developer mode | `systemextensionsctl developer on` makes the system skip the extension-location check; the sample project’s automatic signing flow requires SIP to be turned off temporarily | [M10][M11] |
| 11 | Notarization | Developer ID signed software can be submitted to the Apple notary service for an automatic scan, which produces a ticket for Gatekeeper to check; non-App bundles such as a kext can also be notarized | [M12] |
| 12 | IOHIDManager | IOKit’s HID management object: device discovery/removal callbacks, input-report callbacks, input-value callbacks, matching conditions, run-loop scheduling | [M5] |
| 13 | CoreHID | **macOS 15+**; can discover HID devices, receive input, send requests (such as lighting an LED), and can emulate an HID device with `HIDVirtualDevice` (such as a virtual gamepad)| [M6] |
| 14 | Accessory authorization on Apple silicon notebooks | A new/unknown USB or Thunderbolt accessory, or an SD card, needs the user’s permission | [M13] |
| 14.2 | Accessory authorization on Apple silicon notebooks | Default is “ask for new accessories” | [M13] |
| 14.3 | Accessory authorization on Apple silicon notebooks | Locked for more than 3 days may require unlocking before an already-allowed accessory can be used | [M13] |
| 14.4 | Accessory authorization on Apple silicon notebooks | Charging still works after a refusal | [M13] |

## Architecture layers: App, dext, and the kernel

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    %% size: large
    subgraph APP["User space: App and DriverKit dext"]
        A1["<b>IOHIDManager / IOUSBHost</b>"]
        D1["<b>USBDriverKit dext</b>"]
        A2["<b>CoreHID (macOS 15+)</b>"]
        D2["<b>HIDDriverKit dext</b>"]
        A3["<b>CoreBluetooth</b>"]
    end
    subgraph XNU["XNU kernel"]
        K3["<b>HID event system</b>"]
        K1["<b>IOKit / IORegistry</b>"]
        K2["<b>IOUSBHostFamily</b>"]
    end
    HW[("<b>xHCI / Apple silicon controller</b>")]
    A1 -->|"<b>①</b> IOKit user-space interface"| K1
    A2 -->|"<b>②</b> HID client"| K3
    D1 -->|"<b>③</b> provider"| K1
    D2 -->|"<b>④</b> event dispatch"| K3
    K1 --> K2
    K2 --> HW
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef service fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef outside fill:#f3f4f6,stroke:#6b7280,color:#374151
    class A1,A2,A3 renderer
    class D1,D2 service
    class K1,K2,K3 driver
    class HW outside
    %% fix-style: generated below, do not edit
    style XNU fill:#fee2e255,stroke:#dc2626,stroke-opacity:0.5,color:#7f1d1d
```

① and ② are the paths that do not write a driver, and ③ and ④ are the dext paths; a dext is in user space, but it still talks to the kernel through the IOKit service plane.

- IOKit is built around “driver matching + the IORegistry tree”; USB devices and interfaces appear as services on the service plane, and the IOUSBHost framework defines service-plane properties for the device and interface classes [M1][M14].
- A DriverKit driver is implemented as an IOService subclass, and the provider is the device/interface object supplied by USBDriverKit [M3].

## User-space access (without writing a driver)

| Path | Use | Platform | Source |
|---|---|---|---|
| IOUSBHost framework (ObjC/Swift) | Claim a device/interface from user space, fetch descriptors, send control/bulk/interrupt/isochronous requests, manage streams | macOS 10.15+ | [M1] |
| IOHIDManager / IOHIDDevice (IOKit C API) | Enumerate HID devices, receive input reports/values, send Output/Feature reports | macOS | [M5] |
| CoreHID (Swift) | The new-generation HID client API + virtual HID devices | macOS 15+ | [M6] |
| libusb | A cross-platform library (based on IOKit on macOS) | — | Project official site https://libusb.info/ ; implementation details **to be verified** |

> Reading keyboard-class HID input is usually also constrained by a privacy permission (“Input Monitoring”). Details of APIs such as `IOHIDRequestAccess` could not be fetched from an official page this round, **to be verified**.

## Driver development: DriverKit system extensions (dext)

1. **Project structure**: the dext is placed in a specified directory of the App bundle and activated by the App with the SystemExtensions framework; the App needs `com.apple.developer.system-extension.install` [M7][M9][M15].
2. **Matching**: the driver’s entitlement `com.apple.developer.driverkit.transport.usb` lists the devices it supports (keys are device-descriptor field names, such as vendor ID / product ID) [M9]; the concrete writing of IOKitPersonalities in Info.plist follows the Xcode template (**to be verified**: not checked key by key this round).
3. **USB I/O**: open a pipe (IOUSBHostPipe) on an IOUSBHostInterface to transfer [M3].
4. **Talking to the App**: through a user client (an IOUserClient subclass), which needs the `userclient-access` or `allow-any-userclient-access` entitlement; the official sample demonstrates scalar/struct calls with input checking, and asynchronous callbacks [M9][M16].
5. **Development and debug**: `systemextensionsctl developer on`; if necessary, turn SIP off temporarily (development machine only) [M10][M11].
6. **Release**: Developer ID signing + notarization (Gatekeeper checks the ticket) [M12]; the first install needs to be allowed in “Privacy & Security” [M16].

### HIDDriverKit points
- Classes: IOUserHIDDevice (related to the HID device provider base class), IOUserHIDEventService / IOUserHIDEventDriver (dispatch keyboard, digitizer, scroll, and pointer events to the system), IOUserUSBHostHIDDevice (a USB device provider that supports HID interaction), and others [M4].
- Used to: fix a non-standard report descriptor, turn a vendor report into a system event, implement a virtual HID (together with the virtual HID entitlement) [M4][M9].

## HID path comparison (macOS)

| Situation | Recommended API | Notes |
|---|---|---|
| An App reads and writes its own HID device (such as a mouse configuration tool) | IOHIDManager / IOHIDDevice, or CoreHID (macOS 15+) | No driver needed; Feature/Output report read and write [M5][M6] |
| Change how the system interprets the device | HIDDriverKit dext | Needs an entitlement and the user’s approval [M4][M7] |
| A virtual keyboard, mouse, or gamepad (test, remote control) | CoreHID `HIDVirtualDevice` (macOS 15+) or an HIDDriverKit virtual device | Both need the virtual HID entitlement [M6][M9] |
| A BLE HID peripheral | The system Bluetooth stack acts as the HoG host, and the device appears in the HID system (**to be verified**: Apple did not describe the HoG internal implementation in the pages fetched this round); a custom GATT service uses CoreBluetooth (macOS 10.10+) | [M17] |

## Virtual USB / device mode

- macOS **has no USB device (gadget) mode API for third parties**: this round saw only host-mode capability in the IOUSBHost/USBDriverKit documentation [M1][M3] (“completely absent” is a negative conclusion, **to be verified**).
- The IOUSBHost framework contains the class `IOUSBHostControllerInterface` (marked macOS 10.15+). From the name it is related to a user-space host-controller interface, but the official page has no explanatory text, and the use is **to be verified** [M18].
- Virtual HID is the officially supported direction: CoreHID HIDVirtualDevice / HIDDriverKit [M6][M4].

## Power management

- USB device power/suspend policy is managed by the system, and a DriverKit driver takes part through the IOService power interface; the concrete API documentation was not fetched this round, **to be verified**.

## Security and permissions (items specific to Apple silicon)

- Accessory authorization on a portable Mac (Apple silicon): in “System Settings › Privacy & Security › Accessories” choose “Always Ask / Ask for New Accessories (default) / Automatically Allow When Unlocked / Always Allow”; a supervised device can be controlled by an administrator with Apple Configurator [M13].
- Apple Platform Security guide: on iPad, iPhone, and Apple silicon portable Macs, if there has been no recent data connection, Face ID/Touch ID/a passcode is required before a data connection such as Thunderbolt or USB can be activated [M19].
- Under Lockdown Mode, an Apple silicon notebook must be unlocked and the accessory explicitly approved [M20].

## Debug tools

| Tool | Use | Source |
|---|---|---|
| IORegistryExplorer / `ioreg` | View USB devices, interfaces, properties, and the matched driver in the IORegistry | IORegistryExplorer is distributed with Apple “Additional Tools for Xcode” (**to be verified**: the download page requires a login, not checked this round) |
| `systemextensionsctl list` / `developer on` | View/debug system extensions | [M10] |
| System Information › USB (`system_profiler SPUSBDataType`) | Device tree and speed | **to be verified** |
| Wireshark (XHC20 interface) | USB can be captured from macOS High Sierra + Wireshark 2.4/libpcap 1.9; `sudo ifconfig XHC20 up` is required; Catalina and later are said to need SIP turned off | [M21] (Wireshark official Wiki; the original wording is “apparently”, treated as **to be verified**)|

## Mapping to Windows

| Windows | macOS |
|---|---|
| WinUSB (user-space access) | IOUSBHost framework [M1] |
| KMDF USB client driver | USBDriverKit dext (user space!) [M3] |
| UMDF 2 | The overall idea of DriverKit is closer to UMDF (the driver runs in user space) [M2] |
| hidclass + HID minidriver / filter driver | HIDDriverKit [M4] |
| VHF | CoreHID HIDVirtualDevice / HIDDriverKit virtual device [M6][M9] |
| Driver signing (EV certificate + Hardware Dev Center signature) | DriverKit entitlement approval + Developer ID + notarization [M7][M12] |
| UsbView / USB ETW | IORegistryExplorer / Wireshark XHC20 |

## References

### Source group 1

- [M1] IOUSBHost https://developer.apple.com/documentation/iousbhost
- [M2] DriverKit https://developer.apple.com/documentation/driverkit
- [M3] USBDriverKit https://developer.apple.com/documentation/usbdriverkit
- [M4] HIDDriverKit https://developer.apple.com/documentation/hiddriverkit
- [M5] IOHIDManager.h https://developer.apple.com/documentation/iokit/iohidmanager_h
- [M6] CoreHID https://developer.apple.com/documentation/corehid ; HIDVirtualDevice https://developer.apple.com/documentation/corehid/hidvirtualdevice
- [M7] Requesting entitlements for DriverKit development https://developer.apple.com/documentation/driverkit/requesting-entitlements-for-driverkit-development
- [M8] Deprecated Kernel Extensions and System Extension Alternatives https://developer.apple.com/support/kernel-extensions/

### Source group 2

- [M9] Entitlements (the DriverKit/HID/System Extension keys) https://developer.apple.com/documentation/bundleresources/entitlements , for example https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.driverkit.transport.usb
- [M10] Debugging and testing system extensions https://developer.apple.com/documentation/driverkit/debugging-and-testing-system-extensions
- [M11] Communicating between a DriverKit extension and a client app (SIP, dext developer-mode notes) https://developer.apple.com/documentation/driverkit/communicating-between-a-driverkit-extension-and-a-client-app
- [M12] Notarizing macOS software before distribution https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution
- [M13] Allow USB and other accessories to connect to your Mac https://support.apple.com/en-us/102282
- [M14] IOKit https://developer.apple.com/documentation/iokit
- [M15] SystemExtensions https://developer.apple.com/documentation/systemextensions
- [M16] Same as [M11] (install confirmation and the user-client sample)

### Source group 3

- [M17] CoreBluetooth https://developer.apple.com/documentation/corebluetooth
- [M18] IOUSBHostControllerInterface https://developer.apple.com/documentation/iousbhost/iousbhostcontrollerinterface
- [M19] Apple Platform Security: Activating data connections securely https://support.apple.com/guide/security/activating-data-connections-securely-sec5044aad1b/web
- [M20] About Lockdown Mode https://support.apple.com/en-us/105120
- [M21] Wireshark Wiki CaptureSetup/USB https://wiki.wireshark.org/CaptureSetup/USB

## Items to be confirmed

### Confirmation group 1

- [ ] …driver engineers. Sources are limited to developer.apple.com and support.apple.com. Kernel implementations Apple has not published are marked **to be verified**.…
- [ ] …There is no USB device (gadget) mode API for third parties (a negative conclusion, **to be verified**).…
- [ ] …usb | A cross-platform library (based on IOKit on macOS) | — | Project official site https://libusb.info/ ; implementation details **to be verified**…
- [ ] …such as vendor ID / product ID) [M9]; the concrete writing of IOKitPersonalities in Info.plist follows the Xcode template (**to be verified**: not checked key by key this round).…
- [ ] …A BLE HID peripheral | The system Bluetooth stack acts as the HoG host, and the device appears in the HID system (**to be verified**: Apple did not describe the HoG internal implementation in the pages fetched this round); a custom GATT service uses CoreBluetooth…
- [ ] …only host-mode capability was seen in the IOUSBHost/USBDriverKit documentation [M1][M3] (“completely absent” is a negative conclusion, **to be verified**).…
- [ ] …rollerInterface` class (marked macOS 10.15+). From the name it is related to a user-space host-controller interface, but the official page has no explanatory text, and the use is **to be verified** [M18].…
- [ ] …USB device power/suspend policy is managed by the system, and a DriverKit driver takes part through the IOService power interface; the concrete API documentation was not fetched this round, **to be verified**.…

### Confirmation group 2

- [ ] …the matched driver | IORegistryExplorer is distributed with Apple “Additional Tools for Xcode” (**to be verified**: the download page requires a login, not checked this round)…
- [ ] …System Information › USB (`system_profiler SPUSBDataType`) | Device tree and speed | **to be verified**…
- [ ] …Catalina and later are said to need SIP turned off | [M21] (Wireshark official Wiki; the original wording is “apparently”, treated as **to be verified**)…
