---
title: "Wireless Overview and the USB Intersection"
layer: 枝干/无线关联
doc-path: 50-枝干-无线关联/00-无线概览与USB交汇.md
---
# Wireless Overview and the USB Intersection

> 🌿 Knowledge-tree location: trunk → branch [wireless] → leaf [00 Wireless overview]
> ⬆️ Parent: none (root node of this branch; above it, the trunk [02 Architecture and layered model](../10-树干-USB核心/02-体系架构与分层模型.md))

---

<!-- overview -->
**Section overview (mind map)**

```mermaid
mindmap
  %% size: large — wireless section overview
  root(("Wireless"))
    BLE stack
      Architecture and HCI
      Link layer and PHY
      Advertising and connections
      ATT and GATT
      GAP · SMP pairing
    Intersections with USB
      HOGP: HID over GATT
      Wireless USB<br/>and MA-USB history
    Classic Bluetooth and audio
      Classic Bluetooth vs BLE
      Classic profiles
      A2DP and AVDTP
      LE Audio and LC3
    Advanced capabilities
      Mesh networking
      Direction finding and channel sounding
    Parameter tables
      LLCP control procedures
      RF PHY parameters
      Standard UUIDs
```

## 1. One thing that must be said first

**BLE (Bluetooth Low Energy) does not depend on USB.** It has its own radio (RF, Radio Frequency), link layer (LL, Link Layer), and host stack (L2CAP/ATT/GATT). From a protocol standpoint it is a kingdom of its own. It is filed under the "USB knowledge tree" because real products force **three unavoidable intersections**:

| Intersection | In one sentence | Typical form |
|---|---|---|
| (a) Bluetooth adapter | HCI (Host Controller Interface) runs on the USB bus | USB Bluetooth dongle, motherboard Bluetooth |
| (b) HID across transports | The same HID Report Descriptor serves both USB and BLE (HOGP) | Dual-mode keyboard; a Bluetooth mouse becomes wired when plugged in |
| (c) 2.4G proprietary wireless dongle | A "translator" between a vendor proprietary RF protocol and USB-HID | Logitech Unifying, Razer HyperSpeed keyboard/mouse kits |

This page is article 1 of the branch, and it is devoted to those three intersections. The BLE subtree that follows has 17 articles on BLE itself, and it refers back to USB only where necessary.

## 2. The whole picture

```mermaid
flowchart TB
    subgraph 有线世界["Wired world"]
        USB["USB bus<br/>trunk"]
        HIDUSB["USB-HID class"]
        USB --> HIDUSB
    end
    subgraph 无线世界["Wireless world"]
        BT["Bluetooth BR/EDR classic Bluetooth"]
        BLE["Bluetooth Low Energy BLE"]
        PRIV["2.4G proprietary protocol<br/>Unifying / HyperSpeed, etc."]
        WIFI["Wi-Fi 802.11"]
    end
    subgraph 交汇点["Intersection points"]
        A["(a) HCI over USB<br/>Wireless Controller class 0xE0"]
        B["(b) HID Report Descriptor across transports<br/>HOGP = HID over GATT"]
        C["(c) dongle translator<br/>proprietary protocol ↔ USB-HID"]
    end
    USB -->|"enumerates a Bluetooth controller"| A --> BT
    A --> BLE
    HIDUSB -.->|"the same descriptor"| B --> BLE
    USB -->|"enumerates a HID composite device"| C --> PRIV
    WIFI -.->|"historical dead branch: WUSB / MA-USB"| USB
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C os
    class USB,HIDUSB hw
    class BT,BLE,PRIV,WIFI state
```

## 3. Intersection (a): a Bluetooth adapter is HCI over USB

Bluetooth controllers on a PC are almost always attached to the USB bus (an onboard chip is internally USB or PCIe; USB is the most common). The host stack (Host) and the controller (Controller) exchange HCI commands, events, and data packets. When the HCI transport (HCI Transport) is USB:

- **Device class**: Wireless Controller, `bDeviceClass = 0xE0`, subclass `0x01` (RF Controller), protocol `0x01` (Bluetooth).
- **Endpoint layout** (convention): the control endpoint carries HCI Command/Event, an interrupt IN endpoint delivers HCI Events, bulk endpoints carry ACL data, and isochronous (ISO) endpoints carry classic Bluetooth audio. Details are in the dedicated page.
- From the OS: Linux `btusb` and the Windows Bluetooth stack load firmware through this interface (many dongles, after enumeration, still need a vendor firmware download on the interface named by `bInterfaceNumber`, such as Broadcom/Intel `.hex/.dfu`).

👉 See: [05 Bluetooth controller class — HCI over USB](../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)
The role of HCI in the BLE subtree: [01 Bluetooth architecture and HCI](BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md)

## 4. Intersection (b): the HID Report Descriptor across transports

One of the most elegant parts of HID (Human Interface Device) is that the **Report Descriptor is transport-independent**: the Usage/Item system in one descriptor can carry Input/Output/Feature reports on a USB interrupt endpoint, and the same report bytes on a BLE GATT characteristic (Report Map `0x2A4B`).

