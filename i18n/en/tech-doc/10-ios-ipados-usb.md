# Architecture document: iOS / iPadOS USB (MFi, iPad DriverKit, and accessory security)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `developer.apple.com, support.apple.com, mfi.apple.com (fetched 2026-11-28)` ｜ Last checked: 2026-11-28 ｜ Scope: `ExternalAccessory, DriverKit(iPadOS), USBDriverKit, GameController, CoreBluetooth, wired-accessory settings` ｜ lang: en

## Overview

iOS is the most closed USB platform: a third-party App has no general USB host API, only **4 channels** — MFi/ExternalAccessory, the system’s built-in standard-class drivers, DriverKit on an M-series iPad, and Bluetooth. Starting with iPhone 15 the connector is USB-C, and Pro models with a USB 3 cable can reach 10 Gbit/s. A negative conclusion of the form “some API does not exist” cannot be proved by a single official page, and is marked **to be verified** in every case.

**TL;DR**

- A private-protocol accessory: the MFi Program + ExternalAccessory, and the accessory vendor decides which Apps can communicate.
- A custom USB device: only an M-series iPad can use USBDriverKit, and the driver is distributed with the App.
- There is no HIDDriverKit, CoreHID is macOS only, and iOS has no public raw HID report API (**to be verified**).
- Security: a new data connection is not allowed after the device has been locked for more than 1 hour, and known accessories are remembered for 30 days.

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

## Key Facts (verified)

| # | Fact | Value / notes | Source |
|---|---|---|---|
| 1 | ExternalAccessory framework | Communicate with an **MFi accessory** | [I1] |
| 1.2 | ExternalAccessory framework | The physical connections described officially are Apple Lightning / 30-pin, or Bluetooth | [I1] |
| 1.3 | ExternalAccessory framework | iOS/iPadOS 3.0+ | [I1] |
| 2 | Who can communicate with an MFi accessory | The **accessory manufacturer** decides which third-party Apps may communicate; the App declares protocol strings in Info.plist `UISupportedExternalAccessoryProtocols` | [I1][I2] |
| 3 | EA core classes | `EAAccessoryManager` (identify connected accessories, connect/disconnect notifications), `EASession` (the communication session with an accessory) | [I2] |
| 4 | An iPad/iPhone App running on an Apple silicon Mac | **Cannot** connect an external accessory through ExternalAccessory | [I1] |
| 5 | MFi Program | Provides technical specifications and resources for accessories that connect to Apple devices by wire or wirelessly (including categories such as game controllers, CarPlay, power, and cables)| [I3] |
| 6 | DriverKit on iPadOS | The DriverKit framework is iOS/iPadOS 16.0+ | [I4][I5] |
| 6.2 | DriverKit on iPadOS | **Requires an M-series iPad** | [I4][I5] |
| 6.3 | DriverKit on iPadOS | The driver is discovered and upgraded automatically by the system with the host App (SystemExtensions is not needed) | [I4][I5] |
| 7 | USBDriverKit on iPadOS | Usable on iPadOS devices with an M-series chip | [I6] |
| 8 | HIDDriverKit | The documentation marks it **macOS only** → there is no HID dext on iPad | [I7] |
| 9 | Entitlements specific to iPadOS | `com.apple.developer.driverkit.communicates-with-drivers` (an App may communicate with a driver), `com.apple.developer.driverkit.allow-third-party-userclients` (a driver accepts a third-party user client), both iOS/iPadOS 16.0+ | [I8] |
| 10 | iPhone USB-C | iPhone 15 and later are USB-C | [I9] |
| 10.2 | iPhone USB-C | Pro models (iPhone 15 Pro through 18 Pro and others) with a USB 3 cable can reach **USB 3.2 Gen 2 10 Gbit/s** | [I9] |
| 10.3 | iPhone USB-C | DisplayPort to a USB-C display up to 4K 60Hz | [I9] |
| 10.4 | iPhone USB-C | Supports standards-based accessories such as external storage, displays, microphones, and USB Ethernet adapters | [I9] |
| 10.5 | iPhone USB-C | Can power AirPods/Apple Watch and similar | [I9] |
| 11 | Wired-accessory authorization (the evolution of USB Restricted Mode) | Settings › Privacy & Security › Wired Accessories. USB-C models: Always Ask / Ask for New Accessories / Automatically Allow When Unlocked (default) / Always Allow; Lightning models have only the last two. Storage-class accessories **always** require unlocking first | [I10] |
| 12 | Data-connection activation rules | After being locked for more than 1 hour, a new data connection is not allowed until unlock | [I11] |
| 12.2 | Data-connection activation rules | During that time only accessories that were previously connected while unlocked are allowed (remembered for 30 days) | [I11] |
| 12.3 | Data-connection activation rules | If no accessory data connection has been established for more than 3 days, a new connection is forbidden immediately after the screen locks | [I11] |
| 13 | GameController | iOS/iPadOS 7.0+ | [I12] |
| 13.2 | GameController | Supports third-party controllers such as DualShock 4, DualSense, and Xbox, plus mouse, keyboard, Siri Remote, and racing wheels | [I12] |
| 13.3 | GameController | Can also display a virtual controller | [I12] |
| 14 | CoreHID | The documentation marks **macOS 15+ only**; not available on iOS | [I13] |
| 15 | CoreBluetooth | iOS/iPadOS 5.0+, BLE GATT central/peripheral API | [I14] |

