---
title: "ATT and GATT"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md
---
# ATT and GATT

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [04 ATT and GATT]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

The Attribute Protocol (ATT) defines how an "attribute table" is read and written; the Generic Attribute Profile (GATT) defines how services and characteristics are organized in that table. All BLE data traffic (including HOGP keyboard and mouse reports) is ultimately a read, a write, or a subscription on this table. It runs on L2CAP fixed channel 0x0004 (see [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md)).

## 1. The attribute quadruple

| Element | Size | Notes |
|---|---|---|
| Handle | 2 B (0x0001–0xFFFF) | Index in the table; unique inside the server, arranged in increasing order |
| Type | UUID, 16-bit or 128-bit | Attribute type; 16-bit UUIDs are assigned by the SIG, 128-bit UUIDs are vendor-defined |
| Value | ≤ MTU-1 | Arbitrary bytes |
| Permissions | — | Access permissions: readable / writable / readable after encryption / readable after authentication, and so on (metadata of this table; they do not occupy air bytes) |

**ATT MTU**: default **23 bytes** (1 opcode byte + 22 payload bytes); increased by Exchange MTU, LE upper limit **517**; link-layer DLE (payload 27→251 B) is the prerequisite for a large MTU to run efficiently (see [02 Link layer and physical layer](02-链路层与物理层.md)).

## 2. PDU model

| Method type | Response | Example |
|---|---|---|
| Request | A Response is required | Read Request |
| Command | **No response of any kind** (fire-and-forget) | Write Command (writing a value such as lighting) |
| Notification | No confirmation required | Battery report (send and forget) |
| Indication | The peer's Confirmation is required | Service Changed (reliable delivery) |
| Confirmation | — | The receipt for an Indication (opcode 0x1E) |

### 2.1 Core opcode table (the values must be exact)

