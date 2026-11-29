---
title: "SCSI Commands and UFI"
layer: 枝干/设备类协议
section: MSC-大容量存储
doc-path: 20-枝干-设备类协议/MSC-大容量存储/01-SCSI命令与UFI.md
---
# SCSI Commands and UFI

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [MSC] → leaf
> ⬆️ Parent: [00-MSC Overview and BOT](00-MSC概述与BOT.md)

BOT only answers "how a command is carried." What the command itself is, is answered by this layer: a flash drive uses a reduced subset of **SCSI block commands (SBC)**. Inside CBWCB is a CDB (Command Descriptor Block), and **every multi-byte field is big-endian** — the opposite of the little-endian USB descriptors. That is the first pitfall for a beginner.

## 1. The standard interrogation after the host enumerates

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Flash drive
    H->>D: INQUIRY (who are you)
    D-->>H: 36B: vendor / product / revision
    H->>D: TEST UNIT READY (are you ready)
    alt Not ready
        D-->>H: Check Condition
        H->>D: REQUEST SENSE
        D-->>H: Not Ready / ASC 0x3A 0x00 (no medium)
    end
    H->>D: READ CAPACITY(10)
    D-->>H: 8B: last LBA + block size
    Note over H: Mount the file system, start READ(10)/WRITE(10)
```

## 2. The core commands, one by one

### 2.1 INQUIRY (0x12) — 36 bytes of standard data

| Offset | Contents | Description |
|---|---|---|
| 0 | Peripheral qualifier (high 3 bits) \| type (low 5 bits) | 0x00 = direct-access block device |
| 1–3 | RMB (removable bit 7) / version / data format | RMB=1 is the mark of a flash drive / card reader |
| 8–15 | Vendor (ASCII) | for example "SanDisk " |
| 16–31 | Product name (ASCII) | — |
| 32–35 | Revision (ASCII) | — |

The host driver decides the mount policy from this (removable medium, write-protect polling, and so on).

### 2.2 REQUEST SENSE (0x03) — error detail

18 bytes are returned. The key fields: offset 2 = Sense Key; offsets 12/13 = ASC/ASCQ. Combinations to memorize:

| Sense Key | ASC/ASCQ | Meaning |
|---|---|---|
| 0x02 Not Ready | 0x3A 0x00 | Medium not present (no card inserted) |
| 0x02 Not Ready | 0x04 0x00 | Logical unit not ready (initializing) |
| 0x05 Illegal Request | 0x20 0x00 | Unsupported command |
| 0x05 Illegal Request | 0x21 0x00 | LBA out of range |
| 0x05 Illegal Request | 0x24 0x00 | Illegal CDB field |
| 0x06 Unit Attention | 0x28 0x00 | Medium just inserted (clears the "attention" state) |
| 0x07 Data Protect | 0x27 0x00 | Write protected |

**The Unit Attention mechanism**: after a device-state change (card inserted, reset), the first command returns 0x06. The host receives the Sense and retries the original command — "the first time must fail once" is the protocol, not a bug.

### 2.3 READ CAPACITY(10) (0x25) — capacity

Returns 8 bytes (big-endian): offsets 0–3 = **the last addressable LBA**, offsets 4–7 = block length (512/4096). Capacity = (LBA+1) × block length. Above 2 TB (the 32-bit LBA overflows) it must switch to READ CAPACITY(16).

### 2.4 READ(10) 0x28 / WRITE(10) 0x2A

10-byte CDB layout:

| Offset | Field |
|---|---|
| 0 | Opcode (0x28/0x2A) |
| 1 | Flags such as RDPROTECT (usually 0) |
| 2–5 | LBA (32-bit big-endian) |
| 6 | Group number (0) |
| 7–8 | Transfer length in blocks (16-bit big-endian; 0 = 256 blocks for READ(10)? In actual READ(10), 0 means 0 blocks / invalid, and the ceiling is 65535) |
| 9 | Control byte |

Data stage: a read = the CBW declares IN + block count × block length; a write = OUT. Firmware translates the LBA into a flash page / NAND operation. From the host's point of view there is only a linear array of sectors.

### 2.5 Other commands in common use

| Command | Opcode | Use |
|---|---|---|
| TEST UNIT READY | 0x00 | A zero-data command that probes liveness and polls for a card |
| PREVENT/ALLOW MEDIUM REMOVAL | 0x1E | Eject protection (locked before the system "safely ejects") |
| READ FORMAT CAPACITIES | 0x23 | Formattable capacity (the floppy / optical era) |
| FORMAT UNIT | 0x04 | Format (used by flash-drive vendor tools) |
| SYNCHRONIZE CACHE(10) | 0x35 | Force the cache to flush — **the last command of the eject flow**. Firmware must commit the volatile buffer to the medium here |

## 3. UFI: a subset with floppy ancestry

The UFI (USB Floppy Interface) specification is an ancestral cut-down of SBC. The main differences: READ(10)/WRITE(10) exist but some fields are fixed, and the head adds a few floppy-specific commands (such as READ DEFECT DATA). Card-reader MSC devices (subclass 0x04) use UFI; a modern flash drive (subclass 0x06) uses SBC. For a firmware author: **implementing a reduced SBC subset is enough to be compatible with 99% of hosts** — INQUIRY / TEST UNIT READY / REQUEST SENSE / READ CAPACITY / READ(10) / WRITE(10) / format capacities + SYNCHRONIZE CACHE.

## 4. BOT × SCSI: the packet flow of one complete sector read

```
CBW(31B): READ(10), LBA=1000, 1 block, DataLen=512, direction IN
  ↓ bulk OUT
Device parses → cache hit / flash read → endpoint IN sends 512B (may NAK for several rounds)
  ↓ bulk IN
CSW(13B): Tag paired, Residue=0, Status=0x00
```

When looking at a capture, read the trace as the three-stage loop CBW → Data → CSW. After every CSW with Status=0x01, REQUEST SENSE must follow ([BOT main page](00-MSC概述与BOT.md), [capture methodology](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)).

## 5. Common pitfalls in a firmware implementation

- [ ] Mixing big-endian and little-endian: CDB and SCSI data are big-endian; descriptors and the CBW header are little-endian;
- [ ] REQUEST SENSE must clear itself: after the Sense data is taken, the Check Condition state is cleared, or there is a dead loop;
- [ ] A wrong RESXID/Residue calculation → the host judges a phase error → a storm of reset recovery;
- [ ] When written data hits the medium: the contract of caching SYNCHRONIZE CACHE and "safe eject." The root cause of data loss on a direct unplug is often firmware ACKing too early;
- [ ] Power-loss protection: power loss during a write tears the FAT — file-system consistency is the device's responsibility.

## Related nodes

- Previous leaf: [00-MSC概述与BOT.md](00-MSC概述与BOT.md) · Specification-level tables: [02-SCSI opcodes and Sense tables](02-SCSI操作码与Sense全表.md)
- Trunk: [Packet format and transactions](../../10-树干-USB核心/05-包格式与事务.md)
- Comparison: [PTP and MTP](../其他设备类/03-PTP与MTP.md) (why file-level access replaced block-level access)
