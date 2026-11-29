---
title: "Classic Bluetooth and BLE Compared"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/08-经典蓝牙与BLE对比.md
---
# Classic Bluetooth and BLE Compared

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [08 classic Bluetooth comparison]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

One name, "Bluetooth", holds two protocol stacks that are almost unrelated: BR/EDR (classic Bluetooth, Basic Rate / Enhanced Data Rate) and LE (Low Energy). What they share is the 2.4 GHz band, the brand, and (optionally) a dual-mode RF front end. This chapter is the full comparison, and it answers the selection question.

## 1. The full comparison

| Dimension | Classic Bluetooth BR/EDR | BLE |
|---|---|---|
| Channels | 79 × 1 MHz; AFH removes bad channels | 40 × 2 MHz (3 advertising + 37 data); the AFH idea is the same |
| Modulation | GFSK (1M) + π/4-DQPSK (2M EDR) + 8DPSK (3M EDR) | GFSK only (1M / 2M / Coded 500k / 125k) |
| Peak rate | 1 / 2 / 3 Mbps (EDR) | 1 / 2 Mbps; Coded 125k/500k; practical throughput is lower |
| Topology | Piconet: 1 master and 7 active slaves; a Scatternet can be formed | Star of many connections (one Central with several Peripherals); the count is set by the chip scheduler |
| Connection setup | inquiry scan (typically 10.24 s) + page, seconds to tens of seconds | Advertising + CONNECT_IND, milliseconds |
| Time model | Continuous slot polling | Connection events + deep sleep (Interval 7.5 ms–4 s + Latency) |
| Power | Continuous, mW class; not suitable for a coin cell | µA-class average; a coin cell for years |
| Pairing / security | PIN (legacy) → SSP (Secure Simple Pairing, ECDH P-256) | SMP: Legacy Pairing → LE Secure Connections (also ECDH P-256) |
| Data model | RFCOMM serial stream / L2CAP channels / SDP service discovery | ATT attribute table + GATT services/characteristics |
| Audio | SCO/eSCO voice + A2DP stream (continuous throughput) | LE Audio: ISO isochronous channels (5.2+) |
| Typical devices | Headphones, speakers, car head units, old keyboards and mice | Sensors, bands, tags, new keyboards and mice, asset tracking |
| Naming: the chip | Dual-mode = BR/EDR+LE | Single-mode (LE only) |

## 2. Stack comparison

```mermaid
flowchart TB
    subgraph 经典["BR/EDR classic Bluetooth"]
        AP1["Application"] --> P1["Profiles: A2DP/HFP/HID/SPP"]
        P1 --> R1["RFCOMM (serial-port emulation)"]
        P1 --> A1["AVDTP (audio stream)"]
        R1 --> L1["L2CAP"]
        A1 --> L1
        L1 --> HC1["Host Controller Interface"]
        HC1 --> LL1["Baseband + link manager LM"]
    end
    subgraph 低功耗["BLE"]
        AP2["Application"] --> G2["GATT / GAP"]
        G2 --> A2["ATT"]
        A2 --> L2["L2CAP fixed channels"]
        S2["SMP"] --> L2
        L2 --> HC2["HCI"]
        HC2 --> LL2["Link Layer"]
    end
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class AP1,P1,R1,A1,L1,HC1,LL1 host
    class AP2,G2,A2,L2,S2,HC2,LL2 state
```

Below L2CAP the two sides share no code path; even the meaning of "connection" differs (slot master/slave vs connection events). The only thing that truly "translates" between the two worlds is the host stack above HCI.

Link-setup timing, side by side: one complete classic Bluetooth connection = inquiry (a typical 10.24 s scan window) + page (sub-second) ≈ **several seconds to ten seconds**; BLE = see the advertising + return CONNECT_IND ≈ **tens of milliseconds to several seconds** (depending on the advertising interval). Earbuds that connect the moment the case opens, and a band that connects the moment the wrist is raised, are both dividends of the BLE advertising model.

## 3. The classic Profile world vs the BLE GATT world

| Classic profile | Use | BLE counterpart |
|---|---|---|
| SPP (serial port) | Virtual serial port (production tools, old instruments) | No standard equivalent (Nordic UART Service 0x6E400001-... is a de facto standard, not a SIG specification) |
| A2DP | High-quality stereo audio stream | LE Audio (LC3 + CIS, 5.2+) |
| HFP | Hands-free calls (bidirectional voice) | LE Audio call services (TMAP/ACS and others) |
| HID | Bluetooth keyboard and mouse (PSM 0x11/0x13) | **HOGP** (see [07](07-HOGP-HIDoverGATT.md)) |
| AVRCP | Media control (play/pause) | The Media Control service family (LE Audio) |
| OBEX/FTP/OPP | File transfer | No equivalent (replaced by Wi-Fi / system sharing) |

The service models of the two worlds are **incommensurable**: SDP service discovery vs GATT attribute discovery, an RFCOMM byte stream vs ATT attribute read/write. A "classic Bluetooth headset that supports BLE" is not a "simplified version"; it contains two stacks.

## 4. Dual-mode device strategy

The most common split in real products:

```mermaid
flowchart LR
    E["Dual-mode TWS earbuds"] -->|"A2DP+HFP classic Bluetooth"| P["Phone: music/calls"]
    E -->|"GATT: battery/configuration/LE Audio control"| P
    E -.->|"Auracast/LE Audio evolution"| F["Future: fully LE"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class E,P,F state
```