| Opcode | PDU | Direction | Notes |
|---|---|---|---|
| 0x01 | Error Response | S→C | Carries "request opcode + handle in error + error code" |
| 0x02 / 0x03 | Exchange MTU Req / Rsp | C↔S | Parameters: server/client RX MTU (2 B) |
> 🔍 Adversarial spot-check (evolve #30): the method-name sequence (Exchange MTU/Execute Write/Find By Type/Handle Value NTF-CFM…) matches the text extracted from Core 6.0 Vol 3 Part F.

| 0x04 / 0x05 | Find Information Req / Rsp | C↔S | Enumerate Handle→UUID pairs (discover descriptors) |
| 0x06 / 0x07 | Find By Type Value Req / Rsp | C↔S | Find a handle range by type + value (find a service declaration) |
| 0x08 / 0x09 | Read By Type Req / Rsp | C↔S | Read by type (the workhorse of characteristic discovery) |
| 0x0A / 0x0B | Read Req / Rsp | C↔S | Read ≤MTU-1 bytes |
| 0x0C / 0x0D | Read Blob Req / Rsp | C↔S | Read a long value at an offset |
| 0x0E / 0x0F | Read Multiple Req / Rsp | C↔S | Read in a batch |
| 0x10 / 0x11 | Read By Group Type Req / Rsp | C↔S | **Discover services** (return start and end handles by group) |
| 0x12 / 0x13 | Write Req / Rsp | C↔S | Write with a response |
| 0x14 | Signed Write Command | C→S | No response + signature (CSRK) |
| 0x16 / 0x17 | Prepare Write Req / Rsp | C↔S | First step of a long write (queue) |
| 0x18 / 0x19 | Execute Write Req / Rsp | C↔S | Second step of a long write (commit/cancel) |
| 0x1B | Handle Value Notification | S→C | Notification with no response |
| 0x1D / 0x1E | Handle Value Indication / Confirmation | S↔C | Notification that requires confirmation |
| 0x52 | Write Command | C→S | **Write with no response** (commonly used for HID output reports) |

(EATT in 5.2 allows several concurrent ATT transactions on dynamic L2CAP channels. New PDUs such as the multi-variable reads at opcode 0xBF–0x… are not expanded here; see Core Spec Vol 3 Part F.)

### 2.2 Common Error Response codes

| Code | Name | Scenario |
|---|---|---|
| 0x01 | Invalid Handle | The handle does not exist |
| 0x02 | Read Not Permitted | The attribute forbids reads |
| 0x03 | Write Not Permitted | The attribute forbids writes |
| 0x05 | Insufficient Authentication | Pairing/authentication is required first (the most common security roadblock) |
| 0x06 | Request Not Supported | The server does not support that request |
| 0x08 | Insufficient Authorization | Authorization is insufficient |
| 0x0A | Attribute Not Found | The discovery procedure has reached the end |
| 0x0F | Insufficient Encryption | An encrypted link is required |

## 3. GATT hierarchy

```mermaid
flowchart TB
    PR["Profile specification document"] --> S1["Primary Service declaration 0x2800"]
    S1 --> S2["Service: e.g. Battery 0x180F"]
    S2 --> CH["Characteristic declaration 0x2803"]
    CH --> CV["Characteristic Value"]
    CH --> D1["Descriptor: CCCD 0x2902 ..."]
    S1 -.-> INC["Include declaration 0x2802<br/>references a Secondary Service"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class PR,S1,S2,CH,CV,D1,INC state
```

| Element | Declaration UUID | Contents |
|---|---|---|
| Primary Service | 0x2800 | Value = service UUID (e.g. 0x180F) |
| Secondary Service | 0x2801 | Can only be referenced by Include; not discovered on its own |
| Include | 0x2802 | References another service's handle range |
| Characteristic | 0x2803 | Value = Properties(1 B) + Value Handle(2 B) + characteristic UUID |

### 3.1 Characteristic property bits (Properties, 1 byte)

| bit | Property | Meaning |
|---|---|---|
| 0x01 | Broadcast | May be carried in advertising |
| 0x02 | Read | Readable |
| 0x04 | Write Without Response | Writable with no response |
| 0x08 | Write | Writable with a response |
| 0x10 | Notify | Notifiable (with a CCCD) |
| 0x20 | Indicate | Indicatable (with a CCCD) |
| 0x40 | Authenticated Signed Writes | Supports signed writes |
| 0x80 | Extended Properties | The extended bits live in the 0x2900 descriptor |

### 3.2 CCCD: why a subscription is "per connection"

CCCD (Client Characteristic Configuration Descriptor, UUID **0x2902**): a 2-byte bitmap. The bits that matter:

| bit | Meaning |
|---|---|
| 0 | Enable Notification (write 0x0001) |
| 1 | Enable Indication (write 0x0002) |

**The key design**: the server keeps a separate CCCD value **for each connection** (it is not one shared value stored in the attribute table). So phone A can subscribe to battery while phone B does not, and they do not affect each other — which also explains why the client must write the CCCD again after reconnecting (after a bond, the server remembers that client's CCCD and restores it on reconnect).

## 4. Common standard service/characteristic UUIDs

| UUID | Name | Key characteristics |
|---|---|---|
| 0x1800 | GAP service | Device Name 0x2A00, Appearance 0x2A01, PPCP 0x2A04 |
| 0x1801 | GATT service | **Service Changed 0x2A05**, Database Hash 0x2B2A (5.1) |
| 0x180A | Device Information | Manufacturer 0x2A29, Model 0x2A24, Firmware Rev 0x2A26, **PnP ID 0x2A50** |
| 0x180F | Battery Service | Battery Level 0x2A19 (0–100%, Notify) |
| 0x1812 | HID service | Core of HOGP; see [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) |
| 0x1813 | Scan Parameters | Scan Interval Window 0x2A10 (the client suggests a scan cadence) |

> **The full numbering**: this section is a short list (6 high-frequency services). The complete standard UUID tables (declarations 0x28xx / services 0x18xx / characteristics 0x2Axx–0x2Bxx / descriptors 0x29xx, 615 entries machine-generated from the SIG's official Assigned Numbers) are in [16 Standard UUID tables](16-标准UUID全表.md). Field structure and semantics follow the cached specification GATT_Specification_Supplement.pdf (2026-02-05 edition) — note that the current GSS body no longer contains UUID numbers; Assigned Numbers is the single source of truth for the numbers.

## 5. A complete service-discovery flow (packet-capture level)

Example: "discover services → discover characteristics → subscribe to battery" (C = client, S = server):

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant S as Server
    C->>S: 0x02 Exchange MTU Req (MTU=247)
    S->>C: 0x03 Exchange MTU Rsp (MTU=247)
    C->>S: 0x10 Read By Group Type Req (type=0x2800)
    S->>C: 0x11 Rsp: [0x0001–0x0005]=0x1800,<br/>[0x0006–0x0009]=0x180F
    C->>S: 0x08 Read By Type Req (type=0x2803) @0x0006..
    S->>C: 0x09 Rsp: declaration (Properties=0x12,<br/>ValueH=0x0008, UUID=0x2A19)
    C->>S: 0x04 Find Information Req (0x0008–0x0009)
    S->>C: 0x05 Rsp: 0x0009 → 0x2902 (CCCD)
    C->>S: 0x12 Write Req (handle=0x0009,<br/>value=0x0001) subscribe to Notify
    S->>C: 0x13 Write Rsp
    loop When the battery level changes
        S->>C: 0x1B Notification<br/>(handle=0x0008, value=0x5A=90%)
    end
```

Byte example — `Read By Group Type Request`:

```
04 00            ; L2CAP: length 4
04 00            ; L2CAP: CID 0x0004 (ATT)
10 01 00 FF FF 00 28   ; ATT: opcode 0x10, start 0x0001, end 0xFFFF, type 0x2800
```

## 6. GATT caching and Service Changed

- A client may **cache** the server's attribute-table structure (discover once, use it directly on reconnect) — GAP trust and the bond (see [05 GAP and connection management](05-GAP与连接管理.md)) are the prerequisite for caching.
- If the server's table structure changes (an OTA added a service) the client must be told: **Service Changed (0x2A05, Indicate)** in the GATT service (0x1801) carries the affected handle range, and the client rediscovers after receiving it.
- 5.1 adds Database Hash (0x2B2A): one read yields a hash of the table structure, and the client can tell whether the table changed by comparing it, which reduces dependence on Indicate.

## Related nodes

- [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md) — how an ATT PDU is packed into ACL
- [05 GAP and connection management](05-GAP与连接管理.md) — connection and bonding are the prerequisite for discovery
- [06 SMP security and pairing](06-SMP安全与配对.md) — the remedy for 0x05 Insufficient Authentication
- [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) — the largest application of the GATT data model
- [../../20 device-class protocols / HID / 02 Report descriptors and Item encoding](../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md) — the HID data model compared with GATT
- [../../10 trunk — USB core / 08 Enumeration and standard requests](../../10-树干-USB核心/08-枚举流程与标准请求.md) — the USB counterpart of "descriptor discovery"
