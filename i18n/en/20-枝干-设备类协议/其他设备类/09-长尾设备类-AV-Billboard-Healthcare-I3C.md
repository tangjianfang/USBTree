---
title: "A Quick Look at the Long-Tail Device Classes (AV / Billboard / Personal Healthcare / Type-C Bridge / I3C / Physical / Content Security, and others)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/09-长尾设备类-AV-Billboard-Healthcare-I3C.md
---
# A Quick Look at the Long-Tail Device Classes (AV / Billboard / Personal Healthcare / Type-C Bridge / I3C / Physical / Content Security, and others)

> 🌳 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [long-tail class collection]
> ⬆️ Sibling-directory reference: [../HID-人机接口设备/00-HID概述与定位.md](../HID-人机接口设备/00-HID概述与定位.md)
> Spec-text cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)

## 1. Why the "long-tail classes" are worth knowing

USB-IF has assigned more than 20 base class codes, but more than 95% of everyday traffic concentrates on a few classes such as HID (0x03), CDC (0x02/0x0A), MSC (0x08), Hub (0x09), UVC (0x0E), UAC (0x01), and printer (0x07). The remaining "long-tail" classes each have a job: some turned around and became key roles in the Type-C era (Billboard), and some peaked on the day they were published and now live only in enumeration logs (AV, Physical).

The practical value for an engineer is "**know it exists, and recognize it when you meet it**":

- When a capture/enumeration shows an unfamiliar bInterfaceClass, you can immediately judge "what this is, whether a driver must be installed, or whether the device is reporting an error";
- When troubleshooting a failed Type-C display, you know to look for Billboard instead of swapping cables over and over;
- Avoid confusing vendor-specific (0xFF) with some obscure standard class (the class-code quick reference is the master table at the end).

## 2. AV device class 0x10 (Audio/Video Devices)

| Item | Contents |
|---|---|
| Class code | bInterfaceClass 0x10 (interface level). Subclass 0x01 = AVControl, 0x02 = AVData video, 0x03 = AVData audio. Protocol 0x10 (IP_VERSION_01_00) |
| Position | USB-IF tried to unify audio/video devices with one class that "separates the control plane from the data plane" (the public specification is AV Devices 1.0, 2011-12-07). Control plane = the **command block pipe (CBP)** on the AVControl interface: a pair of bulk IN/OUT carries Command/Response/Notify/Null messages with a 16-byte fixed header (32-byte granularity); device capability is described with **AVDD (XML, avschema.xsd)** — note that it is **not** the AVC command set of 1394 (a common misreport, already checked against the AV 1.0 source text) |
| Descriptor points | AVControl and AVData are different interfaces, composed into a composite function by an IAD; the detailed message model and AVDD structure are in [10-AV device class in detail](10-AV设备类详解.md) |
| Driver support | Mainstream operating systems **have no built-in driver**. A vendor driver is required; the Windows/Linux ecosystem is almost empty |
| When you will meet it | Almost never — audio/video devices on the market were long ago covered by the **UAC + UVC combination** (see [../Audio-UAC/00-UAC概述.md](../Audio-UAC/00-UAC概述.md) and [../Video-UVC/00-UVC详解.md](../Video-UVC/00-UVC详解.md)): UVC handles the camera, UAC handles the audio, simple, drivers complete, no install. Adoption of the AV class is extremely low, and it can be treated as "a failed attempt at standardization"; enumerating and seeing 0x10 can basically be judged an old device or a special custom design |

## 3. Billboard 0x11: the Type-C topology notice board

Billboard (USB Billboard Device Class, current version 1.2.2) is **the most important one** among the long-tail classes — it is the key mechanism of the Type-C/USB4 era for solving "I plugged in a dock to cast the screen and nothing happened".

### 3.1 The problem it solves

A Type-C device container (such as a dock or an adapter) supports one or more Alternate Modes (AUM, such as DisplayPort and Thunderbolt). When **the cable is too old, the port does not support it, power is insufficient, or PD negotiation fails** and the Alternate Mode cannot be entered, the device container re-enumerates and additionally exposes a Billboard device, telling the host in standard USB fashion: "which modes I actually support, and why I did not enter one now". The semantic chain: the result of USB PD Discover Identity/Discover SVIDs/Discover Modes → translated into the Billboard descriptor → the operating system reads it and prompts the user.

### 3.2 Class code and descriptor points