- USB side: `wValue` of `GET_REPORT/SET_REPORT` = (report type in the high byte + report ID in the low byte).
- BLE side: HOGP (HID over GATT) uses the Report Reference descriptor `0x2908` to mark each Report characteristic with (report ID + report type). The encoding is **isomorphic** to USB `wValue`.
- The same keyboard controller therefore uses USB-HID when the cable is plugged in and BLE-HOGP when it is unplugged, and only one descriptor is maintained.

👉 See: [02 Report descriptors and Item encoding](../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md), [10 HID across transports: I2C and BLE](../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md), and [07 HOGP — HID over GATT](BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) in this branch

## 5. Intersection (c): 2.4G proprietary-protocol dongles

The structure of a "wireless keyboard and mouse kit" (Logitech Unifying, Razer HyperSpeed/Lightspeed, Rapoo proprietary protocols, and similar):

```mermaid
flowchart LR
    K["Keyboard/mouse<br/>proprietary 2.4G RF SoC"] -->|"vendor proprietary protocol<br/>(not Bluetooth)"| D["USB dongle receiver<br/>nRF24-class chip"]
    D -->|"enumerates as a USB-HID composite"| OS["Operating system<br/>sees only a standard keyboard and mouse"]
    D -->|"vendor extension protocol (e.g. Logitech HID++)"| K
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class K,D,OS hw
```

Key points:

1. **Inside the dongle is an nRF24-class 2.4G proprietary-protocol chip** (early Logitech dongles commonly used the Nordic nRF24 family), with a proprietary frame format, proprietary hopping, and proprietary encryption (AES-128 for Unifying). It is completely incompatible with Bluetooth on the air.
2. **The OS is unaware of any of that**: the dongle enumerates on USB as a standard HID composite (keyboard interface + mouse interface + vendor HID interface) and uses the generic HID class driver, **so it works as soon as it is plugged in, with no driver install**.
3. **Why vendors still build a proprietary protocol**: latency is lower and under their control (Razer HyperSpeed supports an 8000 Hz report rate, well beyond typical BLE HID), power can be tuned freely, one dongle can pair with many devices (one dongle for six devices), and they are not dragged along by Bluetooth stack versions.
4. The cost: lose the dongle and the set is crippled (in recent years Logitech has improved this with the "bolt" USB-C receiver and cross-machine linking); security researchers have called it out (after MouseJack-class vulnerabilities, Unifying firmware added AES).

## 6. The "official" wireless USB, historically (one paragraph)

Before BLE and 2.4G proprietary schemes won, USB-IF pushed two generations of official "wireless USB": **Certified Wireless USB (WUSB, 2005 specification, based on UWB ultra-wideband, 480 Mbps at 3 m)** and **MA-USB (Media Agnostic USB, 2014/2015, mapping USB onto any medium such as WiGig 802.11ad)**. Neither formed a market. They are genuine "dead branches" on the knowledge tree — dead branches still get hung on the tree; the reason is in [99 Wireless USB and MA-USB history](99-WirelessUSB与MA-USB历史.md).

## 7. OS view: enumeration of the three dongle types

| | Bluetooth adapter | 2.4G proprietary dongle | Wired state of a dual-mode keyboard/mouse |
|---|---|---|---|
| Device that enumerates | Wireless Controller class 0xE0/0x01/0x01 | HID class composite (keyboard + mouse + vendor interface) | HID class composite |
| Driver required | OS built-in Bluetooth stack (Linux btusb / Windows Bluetooth stack) | None (generic HID driver) | None |
| Where reports come from | Host stack via HCI → BLE controller → HOGP | Dongle receives proprietary RF frames → translates them into HID reports | The device reports them directly |
| What disconnect looks like | Bluetooth link drops; the device icon disappears | The dongle stays; the device is "always plugged in" | It becomes purely wired again |

## 8. Common misconceptions

1. **"Unifying is Bluetooth"** — wrong. Unifying/HyperSpeed is a proprietary 2.4G protocol. The air interface is incompatible with Bluetooth; the dongle merely happens to use a USB connector.
2. **"Wireless keyboards and mice need a driver"** — basic keyboard and mouse functions do not: the dongle enumerates as standard HID, and keycodes, the wheel, and motion use standard reports. A driver is only for vendor extensions (macros, lighting, battery display, such as the Logitech HID++ protocol, on the vendor HID interface).
3. **"A Bluetooth adapter is just an antenna"** — it is a complete BLE/BR-EDR controller (PHY+LL+HCI). The other half of the stack (L2CAP/ATT/GATT/SMP) runs in the operating system.
4. **"BLE HID uses a special channel"** — it is not special: on a PC the path of a BLE keyboard/mouse report is `HOGP(GATT) → BLE controller → HCI over USB → OS Bluetooth stack → kernel HID subsystem`, and it joins the same HID core as a wired USB keyboard or mouse.

## 9. Selection decision tree

