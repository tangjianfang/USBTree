# Architecture document: Android USB (Host API, AOA, Gadget HAL, and HID)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `developer.android.com, source.android.com (including the Android 15 CDD), android.googlesource.com (fetched 2026-11-28)` ｜ Last checked: 2026-11-28 ｜ Scope: `android.hardware.usb, AOA/AOAv2, USB HAL, Gadget HAL, MTP/PTP, the input path` ｜ lang: en

## Overview

Android adds a framework layer on top of the Linux kernel USB stack (see [07-linux-usb-stack.md](07-linux-usb-stack.md)): the Host API requires Android **3.1 (API 12)** or later, peripheral mode goes through AOA (VID `0x18D1`, PID `0x2D00`–`0x2D05`), and the Android 15 CDD requires a handheld device with a peripheral port to implement AOA. The reader is an engineer who wants to do USB peripheral communication on a phone, or to use the phone as a virtual USB device.

**TL;DR**

- Host mode: `UsbManager` + per-device user authorization, no driver installed.
- Peripheral mode: the AOA handshake (requests 51 / 52 / 53); AOAv2 can also have the accessory inject HID.
- The device side is assembled by the Gadget HAL through ConfigFS, and MTP/PTP use FunctionFS.
- HID input goes kernel HID → evdev → EventHub → InputReader; the Bluetooth HID device role uses `BluetoothHidDevice` (API 28+).

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

## Key Facts (verified)

| # | Fact | Value / notes | Source |
|---|---|---|---|
| 1 | USB Host mode | Supported on Android 3.1+ | [D1] |
| 1.2 | USB Host mode | The API is in `android.hardware.usb` | [D1] |
| 1.3 | USB Host mode | The manifest needs `<uses-feature android:name="android.hardware.usb.host"/>`, minSdk ≥ 12 | [D1] |
| 2 | Main Host API classes | `UsbManager` (enumerate/communicate), `UsbDevice`, `UsbInterface`, `UsbEndpoint`, `UsbDeviceConnection` (synchronous/asynchronous transfers), `UsbRequest` (asynchronous request), `UsbConstants` (corresponding to Linux `linux/usb/ch9.h`)| [D1] |
| 3 | Key UsbDeviceConnection methods | `claimInterface(intf, force)`, `controlTransfer(...)`, `bulkTransfer(...)`, `getRawDescriptors()`, `getFileDescriptor()` (returns the native fd, which can be handed to native code/libusb)| [D3] |
| 4 | Permission model | ① Match through the intent filter `android.hardware.usb.action.USB_DEVICE_ATTACHED` + `res/xml/device_filter.xml` (VID/PID and others); after the user confirms, the App holds permission until the device disconnects; ② or an explicit `UsbManager.requestPermission()` dialog, with the result received by a broadcast | [D1][D2] |
| 5 | Accessory mode | The external accessory acts as the USB host and supplies power, and Android acts as the device | [D4] |
| 5.2 | Accessory mode | Introduced in Android 3.1 (API 12), backported to 2.3.4 (API 10, the `com.android.future.usb` add-on library) | [D4] |
| 5.3 | Accessory mode | The manifest uses `android.hardware.usb.accessory` | [D4] |
| 6 | AOA handshake | The accessory checks VID = Google `0x18D1` | [D5] |
| 6.2 | AOA handshake | PID `0x2D00` (accessory) or `0x2D01` (accessory+adb) means it is already in accessory mode | [D5] |
| 6.3 | AOA handshake | Otherwise send vendor request **51** Get Protocol → **52** send strings (manufacturer/model/description/version/URI/serial, ID 0–5, each string ≤256 bytes) → **53** Start, and the device re-enumerates | [D5] |
| 7 | AOAv2 | Adds audio output (**deprecated in Android 8.0**) and HID | [D6] |
| 7.2 | AOAv2 | PID `0x2D02`–`0x2D05` are the audio combinations | [D6] |
| 7.3 | AOAv2 | HID requests `ACCESSORY_REGISTER_HID`=54 and others, all through EP0 control requests, with no new interface | [D6] |
| 7.4 | AOAv2 | `SET_AUDIO_MODE`=58 | [D6] |
| 8 | CDD: peripheral mode | If the USB port of an Android 15 handheld device supports peripheral mode, it **MUST implement the AOA API**; if it supports host mode, it **MUST implement the USB audio class** | [D7] |
| 9 | CDD: exposing storage | A peripheral-mode device MUST provide a mechanism for the host to access shared storage, MAY use USB mass storage but SHOULD use MTP; SHOULD report USB device class 0x00 and interface name 'MTP' | [D7] |
| 10 | USB HAL | Starting with Android 8.0, USB command handling moved from init scripts to a native USB HAL daemon | [D8] |
| 10.2 | USB HAL | The HAL queries port status and performs data-role/power-role switches | [D8] |
| 10.3 | USB HAL | The Android 12 Gadget HAL adds NCM and APIs to query the HAL version / USB speed | [D8] |
| 11 | Gadget implementation | The Gadget HAL assembles functions through **ConfigFS** | [D9][D10][D11] |
| 11.2 | Gadget implementation | MTP/PTP are implemented as FunctionFS instances `ffs.mtp`/`ffs.ptp`, endpoints `/dev/usb-ffs/mtp/ep0..ep3` | [D9][D10][D11] |
| 11.3 | Gadget implementation | Starting with Android 14 the UVC function is added to `GadgetFunction.aidl`, and is likewise attached to ConfigFS | [D9][D10][D11] |
| 12 | USB camera (the device as UVC) | Android 14 QPR1+ can use the device as a USB webcam (UVC), provided by the DeviceAsWebcam service | [D11] |
| 13 | HID input path | Kernel HID/input driver → Linux input protocol (evdev) → EventHub reads → InputReader decodes by device class | [D12] |
| 14 | Bluetooth HID device role | `BluetoothHidDevice` (API 28+) lets Android act as a Bluetooth HID device (registerApp/sendReport); starting with Android 12 (S) the `BLUETOOTH_CONNECT` permission is required | [D13] |
| 15 | GKI | A unified core kernel; SoC/board support moves into loadable vendor modules, providing a stable KMI | [D14] |