| Item | Contents |
|---|---|
| Class code | **Device-level** bDeviceClass 0x11, bDeviceSubClass 0x00, bDeviceProtocol 0x00 (USB-IF specifies that 0x11 can appear only in the device descriptor) |
| Device form | A standalone Billboard device has only endpoint 0 (pure control transfer), with no bulk/interrupt endpoint; it can also coexist with the main function as one function of a composite device |
| bcdUSB | ≥ 0x0201 (BOS descriptor support is required). A high-speed device must also provide a Device Qualifier |
| BOS required |
> 🔍 Adversarial spot-check (evolve #28): Billboard Capability bDevCapabilityType=0x0D matches the Billboard 1.2.2 source text.
 **Container ID** (unique identifier of the device container across enumerations) + **Billboard Capability** (bDevCapabilityType = **0x0D**) |

Core fields of the Billboard Capability descriptor (hung under BOS):

| Offset | Field | Description |
|---|---|---|
| 3 | iAdditionalInfoURL | String index of the vendor help-page URL |
| 4 | bNumberOfAlternateOrUSB4Modes | Number of supported modes |
| 5 | bPreferredAlternateOrUSB4Mode | Preferred mode index (must be 0 when USB4 is supported; 0xFF = no preference) |
| 6-7 | VCONN Power | The VCONN power step the adapter needs (bits 2–0: 000b=1W to 110b=6W; bit15 = VCONN power is not needed) |
| 8-39 | bmConfigured (32-byte bitmap) | **2 status bits per mode**: 00b = error not specified, 01b = not attempted / already exited, 10b = attempted but **did not successfully enter**, 11b = configured successfully — system software decides what to show the user from this |
| 40-41 | bcdVersion | Descriptor version (0x0122 in the 1.2.2 spec; 0x0000 = a first-edition device) |
| 42 | bAdditionalFailureInfo | bit0 = failed because power was insufficient, bit1 = no USB PD communication |
| From 44 | Mode array (4 bytes each) | wSVID[n] (standard/vendor ID; USB4 uses **0xFF00**) + bAlternateOrUSB4Mode[n] (mode index) + iAlternateOrUSB4ModeString[n] (description string) |

Each mode may also be followed by an 8-byte **Billboard AUM Capability descriptor** (bDevCapabilityType = **0x0F**, that is "Billboard Ex capability" in the USB-IF BOS type table): mode index + the original Mode VDO (Vendor Defined Object) of that mode.

### 3.3 Host behavior and debug value

What the operating system does after reading Billboard (Windows as the example, per Microsoft's USB4 system-requirements document): discovering a Billboard device pops a notice of the "**device functionality might be limited**" kind (the settings page can see the status of each mode). macOS/Linux also have corresponding parse logic. So it is **the first entrance for debugging a failed Type-C display**:

```mermaid
flowchart TB
    A["Plug in a Type-C dock"] --> B(["Alternate Mode negotiation succeeded?"])
    B -->|"yes"| C["Enter DP/TBT mode and display normally"]
    B -->|"failed"| D["Device container re-enumerates"]
    D --> E["Expose Billboard device 0x11"]
    E --> F["OS reads Billboard Capability in BOS"]
    F --> G(["2-bit status of each mode in bmConfigured"])
    G -->|"10b"| H["Prompt that function is limited + help page"]
    G -->|"01b"| I["Prompt that the mode was not attempted"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class A,C,D,E,F,H,I state
    class B,G decision
```

Hands-on: the "new device" seen in Device Manager/`lsusb` in a failure scene is often Billboard (device-level 0x11). Expand BOS with `usbdev`/`lsusb -v` and you can see "which Alt Modes the cable/device supports, and which one failed". Quite a few USB3/USB4 dock controllers (such as TI, Realtek, and Cypress/Infineon designs) automatically switch to a Billboard persona on failure. The user does not need to install a driver — each system has it built in.

## 4. Personal Healthcare 0x0F (PHDC)

| Item | Contents |
|---|---|
| Class code | bInterfaceClass 0x0F (interface level), subclass/protocol 0x00 |
| Position | PHDC (Personal Healthcare Device Class, USB-IF 1.0, 2009) defines the data-exchange framework between a health/medical peripheral and the host: blood-pressure monitors, scales, glucose meters, thermometers, fitness sensors, and so on |
| Protocol-model outline | PHDC itself is only a **transport framework**: messages are packed and sent with quality of service (QoS, such as "latency/reliability first") and framing information marked by **metadata**; application-layer semantics are delegated to **IEEE 11073** (xHealth: the 11073-20601 optimized exchange protocol + 10101 nomenclature/object encoding) — the device first "associates" with the host, then reports the MDS (Medical Device System) object and its metric attributes |
| Descriptor points | Interface-level 0x0F/00/00 + a class function descriptor declaring capability; bulk endpoints carry data, and an interrupt endpoint is used for low-latency event hints (details are in the spec text) |
| Driver support | Mainstream desktop systems have no built-in driver. It is mostly seen on dedicated gateways/embedded Linux; the cross-platform counterpart is Bluetooth HDP health devices (also based on IEEE 11073) |
| When you will meet it | When tearing down old health peripherals or medical-device firmware. The status quo: this ecosystem has been largely replaced by **BLE GATT health profiles** (Health Thermometer, Blood Pressure, and so on) — BLE needs no gateway and connects straight to a phone, and the PHDC "USB health device" route is in fact little adopted |

## 5. USB Type-C Bridge 0x12

In one sentence: the **USB Type-C Bridge Device** defined by USB-IF (class code 0x12, interface level, subclass/protocol 0x00) is a debug/interoperability-test class device used to "bridge" two USB/Type-C ports together (such as a double-ended bridge, or a port-to-port pass-through test accessory). Both the spec and the products are extremely rare. Recognizing it when you meet it is enough; details are in the spec text.

## 6. I3C device class 0x3C (USB I3C Device Class)

| Item | Contents |
|---|---|
| Class code | bInterfaceClass 0x3C (interface level), subclass/protocol 0x00 |
| Position | A relatively new specification launched by USB-IF together with MIPI: **tunnel the I3C bus (MIPI I3C, Improved Inter-Integrated Circuit, backward compatible with I2C) onto USB**, so host software can access I3C/I2C peripherals attached on the device side (sensors, PMICs, touch, and so on) the way it operates a local bus |
| Descriptor points | Interface-level 0x3C/00/00; which slaves are on the bus, and each one's dynamic address and capability, are reported through class-specific descriptors/requests (details are in the spec text) |
| Driver support | Needs vendor or open-source stack support. Mainstream systems have no generic built-in driver |
| When you will meet it | Mainly **debug/prototype scenes**: a USB bridge on a development board/evaluation board (exposing onboard I3C sensors to a PC), a protocol analyzer, a sensor-hub production-test tool. It almost never appears as a "user-visible class" in a consumer product |

## 7. Physical 0x05 (Physical Interface Device)

| Item | Contents |
|---|---|
| Class code | bInterfaceClass 0x05, Physical Interface Device (PID) |
| Position | A class designed at the end of the last century (specification 1.0, 1997) for "input that has a physical dimension": force-feedback devices, motion/rehabilitation training equipment, 3D trackers, and so on. A physical-effect description mechanism was defined to go with it |
| Descriptor points | It brings its own class-specific vector/effect description system (details are in the spec text, and it is used in parallel with HID reports) |
| Driver support | Almost no modern system support; the ecosystem has died out |
| When you will meet it | Modern force-feedback devices actually all go through **HID** (see [../HID-人机接口设备/08-游戏手柄与摇杆.md](../HID-人机接口设备/08-游戏手柄与摇杆.md)) or vendor-specific; 0x05 now exists mainly in textbooks and citations of old specifications |

## 8. Content Security 0x0D

In one sentence: **Content Security** (class code 0x0D, interface level, subclass/protocol 0x00) is a class defined for content-protection/DRM (Digital Rights Management) delegation scenes. The specification was published in the early 2000s and adoption is extremely low. Worth noting: the USB content-protection transport protocol that actually landed, **STEP** (Stream Transport Efficient Protocol for content protection), is not hung on 0x0D. It is **EFh/06h/01h** under the Miscellaneous class — when you meet a content-protection-related enumeration, check 0xEF first.

## 9. Long-tail supplements for diagnostics and wireless

### 9.1 Diagnostic device class 0xDC (Diagnostic Device)

Diagnostic is not a subclass of CDC. It is the **independent top-level class 0xDC**, in two mainstream forms:

| Subclass/protocol | Name | Use |
|---|---|---|
| DCh/01h/01h | USB2 Compliance Device | The "standard load" device form for USB 2.0 electrical compliance testing (what a compliance tester simulates is this) |
| DCh/02h/01h | Debug Target | An xHCI **DbC (Debug Capability)** debug target: debug direct-connect at USB3 port level (such as an Intel DCI scheme, or a kernel debugger connecting straight to the target over USB3) |

DCh/03h–08h are also reserved for vendor trace protocols running on DbC/DvC (such as those related to Intel Trace Hub). They belong to silicon-vendor debug infrastructure and do not appear in ordinary products.

### 9.2 Non-Bluetooth subclasses of wireless controller class 0xE0

Under wireless controller class 0xE0, besides the most common Bluetooth (E0h/01h/01h, see [05-蓝牙控制器类-HCIoverUSB.md](05-蓝牙控制器类-HCIoverUSB.md)), there is a row of "allies":

| Subclass/protocol | Name | Status |
|---|---|---|
| E0/01/02 | Ultra WideBand Radio Control (UWB radio control) | Died out with Certified Wireless USB |
| E0/01/03 | RNDIS (RNDIS over a wireless bearer) | A rare combination |
| E0/01/04 | Bluetooth AMP Controller | Bluetooth high-speed sideband controller (802.11 AMP). It never took hold |
| E0/02/01–03 | Wireless USB Wire Adapter (host/device wire adapter) | The "wireless-to-USB" adapter of Certified Wireless USB. Obsolete |

### 9.3 Wireless-related subclasses of CDC

Under CDC (0x02), besides communication subclasses such as ACM/ECM/NCM, there are long-tail subclasses aimed at wireless terminals: **WHCM (Wireless Handset Control Model, subclass 0x08)**, device management (0x09), mobile direct line (0x0A), and so on, originating in the feature-phone-era form of "a phone as a USB peripheral"; details are in the CDC 1.2 specification, and they have basically vanished on modern smartphones (the CDC main line is in [../CDC-通信设备类/00-CDC概述.md](../CDC-通信设备类/00-CDC概述.md)).

## 10. Long-tail class quick-reference master table

| Class code | Name | One-sentence use | Driver status | Common carrier device |
|---|---|---|---|---|
| 0x05 | Physical Interface Device | Physical-effect description for force-feedback/motion/rehabilitation devices | No modern driver; died out | Ancient force-feedback joysticks |
| 0x0D | Content Security | DRM/content-protection delegation | No generic driver | Rare; content protection actually mostly uses EFh/06h STEP |
| 0x0F | Personal Healthcare (PHDC) | Health-data exchange based on IEEE 11073 | Needs a dedicated stack/gateway | Blood-pressure monitors, scales (largely replaced by BLE health classes) |
| 0x10 | Audio/Video (AV) | AVControl bulk command block pipe (CBP) + AVData streaming interfaces; capability described with AVDD (XML) | No mainstream built-in driver | Extremely low adoption; audio/video is already covered by UAC+UVC; see [10-AV device class in detail](10-AV设备类详解.md) |
| 0x11 | Billboard | The "notice board" for a failed Type-C Alternate Mode negotiation | Built into each system | USB-C docks/adapters (enumerated on failure) |
| 0x12 | USB Type-C Bridge | A dual-port-bridge debug/interoperability test accessory | No generic driver | Rare test accessories |
| 0x13 | Bulk Display Protocol | VESA's USB bulk display protocol | Needs a vendor driver | A small number of portable-screen/extension schemes |
| 0x14 | MCTP over USB | DTMF MCTP management-component message endpoint | BMC/server management stack | Server-management (BMC) channel |
| 0x3C | USB I3C Device Class | Tunnel an I3C/I2C bus for the host to access | Needs a vendor/open-source stack | Development-board bridges, protocol analyzers |
| 0xDC | Diagnostic Device | USB2 compliance-test load; xHCI DbC debug target | Tester/debug stack | Compliance testers, DCI/DbC debug links |
| 0xE0 | Wireless Controller | Radio controller (Bluetooth is only one of them) | Bluetooth is built in; the rest are obsolete | Bluetooth controllers, (historical) Wireless USB adapters |

```mermaid
flowchart LR
    Q["Enumerated an unfamiliar class code"] --> A(["0x11 Billboard?"])
    A -->|"yes"| B["Read the BOS capability: Alt Mode<br/>failure reason, display troubleshooting"]
    Q --> C(["0x0F PHDC?"])
    C -->|"yes"| D["Health device; look for an IEEE 11073 parser"]
    Q --> E(["0x3C I3C?"])
    E -->|"yes"| F["Bus tunnel; look for a dev-board/analyzer toolchain"]
    Q --> G(["0xDC diagnostic?"])
    G -->|"yes"| H["Compliance test/DbC debug target,<br/>do not install a generic driver"]
    Q --> I(["0x10 / 0x05 / 0x0D / 0x12?"])
    I -->|"yes"| J["A long-tail old class or a test accessory; check this article and the spec text"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class Q,B,D,F,H,J state
    class A,C,E,G,I decision
```

## Related nodes

- Parent index: [../00-设备类索引.md](../00-设备类索引.md)
- Billboard's context (Type-C/Alt Mode/PD): [../../30-枝干-接口与供电/02-USBType-C详解.md](../../30-枝干-接口与供电/02-USBType-C详解.md) and [../../30-枝干-接口与供电/05-AlternateMode与E-marker.md](../../30-枝干-接口与供电/05-AlternateMode与E-marker.md)
- The orthodox route for audio/video: [../Audio-UAC/00-UAC概述.md](../Audio-UAC/00-UAC概述.md), [../Video-UVC/00-UVC详解.md](../Video-UVC/00-UVC详解.md)
- The Bluetooth lead of 0xE0: [05-蓝牙控制器类-HCIoverUSB.md](05-蓝牙控制器类-HCIoverUSB.md)
- The fallback scheme for a custom interface: [06-WebUSB与厂商自定义类.md](06-WebUSB与厂商自定义类.md)
- The test-and-measurement mainstay outside the obscure standard classes: [08-USBTMC测试测量类.md](08-USBTMC测试测量类.md)