## Access paths: four channels, and only iPad can write a driver

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    ACC1["<b>MFi accessory</b>"]
    ACC2["<b>Standard USB-C accessory</b>"]
    ACC3["<b>Custom USB device</b><br/><span style='color:#6b7280;font-size:12px'>M-series iPad only</span>"]
    ACC4["<b>BLE device</b>"]
    EA["<b>ExternalAccessory</b>"]
    SYS["<b>Built-in class drivers</b>"]
    GC["<b>GameController</b>"]
    DK["<b>USBDriverKit dext</b>"]
    APP["<b>Host App</b><br/><span style='color:#6b7280;font-size:12px'>communicates-with-drivers</span>"]
    CB["<b>CoreBluetooth</b>"]
    ACC1 -->|"<b>①</b> protocol string"| EA
    ACC2 -->|"<b>②</b> system driver"| SYS
    SYS --> GC
    ACC3 -->|"<b>③</b> DriverKit"| DK
    DK -->|"user client"| APP
    ACC4 -->|"<b>④</b> GATT"| CB
    classDef outside fill:#f3f4f6,stroke:#6b7280,color:#374151
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef service fill:#dcfce7,stroke:#16a34a,color:#14532d
    class ACC1,ACC2,ACC3,ACC4 outside
    class EA,GC,APP,CB renderer
    class SYS driver
    class DK service
