---
title: "BLE Overview"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/00-BLE概述.md
---
# BLE Overview

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [00 overview]
> ⬆️ Parent: [00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md)

---

Bluetooth Low Energy (BLE), marketed as "Bluetooth Smart", was finalized at the end of 2009 and published with **Bluetooth 4.0 (2010)**. It shares the 2.4 GHz band and the brand with classic Bluetooth (BR/EDR, Basic Rate / Enhanced Data Rate), but the PHY, link layer, and upper stack were almost entirely rewritten. How it meets the USB knowledge tree (HCI over USB, HOGP, 2.4G dongles) is in [00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md).

## 1. Bluetooth version history

| Version | Year | Key contents | Meaning for BLE |
|---|---|---|---|
| 1.0–1.2 | 1999–2003 | BR (Basic Rate, 1 Mbps, GFSK), first-generation hopping | Unrelated to BLE |
| 2.0 + EDR | 2004 | EDR (Enhanced Data Rate): π/4-DQPSK 2 Mbps, 8DPSK 3 Mbps | Classic Bluetooth speeds up |
| 2.1 | 2007 | SSP (Secure Simple Pairing) | Classic pairing is modernized; BLE later starts SMP separately |
| 3.0 + HS | 2009 | HS (High Speed): borrows 802.11 as an AMP high-speed channel | Unrelated to BLE; the route failed |
| **4.0** | **2010** | **BLE is born**: single-mode/dual-mode chips, the GATT/GAP/SMP outline | The watershed |
| 4.1 | 2013 | Transport-layer rework; a device may be Central and Peripheral at once | BLE 1.x fixes |
| 4.2 | 2014 | **Data Length Extension (DLE)**, LE Secure Connections (ECDH P-256), **CSA #2**, IPSP (6LoWPAN/IPv6) | BLE catches up on security and throughput |
| 5.0 | 2016 | **2M PHY**, **Coded PHY (long range)**, **extended advertising / periodic advertising**, advertising sets | Coverage and throughput both increase |
| 5.1 | 2019 | Direction finding: AoA/AoD (angle of arrival / angle of departure), GATT caching improvements | Indoor positioning |
| 5.2 | 2020 | **LE Audio** (LC3 codec, ISO channels), **EATT**, LE power control | Moves into audio |
| 5.3 | 2021 | Connection Subrating, channel classification improvements, advertising improvements | Detail work |
| 5.4 | 2023 | **PAwR** (periodic advertising with responses), **encrypted advertising data (EAD)** | Electronic shelf labels (ESL) |
| 6.0 | 2024 | **Channel Sounding (secure ranging)**, advertising coding selection, and more | Precise ranging, aimed at UWB |

```mermaid
flowchart TB
    BR["1.x/2.x/3.0<br/>BR/EDR classic Bluetooth"] -->|"4.0 (2010)<br/>added in parallel"| BLE["BLE<br/>low-energy branch"]
    BLE --> V42["4.2<br/>DLE + SC"]
    V42 --> V50["5.0<br/>2M/Coded/extended advertising"]
    V50 --> V52["5.2<br/>LE Audio/EATT"]
    V52 --> V54["5.4<br/>PAwR/EAD"]
    V54 --> V60["6.0<br/>Channel Sounding"]
    BR -.->|"coexist in parallel"| LEA["LE Audio<br/>gradually replaces A2DP"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class BR,BLE,V42,V50,V52,V54,V60,LEA state
```

Where to get the specification: the Bluetooth SIG (Special Interest Group) site publishes the *Bluetooth Core Specification* (currently take Core 5.4 / 6.0 as the reference; the full volumes are a free download after registration). The Core Spec defines protocols only; Profile/Service specifications (such as HOGP and BAS) are published separately. This subtree uses Core 5.4 terminology (Central/Peripheral replace the older Master/Slave).

## 2. BLE design goals

| Goal | Means |
|---|---|
| Run for years on a coin cell (CR2032) | Deep sleep plus microsecond-class wake-up; advertising and connections are event-based, and current is almost zero when there is no connection |
| Low chip cost | A single-mode BLE SoC can be as low as a few cents–a few dollars; the RF front end is extremely simple (GFSK, one modulation) |
| Coverage on phones and PCs | "Dual-mode" chips that share the 2.4 GHz RF front end with classic Bluetooth (standard in Wi-Fi+BT combo modules) |
| Interoperability | A unified GATT data model plus SIG standard service UUIDs, so "scan it and you can connect" across vendors |
| Acceptable throughput | Small data first; after 4.2 DLE + 5.0 2M PHY, practical throughput can exceed 1 Mbps |

