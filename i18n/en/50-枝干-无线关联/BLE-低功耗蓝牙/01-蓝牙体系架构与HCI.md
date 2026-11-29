---
title: "Bluetooth Architecture and HCI"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md
---
# Bluetooth Architecture and HCI

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [01 architecture and HCI]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

Bluetooth uses the same **host/controller split** as USB: the radio and the latency-sensitive link layer are a controller (Controller), business logic is a host stack (Host), and HCI (Host Controller Interface) is the boundary. A USB Bluetooth dongle is, in essence, a Controller hung on the other end of the USB bus (see [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)).

## 1. Architecture overview

```mermaid
flowchart TB
    subgraph Host["Host (software stack)"]
        APP["Application/Profile"]
        GATT["GATT (attribute framework on ATT)"]
        ATT["ATT (Attribute Protocol)"]
        GAP["GAP (discovery/connection management)"]
        SMP["SMP (security manager)"]
        L2CAP["L2CAP (logical-link multiplexing)"]
    end
    subgraph HCI
        HCI_L["HCI driver + transport<br/>UART / USB / SDIO / vHCI"]
    end
    subgraph Controller["Controller (firmware/hardware)"]
        LL["Link Layer<br/>state machine/hopping/encryption/LLCP"]
        PHY["PHY<br/>GFSK, LE 1M/2M/Coded"]
    end
    APP --> GATT --> ATT
    APP --> GAP
    APP --> SMP
    GATT --> L2CAP
    SMP --> L2CAP
    L2CAP --> HCI_L --> LL --> PHY
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class APP,GATT,ATT,GAP,SMP,L2CAP os
    class LL,PHY hw
    class HCI_L state
```

| Block | Responsibility | Analogy in the USB tree |
|---|---|---|
| Controller = PHY + LL + HCI | Modulation, hopping, retransmission, encryption engine, connection scheduling | USB bus interface/PHY + SIE |
| L2CAP | Logical-channel multiplexing, MTU/segmentation, flow control | Endpoints + transfer types |
| ATT/GATT | Attribute database and read/write/subscribe | Device-class protocols (interface semantics of the HID class) |
| GAP | Discovery, connection, roles, advertising | Enumeration and device state |
| SMP | Pairing, keys, encryption | Analogous to "security descriptor + authentication" |

## 2. The three HCI packet types

An HCI link carries only three kinds of information (from 5.2 there is also an ISO data packet for LE Audio):

| Packet type | USB/H4 packet-type indicator | Direction | Use |
|---|---|---|---|
| HCI Command | 0x01 | Host → Controller | Control commands |
| HCI Event | 0x04 | Controller → Host | Command results / asynchronous notifications |
| ACL data | 0x02 | Both ways | L2CAP bearer (all BLE application data) |
| SCO/eSCO data | 0x03 | Both ways | Classic Bluetooth voice |
| ISO data | 0x05 | Both ways | LE Audio isochronous streams (5.2+) |

### 2.1 Command: Opcode = OGF<<10 | OCF

```
 16-bit Opcode = OGF(6 bits) << 10 | OCF(10 bits)
Then 1 byte of total parameter length + the parameters.
```

| OGF | Group | Example |
|---|---|---|
| 0x01 | Link Control | Disconnect (OCF 0x0006) |
| 0x03 | Host Controller | Reset (OCF 0x0003) |
| 0x04 | Informational | Read BD_ADDR (OCF 0x0009 → Opcode 0x1009) |
| 0x08 | LE (Low Energy) | All LE commands |

### 2.2 Common LE commands (with the event they return)

| Command | Opcode | Parameter notes | Completion indication |
|---|---|---|---|
| LE Set Advertising Parameters | 0x2006 | Min/max advertising interval, type, channel map | Command Complete (0x0E) |
| LE Set Advertising Data | 0x2008 | ≤31 bytes of AD data | Command Complete |
| LE Set Advertising Enable | 0x200A | 0/1 | Command Complete |
| LE Set Scan Parameters | 0x200B | Scan type / window / interval | Command Complete |
| LE Set Scan Enable | 0x200C | Enable scanning + whether to report duplicates | Command Complete |
| LE Create Connection | 0x200D | Peer address + connection parameters + window | LE Connection Complete |
| LE Read Buffer Size | 0x2002 | Query ACL packet size/count | Command Complete |
| LE Read White List Size | 0x000F OCF → 0x200F | White-list capacity | Command Complete |

### 2.3 Event: a byte-level LE Advertising Report

The advertising report is the main way the Host learns about BLE devices outside (HCI Event 0x3E, LE Meta subevent 0x02):