```

① through ④ are the four channels; the green dext exists only on an M-series iPad, and other models can only take ①②④.

## MFi and ExternalAccessory

- Applies to: an accessory that needs to exchange private-protocol data with an App (POS, medical, industrial, and similar). The flow: join the MFi Program to obtain the specification and certified components → the accessory declares a protocol string → the App declares it in `UISupportedExternalAccessoryProtocols` → at runtime discover with `EAAccessoryManager` and open the input/output streams with `EASession` [I1][I2][I3].
- The official documentation still says Lightning/30-pin/Bluetooth; **the concrete transport of EA on a USB-C iPhone/iPad (for example whether it is iAP2 over USB) had no public official description found this round, to be verified**. The MFi specification itself can be read only by a registered member.

## DriverKit on an M-series iPad

- The same DriverKit/USBDriverKit code can target macOS and iPadOS; the official sample project contains both macOS and iPadOS App targets, and states that DriverKit on iPadOS needs an M-series iPad [I5].
- Deployment: on iPadOS the system discovers and upgrades the driver automatically with the host App [I4]; the App needs `communicates-with-drivers`, and the driver needs `allow-third-party-userclients` before it can accept a third-party user-client call [I8].
- Note: the platform metadata on the official entitlement page for `com.apple.developer.driverkit.transport.usb` lists only macOS 10.15+, while the USBDriverKit documentation also says it supports M-series iPadOS — the exact form of the entitlement required to match a USB device on iPadOS is **to be verified** [I6][I15].
- There is no HIDDriverKit → an HID driver cannot be written on iPad; an HID device can only go through built-in system support or GameController [I7][I12].

## USB-C and standard-class devices

- USB-C from iPhone 15 onward supports standards-based accessories (storage, display, microphone, Ethernet, SD card readers, CarPlay head units, and others) [I9]. These are handled by system drivers, and an App uses them through a high-level framework (Files, AVFoundation, and others), **not** by direct USB access.
- Rate: Pro models are USB 3 (10 Gbit/s, a USB 3 cable required) [I9]; a non-Pro model such as iPhone 15 Plus is written as USB 2 (up to 480 Mb/s) in the official tech specs, and the tech specs of the specific model win [I16].

## HID and BLE

- Keyboard/mouse/gamepad: built-in system support; an App reads input through GameController (`GCController`, keyboard/mouse objects) [I12]. Raw HID report-level access has no public API on iOS (**to be verified**).
- BLE: CoreBluetooth accesses a custom GATT service; a BLE HID (HoG) keyboard or mouse paired in the system Bluetooth settings is handled by the system (implementation details **to be verified**) [I14].

## Virtual USB / device mode

- When an iPhone/iPad is connected to a computer it acts as a USB device implemented by the system (sync, network tethering, and similar). **A third party has no gadget/device-mode API** (a negative conclusion, **to be verified**).
- There is no public virtual HID API (CoreHID is macOS only) [I13].

## Security model

- Wired-accessory authorization and USB Restricted Mode: see Key Facts #11–#12 [I10][I11]. A supervised device can have this setting controlled by Apple Configurator or MDM [I10].
- Connecting an accessory or a computer under Lockdown Mode requires the device to be unlocked [I17].
- Effect on hardware development: an automated test bench must allow for “a new accessory cannot establish a data connection after the screen has been locked for 1 hour”.

## Debug

- View system logs with Xcode device logs / Console.app (**to be verified**: official pages were not checked item by item).
- There is no user-available USB capture interface; protocol analysis needs an external hardware analyzer (**to be verified**).

## Mapping to Windows

| Windows | iOS/iPadOS |
|---|---|
| WinUSB user-space access | No general equivalent; an MFi device uses ExternalAccessory; an M-series iPad uses a USBDriverKit dext + App [I1][I6] |
| KMDF/UMDF driver | DriverKit (user space) on an M-series iPad only [I5] |
| HID API (HidD_*) | GameController (high level); no raw report API (**to be verified**)|
| Device installation/signing | App Store distribution + a DriverKit entitlement; MFi certification (on the accessory side) [I3][I8] |

## References

### Source group 1

- [I1] ExternalAccessory https://developer.apple.com/documentation/externalaccessory
- [I2] UISupportedExternalAccessoryProtocols https://developer.apple.com/documentation/bundleresources/information-property-list/uisupportedexternalaccessoryprotocols ; EAAccessoryManager https://developer.apple.com/documentation/externalaccessory/eaaccessorymanager ; EASession https://developer.apple.com/documentation/externalaccessory/easession
- [I3] MFi Program https://mfi.apple.com/
- [I4] DriverKit https://developer.apple.com/documentation/driverkit
- [I5] Communicating between a DriverKit extension and a client app (iPadOS needs an M-series chip) https://developer.apple.com/documentation/driverkit/communicating-between-a-driverkit-extension-and-a-client-app
- [I6] USBDriverKit https://developer.apple.com/documentation/usbdriverkit
- [I7] HIDDriverKit https://developer.apple.com/documentation/hiddriverkit
- [I8] Entitlements: communicates-with-drivers https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.driverkit.communicates-with-drivers ; allow-third-party-userclients https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.driverkit.allow-third-party-userclients

### Source group 2

- [I9] Charge and connect with the USB-C connector on your iPhone https://support.apple.com/en-us/105099
- [I10] Allow USB and other accessories to connect to your iPhone or iPad https://support.apple.com/en-us/111806
- [I11] Apple Platform Security: Activating data connections securely https://support.apple.com/guide/security/activating-data-connections-securely-sec5044aad1b/web
- [I12] Game Controller https://developer.apple.com/documentation/gamecontroller
- [I13] CoreHID https://developer.apple.com/documentation/corehid
- [I14] Core Bluetooth https://developer.apple.com/documentation/corebluetooth
- [I15] com.apple.developer.driverkit.transport.usb https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.driverkit.transport.usb
- [I16] iPhone 15 Plus - Tech Specs https://support.apple.com/en-us/111830 (lists “USB 2 (up to 480Mb/s)”)

### Source group 3

- [I17] About Lockdown Mode https://support.apple.com/en-us/105120

## Items to be confirmed

### Confirmation group 1

- [ ] …USB-C, and Pro models with a USB 3 cable can reach 10 Gbit/s. A negative conclusion of the form “some API does not exist” cannot be proved by a single official page, and is marked **to be verified** in every case.…
- [ ] …There is no HIDDriverKit, CoreHID is macOS only, and iOS has no public raw HID report API (**to be verified**).…
- [ ] …in/Bluetooth; **the concrete transport of EA on a USB-C iPhone/iPad (for example whether it is iAP2 over USB) had no public official description found this round, to be verified**. The MFi specification itself can be read only by a registered member.…
- [ ] …the USBDriverKit documentation also says it supports M-series iPadOS — the exact form of the entitlement required to match a USB device on iPadOS is **to be verified** [I6][I15].…
- [ ] …oller (`GCController`, keyboard/mouse objects) reads input [I12]. Raw HID report-level access has no public API on iOS (**to be verified**).…
- [ ] …BLE: CoreBluetooth accesses a custom GATT service; a BLE HID (HoG) keyboard or mouse paired in the system Bluetooth settings is handled by the system (implementation details **to be verified**) [I14].…
- [ ] …e/iPad connected to a computer acts as a USB device implemented by the system (sync, network tethering, and similar). **A third party has no gadget/device-mode API** (a negative conclusion, **to be verified**).…
- [ ] …View system logs with Xcode device logs / Console.app (**to be verified**: official pages were not checked item by item).…

### Confirmation group 2

- [ ] …There is no user-available USB capture interface; protocol analysis needs an external hardware analyzer (**to be verified**).…
- [ ] …HID API (HidD_*) | GameController (high level); no raw report API (**to be verified**)…
