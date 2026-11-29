---
title: "GAP and Connection Management"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/05-GAP与连接管理.md
---
# GAP and Connection Management

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [05 GAP and connection management]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

The Generic Access Profile (GAP) answers three questions: **who I am (address), what role I am, and how others find me and connect**. It organizes advertising ([03](03-广播与连接.md)) and security ([06](06-SMP安全与配对.md)).

## 1. The four GAP roles

| Role | Behavior | How active the radio is |
|---|---|---|
| Broadcaster | Only sends advertising; does not receive | Periodic transmission |
| Observer | Only listens to advertising | Periodic listening |
| Central | Initiates connections (the old name is Master) | Scanning + connecting + scheduling many peripherals |
| Peripheral | Advertises and waits to be connected (the old name is Slave) | Advertising → connected state |

- Only **Central/Peripheral** involve a connection; Broadcaster/Observer are roles in a pure advertising world (beacons).
- Terminology change: from 5.3 the specification officially replaces Master/Slave with Central/Peripheral. When reading old documents or old code (`sd_ble_gap_...`, sniffer captures), treat them as synonyms.
- Role asymmetry in the connected state is a hard constraint: **only the Central can set the initial connection parameters inside CONNECT_IND**; the peripheral can only negotiate afterwards — the same power structure as a USB host polling a device (compare [../../10 trunk — USB core / 02 Architecture and layered model](../../10-树干-USB核心/02-体系架构与分层模型.md)).
- One device may hold several roles at once (a band that is a Peripheral to a phone and a Central to another device's peripheral). Topology Enhancement in 5.2 further relaxes concurrent multi-role constraints; details are in the Core Spec.

```mermaid
flowchart LR
    A["Broadcaster"] -->|"advertising"| B["Observer"]
    P["Peripheral<br/>advertising"] -->|"discovered"| C["Central<br/>scan/initiate"]
    C -->|"CONNECT_IND"| P
    C --- P
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,P,C state
```

## 2. The device-address system (48 bits; it looks like a MAC and means something else)

| Type | Top 2 bits | Resolvable | Traits |
|---|---|---|---|
| Public Address | — (IEEE-assigned) | — | A static vendor OUI address; the identity is in the open |
| Random Static | 11 | No | May change at boot, but usually stays the same for one power cycle; the common default |
| Random Private **Resolvable** (RPA) | 01 | Yes (holders of the IRK) | **Rotates periodically** (typically 15 minutes); the first choice against tracking |
| Random Private Non-resolvable | 00 | No | Purely random rotation; a white list cannot recognize you; rarely used |

### 2.1 Generating and resolving an RPA

An RPA is `prand(3 B) + hash(3 B)`, where the top 2 bits of prand are `01` and hash = ah(IRK, prand) (ah is a 24-bit check function built from AES-128, defined in Core Spec Vol 3 Part H).

```mermaid
flowchart TB
    A["Exchange IRK at pairing<br/>(Identity Resolving Key, 128 bits)"] --> B["The device generates a new RPA:<br/>random prand + hash=ah(IRK, prand)"]
    B --> C["Only the RPA is visible on the air<br/>a third party cannot relate two RPAs"]
    C --> D["A paired host receives advertising:<br/>try ah(my IRK, prand) == hash for each"]
    D -->|"match"| E["Recognize an old friend; allow / connect directly"]
    D -->|"no match"| F["A stranger; take the normal discovery path"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D,E,F state
```

This is the same mechanism behind "the phone reconnects to the band, an AirTag resists tracking, and a stranger cannot locate the band": **the identity is in the IRK, not in the address**. The IRK is distributed in phase 3 of pairing (see [06 SMP security and pairing](06-SMP安全与配对.md)).

### 2.2 Byte-level address examples

```
C0 56 34 12 9F D2   → most-significant byte 0xC0 = 11xxxxxx → Random Static (0xC0/0xF0/0xFC...)
F1 8A 3B 22 44 02   → most-significant byte 0xF1 = 11...   → Random Static
42 11 22 33 44 55   → most-significant byte 0x42 = 01...   → RPA (Resolvable Private)
08 77 66 55 44 33   → most-significant byte 0x08 = 00...   → Non-resolvable Private
AC:BC:32:80:00:01   → starts with 0xAC (OUI)               → Public (IEEE-assigned)
```

(Addresses are little-endian on the air and in HCI, lowest byte first; the test looks only at the **top 2 bits of the highest byte**.)

### 2.3 White list and advertising filters

GAP uses a **Filter Accept List (the old name is White List)** to control "whom to pay attention to": the HCI layer keeps a set of (address type + address) entries, and the controller filters them in the radio, which saves host wake-ups. The advertiser can be configured with four filter policies (the FilterPolicy field of `LE Set Advertising Parameters`):

| Value | Scanning filter | Connection filter |
|---|---|---|
| 0x00 | Accept every scan request | Accept every connection request |
| 0x01 | White list only | Accept all |
| 0x02 | Accept all | White list only |
| 0x03 | White list only | White list only |

Directed reconnection (ADV_DIRECT_IND) + white list + RPA resolution together implement "only my owner can connect to me".

### 2.4 Cannot connect? A checklist

| Symptom | Common root cause |
|---|---|
| The device is not seen | Advertising type is non-connectable (ADV_NONCONN_IND) / advertising stopped after a connection / scan-window duty cycle is too low |
| Seen, but will not connect | Advertiser filter policy 0x02/0x03 (white list only) / illegal connection parameters (Timeout ≤ 2×(1+Latency)×Interval) |
| Directed advertising gets no response | TargetA of ADV_DIRECT_IND does not match the host's current RPA (the address has rotated, or resolution failed) |
| Connects and immediately drops | The keys are invalid (one side deleted the bond) but the other side still insists on encryption |
| Connects, but reports cannot be read | Pairing/encryption is not finished; ATT returns Insufficient Authentication |

## 3. Connection-parameter management (who decides)

| Matter | Rule |
|---|---|
| Initial parameters | The Central decides them unilaterally in CONNECT_IND (see section 6.1 of [03 Advertising and connections](03-广播与连接.md)) |
| The peripheral states a preference | GATT **PPCP (0x2A04)**: Min/Max Interval, Slave Latency, Timeout Multiplier (6 B) |
| The peripheral updates actively | L2CAP signaling `CONNECTION_PARAM_UPDATE` (Peripheral→Central only) or link-layer LLCP `LL_CONNECTION_PARAM_REQ/RSP` (both sides negotiate) |
| Legality constraint | `SupervisionTimeout > 2 × (1 + Latency) × Interval`, and Interval ∈ [7.5 ms, 4 s], Timeout ∈ [100 ms, 32 s] |

A phone (Central) often uses aggressive parameters (7.5–30 ms) early in the connection to exchange data quickly, then relaxes them for power — host policies differ, and the same peripheral's battery life can differ by several times.

## 4. Device name and appearance

| Characteristic | UUID | Notes |
|---|---|---|
| Device Name | 0x2A00 | UTF-8 string; a shortened form may also be carried in advertising AD 0x08/0x09 |
| Appearance | 0x2A01 | 16-bit category code (such as "mouse" or "heart-rate strap"); advertising AD 0x19 carries the same value |
| Central Address Resolution | 0x2AA6 | 4.2+: tells the peripheral "whether the host can resolve an RPA" |

## 5. Lifecycle sequence

```mermaid
sequenceDiagram
    autonumber
    participant P as Peripheral
    participant C as Phone (Central)
    Note over P: Advertising: Flags+UUID+name (RPA#1)
    P->>C: ADV_IND (ch37/38/39 in rotation)
    C->>P: Scan (PASSIVE/ACTIVE)
    C->>P: CONNECT_IND (initial parameters)
    Note over P,C: Connected
    C->>P: Service discovery (GATT, see 04)
    C->>P: SMP pairing/bonding: exchange LTK+IRK, record the white list
    Note over P,C: Enter power-saving parameters: Interval=1s, Latency=4
    P->>C: LL_CONNECTION_PARAM_REQ negotiates power-saving parameters
    Note over P,C: Reconnect (a bond already exists)
    P-->>C: Advertising (new RPA#35;2, or directed ADV_DIRECT_IND)
    C->>P: Resolve RPA#35;2 with the IRK → recognize → restore encryption (with the LTK)
    P->>C: Restore CCCD subscriptions and continue the application
```

**Bonding = pairing + persisting the keys.** Pairing is only "exchange keys for this session". Bonding writes LTK/IRK into non-volatile storage on both sides, so the next reconnect encrypts directly and recognizes the peer directly, with nothing for the user to do. Details are in [06 SMP security and pairing](06-SMP安全与配对.md).

## 6. Practice: everything you see in nRF Connect

When a phone app (such as nRF Connect) scans for BLE devices, each UI element maps onto a concept in this page:

| What the app shows | Concept | Section of this page |
|---|---|---|
| Device name "Sensor" | AD 0x09 / GATT 0x2A00 | 4 |
| Address `F2:8A:xx...` + type "Random" | RPA (top bits 01) or Static (11) | 2 |
| RSSI -67 dBm | Measured field strength of the advertising packet (last byte of the HCI Advertising Report) | — |
| "Connectable" flag | ADV_IND vs ADV_NONCONN_IND | — ([03](03-广播与连接.md)) |
| Service list 0x180F/0x180A | Primary Service declarations | — ([04](04-ATT与GATT.md)) |
| Subscribe arrows "↓↑" next to a characteristic | A write to CCCD 0x2902 | — ([04](04-ATT与GATT.md)) |
| Pairing dialog (numeric comparison / enter PIN) | SMP pairing method | — ([06](06-SMP安全与配对.md)) |
| "Forget/Bond" menu | Delete the persisted LTK/IRK/CSRK | 3/5 |

## Related nodes

- [03 Advertising and connections](03-广播与连接.md) — air-interface detail of advertising and connection setup
- [04 ATT and GATT](04-ATT与GATT.md) — the GAP service is itself a GATT table
- [06 SMP security and pairing](06-SMP安全与配对.md) — IRK/LTK come from pairing
- [../../10 trunk — USB core / 08 Enumeration and standard requests](../../10-树干-USB核心/08-枚举流程与标准请求.md) — role correspondence of USB enumeration vs BLE discovery
- [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md) — the HCI-command interface for the white list and addresses
