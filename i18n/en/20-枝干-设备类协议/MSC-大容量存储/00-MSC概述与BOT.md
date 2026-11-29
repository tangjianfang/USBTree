---
title: "MSC Overview and BOT Transport"
layer: 枝干/设备类协议
section: MSC-大容量存储
doc-path: 20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md
---
# MSC Overview and BOT Transport

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [MSC] → leaf
> ⬆️ Parent: [00-Device Class Index](../00-设备类索引.md) · Trunk foundation: [The four transfer types](../../10-树干-USB核心/06-四种传输类型.md)

## 1. Where MSC sits on the tree

The Mass Storage Class = two layers bolted together: **the USB transport layer + a block-device command set**:

```
Application (file system) → driver → SCSI/SBC command (CDB)   ← command layer: borrowed from SCSI
                                                ↓ encapsulate
                                 BOT or UAS transport protocol   ← transport layer: the subject of this page
                                                ↓
                                 USB bulk endpoints (FS 64B / HS 512B)
```

Interface signature (the standard shape of a flash drive): `bInterfaceClass=0x08, bInterfaceSubClass=0x06 (SCSI transparent command set), bInterfaceProtocol=0x50 (BOT)`, one interface + two endpoints, bulk IN/OUT.

| Subclass | Command set | Description |
|---|---|---|
| 0x01 | RBC reduced block commands | Uncommon |
| 0x02 | ATAPI/MMC-2 (CBI) | Old optical drives |
| 0x04 | UFI | Floppy family, common on old card readers |
| 0x05 | SFF-8070i | Old card readers |
| **0x06** | **SCSI transparent (SBC)** | **The de facto standard** |

## 2. BOT: a three-stage transaction

Bulk-Only Transport (BOT) turns "one command" into three stages on the bulk endpoints:

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Flash drive
    H->>D: ① CBW (Command Block Wrapper, 31B, bulk OUT)
    Note over D: Parse the command, prepare the data
    alt There is a data stage
        H->>D: or D-->>H: ② data (IN or OUT, length = declared by the CBW)
    end
    D-->>H: ③ CSW (Command Status Wrapper, 13B, bulk IN)
    Note over H: Check that dCSWTag pairs with the CBW
```

### CBW, 31 bytes, field by field

| Offset | Field | Description |
|---|---|---|
| 0 | dCBWSignature | 0x43425355 (little-endian, reads as "USBC") |
| 4 | dCBWTag | Command sequence number, returned unchanged in the CSW — the pairing credential |
| 8 | dCBWDataTransferLength | Expected length of the data stage (0 = no data stage) |
| 12 | bmCBWFlags | bit7 = direction (1 = data IN, that is device → host); bit6–0 reserved = 0 |
| 13 | bCBWLUN | bit3–0: target logical unit number (>0 for a multi-slot card reader) |
| 14 | bCBWCBLength | bit4–0: valid length of the command block (1–16) |
| 15 | CBWCB[16] | The command block itself (SCSI CDB, big-endian fields) |

### CSW, 13 bytes, field by field

| Offset | Field | Description |
|---|---|---|
| 0 | dCSWSignature | 0x53425355 ("USBS") |
| 4 | dCSWTag | Must equal the Tag of the matching CBW |
| 8 | dCSWDataResidue | Number of bytes the data stage did not actually finish |
| 12 | bCSWStatus | 0x00 = command succeeded; 0x01 = command failed (check REQUEST SENSE); 0x02 = phase error (severe; recovery needs a reset) |

## 3. Flow control and STALL

- **The device buffer is short** → the endpoint NAKs (the natural backpressure of [bulk transfer](../../10-树干-USB核心/06-四种传输类型.md)), and the host keeps polling — an important parameter of BOT throughput is "deep buffering + prefetch ahead" on the device;
- **The command fails** → the device STALLs in the data / status stage → the host then sends REQUEST SENSE to fetch the error detail → clear halt → continue;
- **Phase error (0x02)**: the data direction / length the host declared does not match the command semantics (a driver bug, or bit damage on the cable) → **reset recovery** is required.

### Reset recovery (learn it)

```mermaid
flowchart TB
    ERR["Phase error or BOT out of step<br/>bCSWStatus = 0x02"]
    RST["Bulk-Only Reset<br/>bRequest = 0xFF"]
    HALT["Clear HALT separately<br/>bulk IN, then bulk OUT"]
    AGAIN["Resend the CBW from the start"]
    ERR --> RST --> HALT --> AGAIN
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
    class RST,HALT,AGAIN state
    class ERR error
```

A command failure (bCSWStatus = 0x01) does not follow this diagram: REQUEST SENSE first, then clear halt, then continue. Reset recovery is only for a phase error or a state machine that has lost step.

1. The host sends the class request **Bulk-Only Mass Storage Reset** (bmRequestType=0x21, bRequest=0xFF, wIndex=interface, no data stage) — the device resets its own BOT state machine;
2. The host **CLEAR_FEATURE(ENDPOINT_HALT)** on bulk IN and bulk OUT **separately**, clearing the halt;
3. Resend the command from the start.

These are the only two class requests in MSC (the other is GET_MAX_LUN: bmRequestType=0xA1, bRequest=0xFE, returns 1 byte = the maximum LUN number; a single-LUN device returns 0).

## 4. UAS: the successor of BOT

USB Attached SCSI Protocol (UASP) rewrites the transport layer with **streams**. Compared with BOT:

| | BOT | UAS |
|---|---|---|
| Concurrent commands | One at a time (serial) | Several commands concurrent (distinguished by Stream ID, SCSI-like queue depth) |
| Status channel | Reuses bulk IN (CSW) | An independent interrupt IN endpoint |
| Endpoints | Bulk IN + OUT | Bulk IN + OUT + interrupt IN |
| Measured HS | 30–38 MB/s ceiling | 40 MB/s+ (more pronounced on SS) |
| Interface signature | 0x08/0x06/0x50 | 0x08/0x06/0x62 |

BOT's performance ceiling comes from "the next command cannot be sent until the current one finishes" — UAS removes that limit (NCQ-style queuing). Note that UAS depends on the **Streams capability** of HS bulk endpoints (native in xHCI; there was no UAS in the EHCI era).

## 5. Multiple LUNs and typical devices

- Several slots on a card reader = several LUNs: GET_MAX_LUN returns N−1, and bCBWLUN in the CBW selects the target;
- The era of "USB mass storage" on an Android phone is over (the whole device's storage was exclusively mounted). It now uses [MTP](../其他设备类/03-PTP与MTP.md);
- Flash drives, portable hard disks, card readers, and in-car media hosts are the installed base of BOT.

## Related nodes

- Next leaf: [01-SCSI命令与UFI.md](01-SCSI命令与UFI.md) · [02-SCSI opcodes and Sense tables](02-SCSI操作码与Sense全表.md)
- Trunk: [Error handling and reliability](../../10-树干-USB核心/11-错误处理与可靠性.md) (the outline of the STALL/HALT mechanism)
- Branch: [The high-speed evolution](../../40-枝干-高速演进/01-USB3x与SuperSpeed.md) (why UAS belongs to the 3.x era)