```mermaid
flowchart TB
    S["Peripheral needs to connect to a PC/phone"] --> Q1(["Need cross-platform / phone connection?"])
    Q1 -->|"yes"| Q2(["Need audio or high speed?"])
    Q2 -->|"audio stream"| CL["Classic Bluetooth A2DP/HFP<br/>or LE Audio"]
    Q2 -->|"low-rate data / HID"| BLEC["BLE (HOGP if keyboard/mouse)"]
    Q1 -->|"no / PC only"| Q3(["Extremely sensitive to latency / report rate?"])
    Q3 -->|"yes (gaming peripheral)"| PRIV["2.4G proprietary dongle"]
    Q3 -->|"no"| Q4(["Need very high bandwidth?"])
    Q4 -->|"yes"| WIRED["USB direct (wired)"]
    Q4 -->|"no"| PRIV2["2.4G dongle or BLE, depending on power"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class S,CL,BLEC,PRIV,WIRED,PRIV2 state
    class Q1,Q2,Q3,Q4 decision
```

| Dimension | USB direct | Classic Bluetooth BR/EDR | BLE | 2.4G proprietary dongle |
|---|---|---|---|---|
| Bandwidth | Highest (GB class) | ≈2–3 Mbps (EDR) | ≈0.7–1.4 Mbps effective | Vendor-defined (typically 1–2 Mbps) |
| Latency | Lowest | Medium | Higher (connection interval floor 7.5 ms+) | Lowest (gaming-grade 1 ms reports are reachable) |
| Power | Not applicable to a wireless peripheral | High | Extremely low | Low (continuous radio; uses more than BLE) |
| Phones and tablets | No | Yes | Yes | No (no dongle slot) |
| Pairing / driver | Plug and play | Pairing required | Pairing required | Plug in the dongle and use it |
| Typical products | Wired keyboard/mouse, USB flash drive | Headphones, speakers | Sensors, tags, BLE keyboard/mouse | Gaming keyboard/mouse, wireless earbud case |

## 10. File guide for this branch

| File | Contents |
|---|---|
| [00 Wireless overview and the USB intersection](00-无线概览与USB交汇.md) | This page: panorama of the three intersections |
| [99 Wireless USB and MA-USB history](99-WirelessUSB与MA-USB历史.md) | Dead branch: rise and fall of two generations of official wireless USB |
| [BLE / 00 BLE overview](BLE-低功耗蓝牙/00-BLE概述.md) | Bluetooth version history and where BLE sits |
| [01 Bluetooth architecture and HCI](BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md) | Controller/Host architecture, HCI, L2CAP |
| [02 Link layer and physical layer](BLE-低功耗蓝牙/02-链路层与物理层.md) | Band, PHY, packet structure, hopping, encryption |
| [03 Advertising and connections](BLE-低功耗蓝牙/03-广播与连接.md) | Advertising PDUs, AD structure, connection setup |
| [04 ATT and GATT](BLE-低功耗蓝牙/04-ATT与GATT.md) | Attribute protocol and Generic Attribute Profile |
| [05 GAP and connection management](BLE-低功耗蓝牙/05-GAP与连接管理.md) | Roles, address system, discovery and bonding |
| [06 SMP security and pairing](BLE-低功耗蓝牙/06-SMP安全与配对.md) | Pairing, keys, encryption, and the attack surface |
| [07 HOGP — HID over GATT](BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) | BLE keyboards and mice: back onto the main road of the USB knowledge tree |
| [08 Classic Bluetooth and BLE compared](BLE-低功耗蓝牙/08-经典蓝牙与BLE对比.md) | BR/EDR vs BLE, LE Audio, selection |
| [09 LE Audio and LC3](BLE-低功耗蓝牙/09-LEAudio与LC3.md) | LE Audio, LC3, broadcast audio |
| [10 Mesh networking overview](BLE-低功耗蓝牙/10-Mesh网络概述.md) | Mesh flooding, relay, and the GATT bearer |
| [11 Classic Bluetooth profiles in detail](BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md) | HID / HFP / AVRCP / A2DP skeleton |
| [12 LLCP control procedures](BLE-低功耗蓝牙/12-LLCP控制过程全表.md) | Full link-layer control opcode table |
| [13 Direction finding and channel sounding](BLE-低功耗蓝牙/13-测向与信道探测.md) | AoA/AoD and Channel Sounding |
| [14 RF physical-layer parameters](BLE-低功耗蓝牙/14-RF物理层参数全表.md) | PHY, transmit power, and sensitivity |
| [15 A2DP codecs and AVDTP parameters](BLE-低功耗蓝牙/15-A2DP编解码与AVDTP参数.md) | SBC/AAC bit level and AVDTP signaling |
| [16 Standard UUID tables](BLE-低功耗蓝牙/16-标准UUID全表.md) | SIG Assigned Numbers standard UUIDs |

## Related nodes

- [10 trunk — USB core / 02 Architecture and layered model](../10-树干-USB核心/02-体系架构与分层模型.md) — layered-model comparison
- [10 trunk — USB core / 08 Enumeration and standard requests](../10-树干-USB核心/08-枚举流程与标准请求.md) — how a dongle enumerates
- [20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)
- [20 device-class protocols / HID / 10 HID across transports: I2C and BLE](../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)
- [99 Wireless USB and MA-USB history](99-WirelessUSB与MA-USB历史.md)