The core philosophy: **BLE is designed for devices that "do not talk often, and say only a few bytes each time"** — this is the fundamental difference in temperament from classic Bluetooth (continuous streaming) and USB (deterministic bandwidth).

Read it against the USB knowledge tree:

| Dimension | USB (trunk) | BLE (this branch) |
|---|---|---|
| Time model | Host polling, deterministic bandwidth/latency | Event-driven (advertising/connection events); determinism yields to power |
| Power | Bus-powered 5 V / at most a few hundred mA | Self-powered, a µW-class budget |
| Error handling | Hardware CRC + retry (near-zero errors) | RF retransmission + supervision timeout drops the link; the link can "disappear" |
| Device discovery | Enumeration (the host pulls descriptors) | Advertising (the device pushes a calling card) |
| Rate philosophy | Fast enough, and ever faster | Good enough; sleep comes first |

Throughput reference (engineering figures; they move with the chip and the parameters): with LE 1M PHY and DLE off, practical throughput is about 0.6–0.7 Mbps; with DLE + LE 2M PHY it can reach 1–1.4 Mbps. Do not use it to transfer files — BLE's strength is a sensor cadence of "a few times a second, a few tens of bytes each time".

## 3. Typical applications

| Application | Mechanisms used | Chapter in this subtree |
|---|---|---|
| Sensors (temperature/humidity, heart-rate strap) | Advertising + GATT standard services (HTS/HRS) | [03](03-广播与连接.md), [04](04-ATT与GATT.md) |
| Beacons (iBeacon/Eddystone) | Non-connectable advertising + vendor-specific AD | [03](03-广播与连接.md) |
| Wearables (bands, watches) | Connection + bonding + many standard services | [05](05-GAP与连接管理.md), [06](06-SMP安全与配对.md) |
| Keyboards, mice, and other HID | HOGP (HID over GATT) | [07](07-HOGP-HIDoverGATT.md) |
| Audio (TWS earbuds, hearing aids) | LE Audio: ISO channels, CIS/BIG, Auracast | [08](08-经典蓝牙与BLE对比.md) |
| Asset tracking / finding (AirTag class) | Advertising + direction finding (5.1) / ranging (6.0) | — (see the Core Spec) |
| Electronic shelf labels (ESL) | 5.4 PAwR bidirectional advertising | — (see the Core Spec) |

## 4. Coexistence with classic Bluetooth

- **Dual-mode chips**: Bluetooth chips in phones and laptops are almost all BR/EDR + LE dual stacks (dual-mode controller + dual-stack Host). Single-mode (LE only) chips are used in low-cost scenarios such as sensors and tags.
- **AFH (Adaptive Frequency Hopping)**: when the two radios share the 2.4 GHz ISM band, AFH removes Wi-Fi-interfered channels from the hop sequence. A dual-mode chip also does coexistence arbitration inside (time-slice coordination of BT/Wi-Fi transmit and receive).
- BLE's 40 channels and classic Bluetooth's 79 channels are interleaved in frequency. See [02 Link layer and physical layer](02-链路层与物理层.md).
- The full comparison is in [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md).

## 5. Chips and product forms

| Form | Composition | Typical products |
|---|---|---|
| Single-mode SoC | BLE controller + host stack on one chip, running its own firmware | Sensors, bands, BLE keyboards (nRF52/ESP32 class) |
| Dual-mode combo module | BT/Wi-Fi coexistence chip + dual stack | Phones, laptops, TVs |
| USB dongle (two chips) | PC host stack ← HCI over USB → BLE controller | USB Bluetooth adapter, development/debug dongle |
| Dual-chip embedded | MCU application core + a separate BLE controller chip (UART HCI) | Bluetooth devices that need a large application compute budget |

## 6. Core Spec volume structure and a learning map

The Core Specification (currently 5.4/6.0) is organized by volume. Chapters in this subtree map to volumes as follows:

| Specification location | Contents | Chapter in this subtree |
|---|---|---|
| Vol 6, Part A/B | PHY and link layer | [02](02-链路层与物理层.md), [03](03-广播与连接.md) |
| Vol 3, Part C | GAP (Generic Access) | [05](05-GAP与连接管理.md) |
| Vol 3, Part F | ATT | [04](04-ATT与GATT.md) |
| Vol 3, Part G | GATT | [04](04-ATT与GATT.md) |
| Vol 3, Part H | SMP (Security Manager) | [06](06-SMP安全与配对.md) |
| Vol 4, Part B/C/D/E | HCI logical / UART / USB / SDIO / vHCI transports | [01](01-蓝牙体系架构与HCI.md) |
| HOGP 1.1 (a separate Profile specification, adopted 2025-08-05; 1.0 is 2011-12-27) | HID over GATT; 1.1 adds optional HID ISO (HID reports over an LE isochronous channel) | [07](07-HOGP-HIDoverGATT.md) |

High-frequency names: **GAP** is "discovery and connection", **ATT** is "read and write the attribute table", **GATT** is "which services sit on the table", **SMP** is "pairing and encryption", **HCI** is "host ↔ controller". Memorize those five and half of a BLE document is readable.

## 7. Key numbers (memorize these and BLE is no longer foreign)

| Number | Meaning |
|---|---|
| 40 = 3 + 37 | Total 2.4 GHz channels = advertising + data channels |
| 2402 / 2426 / 2480 MHz | The three advertising channels (channel numbers 37/38/39) |
| 0x8E89BED6 | Fixed Access Address of an advertising packet |
| 7.5 ms–4 s | Connection interval range |
| 20 ms–10.24 s | Advertising interval range (0.625 ms steps) |
| 23 / 517 | ATT MTU default / upper limit |
| 31 + 31 / 255 | Legacy advertising data + scan response / extended-advertising single-packet payload limit |
| 5–16 | Connection hop increment |
| 150 µs | Inter-frame spacing from advertising to SCAN_REQ/CONNECT_IND (T_IFS) |
| 15 min (typical) | RPA address rotation period |

## 8. Market and ecosystem (one sentence)

BLE is one of the highest-volume wireless protocols. Tens of billions of chips ship per year. Almost every smartphone, PC, and tablet supports it natively, and the host stacks (BlueZ, Zephyr, WinRT, CoreBluetooth) are all built in.

## 9. Navigation for this subtree

| File | Contents |
|---|---|
| [00 BLE overview](00-BLE概述.md) | This page |
| [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md) | Controller/Host, HCI packets and commands, L2CAP |
| [02 Link layer and physical layer](02-链路层与物理层.md) | Channels, PHY, packet structure, hopping, LLCP, encryption |
| [03 Advertising and connections](03-广播与连接.md) | PDU types, AD structure, iBeacon, connection setup |
| [04 ATT and GATT](04-ATT与GATT.md) | Attribute table, PDUs, service/characteristic discovery |
| [05 GAP and connection management](05-GAP与连接管理.md) | Roles, addresses, bonding, parameter management |
| [06 SMP security and pairing](06-SMP安全与配对.md) | Pairing methods, ECDH, key distribution, attack surface |
| [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) | Isomorphism of BLE keyboards/mice and USB-HID |
| [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md) | BR/EDR comparison, LE Audio, selection |
| [09 LE Audio and LC3](09-LEAudio与LC3.md) | LE Audio, LC3, and broadcast audio |
| [10 Mesh networking overview](10-Mesh网络概述.md) | Managed flooding, relay, and the intersection with GATT |
| [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md) | Classic HID / HFP / AVRCP / A2DP |
| [12 LLCP control procedures](12-LLCP控制过程全表.md) | LL Control PDU opcodes |
| [13 Direction finding and channel sounding](13-测向与信道探测.md) | AoA/AoD, Channel Sounding |
| [14 RF physical-layer parameters](14-RF物理层参数全表.md) | PHY rates, power, and sensitivity |
| [15 A2DP codecs and AVDTP parameters](15-A2DP编解码与AVDTP参数.md) | SBC/AAC information elements and AVDTP signal codes |
| [16 Standard UUID tables](16-标准UUID全表.md) | Declaration/service/characteristic/descriptor 16-bit UUIDs |

## Related nodes

- [../00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md)
- [../99 Wireless USB and MA-USB history](../99-WirelessUSB与MA-USB历史.md)
- [../../10 trunk — USB core / 01 Overview and version history](../../10-树干-USB核心/01-概述与版本演进.md) — the "trunk version" of how versions evolve
- [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)