```
04                          ; HCI Event packet type
3E                          ; event code = LE Meta Event
14                          ; parameter length = 20 bytes (one device)
02                          ; Subevent = LE Advertising Report
01                          ; Num Reports = 1
00                          ; Event Type = ADV_IND (connectable)
01                          ; Addr Type = 0x01 Random
C1 02 34 56 78 AB           ; address AB:78:56:34:02:C1 (little-endian)
08 09 4E 52 46 35 32 38 33  ; AD data: len=8, type=0x09, "NRF5283"
C8                          ; RSSI = -56 dBm (signed, the last byte)
```

## 3. HCI transports

| Transport | Description | Notes |
|---|---|---|
| UART H4 | 1 type-indicator byte in front of each packet; no flow control | The simplest; common on a UART between SoCs |
| H5 / H4DS | Three-wire UART, with sliding-window retransmission and power saving | ETSI TS 101 ... (adopted by the SIG) |
| **USB** | Control endpoint = Command, interrupt IN = Event, bulk = ACL, ISO = audio | The PC-dongle standard; see the linked page |
| SDIO | Embedded (less common) | See Core Spec Vol 4 |
| vHCI | Virtual HCI (emulated controller / direct kernel debug) | BlueZ `btvirt`, Zephyr native HCI UART |

## 4. How Controller and Host are combined

```mermaid
flowchart LR
    subgraph A["Form 1: single-chip SoC (sensor/keyboard firmware)"]
        H1["Host stack"] --> C1["Controller<br/>same chip"]
    end
    subgraph B["Form 2: two-chip dongle<br/>(USB Bluetooth adapter)"]
        H2["PC host stack<br/>BlueZ/Windows"] -->|"HCI over USB"| C2["Controller firmware<br/>dongle"]
    end
    subgraph C["Form 3: onboard combo chip"]
        H3["OS host stack"] -->|"PCIe/USB"| C3["WiFi+BT combo module"]
    end
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class H1,C1 hw
    class H2,C2 state
    class H3,C3 note
```

- Single chip: Host and Controller are the same firmware; HCI can be compiled down to an internal call (common in Zephyr/ESP-IDF).
- Two chips: HCI must use a real transport (UART/USB), and the protocol boundary must be followed strictly — that is why the HCI specification exists.

## 5. L2CAP (Logical Link Control and Adaptation Protocol)

On top of ACL data, L2CAP multiplexes **channels**. Each channel is identified by a CID (Channel Identifier, 16 bits).

### 5.1 LE fixed channels

| CID | Use | Upper layer |
|---|---|---|
| 0x0004 | Attribute Protocol | ATT |
| 0x0005 | LE L2CAP Signaling | Connection-parameter update, CoC setup |
| 0x0006 | Security Manager Protocol | SMP pairing/encryption |

Fixed channels have no connection-setup cost. ATT/SMP PDUs are wrapped directly in an L2CAP header (4 bytes: Length+CID) and placed in ACL.

### 5.2 PDU encapsulation example (ATT Read Request over ACL)

```
02                     ; HCI ACL packet type
40 00                  ; connection handle + PB/BC flags (little-endian)
07 00                  ; ACL data total length = 7
04 00                  ; L2CAP length = 4
04 00                  ; CID = 0x0004 (ATT)
0A                     ; ATT Read Request
15 00                  ; Handle = 0x0015
```

### 5.3 Key mechanisms

- **MTU**: negotiated per channel; the ATT default is 23 bytes (see [04 ATT and GATT](04-ATT与GATT.md)).
- **LE Credit-based Flow Control** (CoC, connection-oriented channels): credit flow control, used for large data (such as a proprietary OTA-update protocol); EATT in 5.2 is also based on dynamic CoC channels.
- **Retransmission / flow control**: BLE reliability is provided mainly by link-layer ARQ (SN/NESN). L2CAP does not do the RTX retransmission of classic Bluetooth; error handling is left to the upper layer.
- Signaling channel 0x0005 carries `CONNECTION_PARAM_UPDATE`, `DATA_LENGTH_UPDATE`, and similar requests — corresponding to the same-named link-layer LLCP procedures (which side initiates depends on the role; see [02 Link layer and physical layer](02-链路层与物理层.md)).

## Related nodes

- [02 Link layer and physical layer](02-链路层与物理层.md) — the real air interface under HCI
- [04 ATT and GATT](04-ATT与GATT.md) — what runs on CID 0x0004
- [06 SMP security and pairing](06-SMP安全与配对.md) — CID 0x0006
- [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)
- [../../10 trunk — USB core / 02 Architecture and layered model](../../10-树干-USB核心/02-体系架构与分层模型.md) — where the host/controller split comes from
- [../../10 trunk — USB core / 06 The four transfer types](../../10-树干-USB核心/06-四种传输类型.md) — HCI endpoints and USB transfer types