## Architecture layers: App, system_server, HAL, and the kernel

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    %% size: large
    subgraph APP["App"]
        H["<b>USB Host API</b><br/><span style='color:#6b7280;font-size:12px'>UsbManager</span>"]
        AC["<b>Accessory API</b><br/><span style='color:#6b7280;font-size:12px'>UsbAccessory</span>"]
        BT["<b>android.bluetooth</b><br/><span style='color:#6b7280;font-size:12px'>BLE / BluetoothHidDevice</span>"]
    end
    subgraph FW["system_server"]
        US["<b>UsbService</b><br/><span style='color:#6b7280;font-size:12px'>UsbHostManager / UsbDeviceManager</span>"]
        IN["<b>InputFlinger</b><br/><span style='color:#6b7280;font-size:12px'>EventHub → InputReader</span>"]
        MTP["<b>MtpService</b>"]
    end
    subgraph HAL["HAL"]
        UH["<b>USB HAL</b><br/><span style='color:#6b7280;font-size:12px'>port status and roles</span>"]
        GH["<b>Gadget HAL</b><br/><span style='color:#6b7280;font-size:12px'>setCurrentUsbFunctions</span>"]
    end
    subgraph KN["Linux kernel (GKI + vendor modules)"]
        UC["<b>usbcore + xHCI / DWC3</b>"]
        HK["<b>HID core → input / evdev</b>"]
        G["<b>ConfigFS + FunctionFS + UDC</b>"]
        TC["<b>typec class / TCPM</b>"]
    end
    H -->|"<b>①</b> Binder"| US
    AC --> US
    US -->|"<b>②</b> host side"| UC
    US -->|"<b>③</b> device side"| G
    GH -->|"<b>④</b> ConfigFS"| G
    MTP --> G
    UH --> TC
    HK --> IN
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef main fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef service fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class H,AC,BT renderer
    class US,IN,MTP main
    class UH,GH service
    class UC,HK,G,TC driver
    %% fix-style: generated below, do not edit
    style APP fill:#dbeafe55,stroke:#2563eb,stroke-opacity:0.5,color:#1e3a8a
    style FW fill:#ffedd555,stroke:#ea580c,stroke-opacity:0.5,color:#7c2d12
    style HAL fill:#dcfce755,stroke:#16a34a,stroke-opacity:0.5,color:#14532d
    style KN fill:#fee2e255,stroke:#dc2626,stroke-opacity:0.5,color:#7f1d1d