- Headphones: audio goes over classic A2DP/HFP (the most stable today), and the GATT side carries battery, wear detection, and settings; new flagships are starting to take LE Audio as the main path.
- Keyboards and mice: new designs are BLE (HOGP) without exception; older models that are wired plus classic Bluetooth still exist.
- Bands and watches: mostly pure BLE.

### 4.1 Pairing models compared (two generations, SSP/SMP from the same source)

| Association model | Classic Bluetooth SSP | BLE SMP |
|---|---|---|
| Numeric Comparison | Yes (both sides have a screen) | Yes (SC mode) |
| Just Works | Yes (no MITM) | Yes (no MITM) |
| Passkey Entry | Yes | Yes |
| OOB (NFC) | Yes | Yes |
| Underlying algorithm | ECDH P-256 | ECDH P-256 (SC mode) / custom c1/s1 (Legacy) |

BLE's security model was rewritten for low power after "copying the homework" of classic Bluetooth SSP, and the weakness is inherited (Just Works) — see [06 SMP security and pairing](06-SMP安全与配对.md).

## 5. LE Audio: the replacement trend

| Element | Notes |
|---|---|
| LC3 codec | At the same quality the bitrate is lower than SBC (the default codec of A2DP); low power, high efficiency |
| CIS/CIG | Connected Isochronous Stream/Group: isochronous connected streams, natively multi-stream (true-wireless left and right ears no longer rely on a proprietary relay) |
| BIS/BIG + **Auracast** | Broadcast audio: one transmitter broadcasts to an unlimited number of receivers (airports, gyms, classrooms) |
| Status today | Specifications landed from 2022; flagship phones and headphones added support through 2023–2025; A2DP is still the compatibility baseline, and the two coexist in the short term |

A quick look at audio codecs:

| Codec | Belongs to | Typical bitrate | Comment |
|---|---|---|---|
| SBC | Mandatory for A2DP | 328 kbps (high-quality tier) | King of compatibility; efficiency is ordinary |
| AAC/aptX/LDAC | Optional A2DP extensions | 256–990 kbps | Vendor licensing and the patent ecosystem |
| LC3 | Mandatory for LE Audio | From 160 kbps (48 kHz) | Same quality at lower power; the only standard for broadcast audio |

Why classic Bluetooth HID is gradually leaving for BLE HOGP, in short: connection setup is slow (seconds vs milliseconds), power is an order of magnitude higher, the full page/inquiry procedure is required, and the BR/EDR radio in a dual-mode chip is expensive — a new design such as a "coin-cell remote or portable keyboard" no longer has a reason to pick classic HID.

Selection hint: if the goal is "compatible with every phone today", still pick classic A2DP; for a new design aimed at newer models, a dual stack is possible (LE Audio first + A2DP fallback).

## 6. Selection table

| Need | Conclusion |
|---|---|
| Exchange small data with a phone/computer at low power; sensors; wearables | BLE |
| HID such as a keyboard or mouse, and it must connect to phones across platforms | BLE (HOGP) |
| HID such as a keyboard or mouse, PC only, and a 1k–8k Hz report rate | 2.4G proprietary dongle (see [../00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md)) |
| Stereo music and calls, maximum compatibility | Classic Bluetooth (A2DP+HFP), optionally plus an LE Audio dual stack |
| A virtual serial port to an old instrument or a production-test tool | Classic SPP (BLE has no standard equivalent) |
| One-to-many broadcast audio (public spaces) | LE Audio Auracast (classic Bluetooth has no such capability) |
| Very long range / through walls (hundreds of meters) | BLE Coded PHY, or switch to a Wi-Fi/LoRa family |
| Power = a coin cell that must last years | Only BLE is a candidate; the steady-state power of classic Bluetooth and proprietary 2.4G does not qualify |
| The device must connect both to a PC (plug in a dongle) and to a phone | Dual mode: BLE to the phone + a 2.4G proprietary protocol to the dongle (the "tri-mode" of recent gaming keyboards and mice is USB wired + BLE + proprietary 2.4G) |

## 7. Host stacks, and where they meet a USB dongle

| Host stack | Platform | Notes |
|---|---|---|
| BlueZ | Linux | The official stack; `btusb` driver + HCI over USB; provides the `btvirt` virtual controller |
| Zephyr | Embedded | Host and Controller from the same source, separable or combined (HCI UART for direct debug) |
| ESP-IDF NimBLE / Bluedroid | ESP32 family | NimBLE is lightweight (an Apache Mynewt port); Bluedroid is full-featured |
| Windows stack | Windows | Built into the system; loads dongle firmware through the Bluetooth radio interface |
| CoreBluetooth | macOS/iOS | The system stack, from a GATT-central point of view |

The meeting point is back on the trunk: **every host stack drives the dongle through the USB Wireless Controller class (0xE0) under HCI** — the full descriptors, endpoints, and firmware-load flow of that hop are in:

👉 [05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)

## Related nodes

- [00 BLE overview](00-BLE概述.md) — version history
- [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md) — the HCI concept the two stacks share
- [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) — an example of the two HID stacks coexisting
- [../99 Wireless USB and MA-USB history](../99-WirelessUSB与MA-USB历史.md) — the other road, taken by Wi-Fi Direct
- [../../10 trunk — USB core / 01 Overview and version history](../../10-树干-USB核心/01-概述与版本演进.md) — comparison of how versions evolve
- [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)