```

① through ④ are the four entries by which the App and the HAL enter the kernel; the host side and the device side belong to different subsystems inside the kernel, and should not be mixed into one chain.

- `UsbDeviceManager` sets functions through the Gadget HAL, and binds MtpService when MTP/PTP is enabled [D15].

## USB Host API points

1. Manifest: `uses-feature android.hardware.usb.host`; if it should be launched automatically on insertion, the Activity adds a `USB_DEVICE_ATTACHED` intent filter and `device_filter.xml` [D1].
2. Permission: on an automatic match, the user’s confirmation authorizes until disconnect; otherwise `requestPermission()` [D1][D2].
3. Transfer: `claimInterface` → `controlTransfer`/`bulkTransfer` (synchronous) or `UsbRequest` (asynchronous, usable on an interrupt endpoint) [D1][D3].
4. Native: `getFileDescriptor()` takes the fd and hands it to NDK/libusb (how libusb is used on Android is in its official documentation, **to be verified**) [D3].
5. HID devices: the system kernel HID driver takes over a standard keyboard, mouse, or gamepad (into the input subsystem) [D12]; whether an App that uses the Host API to access an HID interface directly needs or can `force` claim depends on the specific device and system version, **to be verified**.

## Accessory mode and AOA (Android as a USB device)

- Applies when: Android cannot or does not want to be the host, and an external accessory (an MCU, a head unit) is the host [D4].
- The handshake flow is in Key Facts #6; `0x2D01` additionally provides an ADB interface, which helps development and debug [D5][D6].
- AOAv2 HID: an accessory can register several virtual HID devices with Android over EP0 (`ACCESSORY_REGISTER_HID` / `ACCESSORY_UNREGISTER_HID` / `ACCESSORY_SET_HID_REPORT_DESC` / `ACCESSORY_SEND_HID_EVENT`) — this is the official mechanism for **letting a peripheral inject HID into the phone without Android being the host** [D6].
- The CDD requires the peripheral port of a handheld device to implement AOA [D7].

## Device side: Gadget HAL, ConfigFS, MTP/PTP

- Android 8.0 introduced the USB HAL, replacing device-specific init scripts, for reasons that include a failed sysfs write that cannot be reported back, and restricted init operations [D8].
- Gadget functions (adb, mtp, ptp, rndis/ncm, midi, uvc…) are composed through ConfigFS; adb and MTP/PTP go through FunctionFS (`/dev/usb-ffs/adb`, `/dev/usb-ffs/mtp`) [D9][D10][D11].
- MTP: the CDD recommends exposing shared storage with MTP, compatible with the Android File Transfer reference host [D7]; the native implementation is in `frameworks/av/media/mtp` (MtpFfsHandle and others) [D10].
- Studying virtual USB: an Android device = a ready-made Linux gadget platform; on a rooted/engineering device ConfigFS can be operated directly (see the “device side” section of [07-linux-usb-stack.md](07-linux-usb-stack.md)), but a production device is managed exclusively by the Gadget HAL (**to be verified**: permission/SELinux details differ by vendor).

## HID: USB and Bluetooth/BLE

- USB HID: kernel HID driver → evdev → EventHub/InputReader; keyboard layout/keycode mapping is configured through `.kl`/`.kcm`/`.idc` files [D12][D16].
- The CDD specifies a mapping for USB-C headset HID buttons (for example Usage Page 0x0C Usage 0x0CD → `KEY_PLAYPAUSE` → `KEYCODE_MEDIA_PLAY_PAUSE`) [D7].
- BLE: the platform has built-in support for the BLE **central role** and provides an API (discover, query services, transfer) [D17]; a BLE HID keyboard or mouse (HoG) is handled by the system Bluetooth stack (the internal implementation, such as whether it goes through uhid, is **to be verified**).
- Android as an HID device: classic Bluetooth `BluetoothHidDevice` (API 28+) [D13]; on the USB side, AOAv2 HID (injected by the accessory) or the gadget `f_hid` (needs system/vendor support, **to be verified**).

## Power and Type-C

- The USB HAL is responsible for querying port status and switching data/power roles [D8]; underneath is the Linux typec class/TCPM (see `08-arm-embedded-usb.md`).
- Host-side autosuspend is managed by kernel runtime PM (the same as Linux); Android-specific policy is **to be verified**.

## Debug tools

| Tool | Use | Source |
|---|---|---|
| `adb shell dumpsys usb` | UsbService status (ports, functions, devices)| **to be verified** (did not appear in the official pages fetched this round)|
| `adb shell getevent` | View input events (HID → evdev)| **to be verified** |
| usbmon (needs root/debugfs) | The same as Linux | [L7] (see `07-linux-usb-stack.md`)|
| Capture the AOA handshake on an external PC (Wireshark/USBPcap) | — | See `12-cross-platform-comparison.md` |

## Mapping to Windows

| Windows | Android |
|---|---|
| WinUSB + WinUsb_ControlTransfer/ReadPipe | UsbDeviceConnection.controlTransfer/bulkTransfer [D3] |
| SetupDi enumeration + device-interface GUID | UsbManager.getDeviceList + intent filter [D1][D2] |
| INF binds a driver | device_filter.xml + user authorization (no driver install) [D1] |
| UFX (function controller) | Linux gadget + Gadget HAL [D8] |
| hidclass → Raw Input | HID core → evdev → InputReader [D12] |
| VHF | AOAv2 HID (injected on the accessory side); uhid inside the system (**to be verified**) [D6] |

## References

### Source group 1

- [D1] USB host overview https://developer.android.com/develop/connectivity/usb/host
- [D2] UsbManager https://developer.android.com/reference/android/hardware/usb/UsbManager
- [D3] UsbDeviceConnection https://developer.android.com/reference/android/hardware/usb/UsbDeviceConnection
- [D4] USB accessory overview https://developer.android.com/develop/connectivity/usb/accessory
- [D5] Android Open Accessory protocol 1.0 https://source.android.com/docs/core/interaction/accessories/aoa
- [D6] Android Open Accessory 2.0 https://source.android.com/docs/core/interaction/accessories/aoa2
- [D7] Android 15 Compatibility Definition (§7.7 USB, §7.6 storage, §7.8.2.2 headset HID mapping) https://source.android.com/docs/compatibility/15/android-15-cdd
- [D8] Implement USB HAL https://source.android.com/docs/core/permissions/usb-hal

### Source group 2

- [D9] device/google/crosshatch usb/UsbGadget.cpp (ffs.mtp/ffs.ptp link example) https://android.googlesource.com/device/google/crosshatch/+/master/usb/UsbGadget.cpp
- [D10] frameworks/av media/mtp/MtpDescriptors.h (/dev/usb-ffs/mtp/ep0..ep3) https://android.googlesource.com/platform/frameworks/av/+/master/media/mtp/MtpDescriptors.h
- [D11] Use a device as a webcam https://source.android.com/docs/core/camera/webcam
- [D12] Input https://source.android.com/docs/core/interaction/input
- [D13] BluetoothHidDevice https://developer.android.com/reference/android/bluetooth/BluetoothHidDevice
- [D14] Generic Kernel Image (GKI) project https://source.android.com/docs/core/architecture/kernel/generic-kernel-image
- [D15] frameworks/base UsbDeviceManager.java https://android.googlesource.com/platform/frameworks/base.git/+/master/services/usb/java/com/android/server/usb/UsbDeviceManager.java
- [D16] Input device configuration files https://source.android.com/docs/core/interaction/input/input-device-configuration-files ; Keyboard devices https://source.android.com/docs/core/interaction/input/keyboard-devices

### Source group 3

- [D17] Bluetooth Low Energy overview https://developer.android.com/develop/connectivity/bluetooth/ble/ble-overview

## Items to be confirmed

- [ ] …leDescriptor()` takes the fd and hands it to NDK/libusb (how libusb is used on Android is in its official documentation, **to be verified**) [D3].…
- [ ] …tem) [D12]; whether an App that uses the Host API to access an HID interface directly needs or can `force` claim depends on the specific device and system version, **to be verified**.…
- [ ] …ConfigFS can be operated directly (see the “device side” section of [07-linux-usb-stack.md](07-linux-usb-stack.md)), but a production device is managed exclusively by the Gadget HAL (**to be verified**: permission/SELinux details differ by vendor).…
- [ ] …**support and an API are provided (discover, query services, transfer) [D17]; a BLE HID keyboard or mouse (HoG) is handled by the system Bluetooth stack (the internal implementation, such as whether it goes through uhid, is **to be verified**).…
- [ ] …e` (API 28+) [D13]; on the USB side, AOAv2 HID (injected by the accessory) or the gadget `f_hid` (needs system/vendor support, **to be verified**).…
- [ ] …Host-side autosuspend is managed by kernel runtime PM (the same as Linux); Android-specific policy is **to be verified**.…
- [ ] …`adb shell dumpsys usb` | UsbService status (ports, functions, devices)| **to be verified** (did not appear in the official pages fetched this round)…
- [ ] …`adb shell getevent` | View input events (HID → evdev)| **to be verified**…
- [ ] …VHF | AOAv2 HID (injected on the accessory side); uhid inside the system (**to be verified**) [D6]…
