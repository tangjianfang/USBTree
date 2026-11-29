---
title: "Complete SCSI Opcode and Sense Tables"
layer: 枝干/设备类协议
section: MSC-大容量存储
doc-path: 20-枝干-设备类协议/MSC-大容量存储/02-SCSI操作码与Sense全表.md
---
# Complete SCSI Opcode and Sense Tables

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [MSC] → appendix [specification quick reference]
> ⬆️ Parent: [00-MSC概述与BOT.md](00-MSC概述与BOT.md)
> 📖 CDB/Sense values are taken from **MSC-UFI-1.0** (§4 command set, §5 Sense tables) and the **UASP-1.0 white paper**. BOT transport is in [00-MSC概述与BOT.md](00-MSC概述与BOT.md); command practice is in [01-SCSI命令与UFI.md](01-SCSI命令与UFI.md). Command semantics of a flash drive (direct-access block device) also follow **SBC-2/SPC-3** (not cached in this library; only values that are confident are listed).

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("SCSI opcodes and<br/>the complete Sense table"))
    Complete opcode quick-reference table
      MODE SENSE 5Ah parameter pages
    CDB field by field
    Sense Data, 18 bytes, field by field
    Complete Sense Key table
    Complete Sense Key / ASC<br/>/ ASCQ combination table
    Outline of the UASP command IU
```

## 1. Complete opcode quick-reference table

Source marks: 〔UFI〕 = defined in MSC-UFI-1.0 §4; 〔SBC〕 = commonly used by SBC (the subset flash-drive firmware actually implements); 〔SPC〕 = common to SPC.

| Op | Command | Source / use |
|---|---|---|
| 00h | TEST UNIT READY | 〔UFI §4.16/SPC〕 no data stage; readiness probe, followed by REQUEST SENSE on error |
| 01h | REZERO UNIT | 〔UFI §4.12〕 floppy rezero (kept as UFI-specific) |
| 03h | REQUEST SENSE | 〔UFI §4.11/SPC〕 fetch the 18-byte Sense data of the previous command |
| 04h | FORMAT UNIT | 〔UFI §4.1〕 format the medium (floppy / card-reader case) |
| 12h | INQUIRY | 〔UFI §4.2/SPC〕 36B standard identification data (vendor / product / revision) |
| 1Ah | MODE SENSE(6) | 〔SPC/UFI 5Ah variant〕 read device parameter pages (UFI uses 5Ah MODE SENSE(10)) |
| 1Bh | START-STOP UNIT | 〔UFI §4.15〕 motor start/stop / eject (Immed, LoEj, Start bits) |
| 1Dh | SEND DIAGNOSTIC | 〔UFI §4.14〕 self-test |
| 1Eh | PREVENT/ALLOW MEDIUM REMOVAL | 〔UFI §4.6/SPC〕 lock the medium: Byte4=00h allow / 01h prevent / 11h persistent prevent |
| 23h | READ FORMAT CAPACITIES | 〔UFI §4.10〕 removable medium only: returns the list of current / maximum formattable capacities |
| 25h | READ CAPACITY(10) | 〔UFI §4.9/SBC〕 8B: last LBA (4B) + block length (4B); a required step when mounting a flash drive |
| 28h | READ(10) | 〔UFI §4.7/SBC〕 read blocks by LBA |
| 2Ah | WRITE(10) | 〔UFI §4.18/SBC〕 write blocks by LBA |
| 2Bh | SEEK(10) | 〔UFI §4.13〕 seek to an LBA |
| 2Eh | WRITE AND VERIFY(10) | 〔UFI §4.20〕 verify after write (BYTCHK bit) |
| 2Fh | VERIFY(10) | 〔UFI §4.17〕 verify written data (BYTCHK=0 when no data is transferred) |
| 35h | SYNCHRONIZE CACHE(10) | 〔SBC〕 flush the volatile cache to the medium; a support bit commonly seen on BOT flash drives |
| 37h | READ DEFECT DATA(10) | 〔SPC; rare on UFI/card readers〕 medium defect list (the "UFI-specific READ DEFECT DATA" mentioned in the task is actually an SPC command; UFI 1.0 §4 does not define it) |
| 43h | READ TOC | 〔UFI/MMC〕 read the table of contents (optical drive / kept by UFI) |
| 55h | MODE SELECT(10) | 〔UFI §4.3〕 write device parameters |
| 5Ah | MODE SENSE(10) | 〔UFI §4.4〕 read parameter pages (01h read/write error recovery / 05h floppy / 1Bh removable capability / 1Ch timer and protect) |
| A8h | READ(12) | 〔UFI §4.8〕 the 32-bit transfer-length version |
| AAh | WRITE(12) | 〔UFI §4.19〕 the 32-bit transfer-length version |

> The minimum viable set for a flash drive (not a floppy) is the 8 commands in [01-SCSI命令与UFI.md](01-SCSI命令与UFI.md): INQUIRY / TEST UNIT READY / REQUEST SENSE / READ CAPACITY / READ(10) / WRITE(10) / PREVENT ALLOW / SYNCHRONIZE CACHE.

### 1.1 MODE SENSE(10) 5Ah parameter pages (UFI §4.5)

MODE SENSE returns a MODE Parameter List: a parameter header (Mode Data Length (2B) + Medium Type + Device-Specific Param + Reserved + Block Descriptor Length (2B)) + a block descriptor + pages.

| Page code | Name | Points |
|---|---|---|
| 01h | Read-Write Error Recovery Page | Recovery parameters such as read/write retry counts and the ECC correction threshold |
| 05h | Flexible Disk Page | Floppy geometry: track count, rotation speed, bytes per sector, sectors per track |
| 1Bh | Removable Block Access Capabilities | Removable capability: Page Format (bit 4), reporting write protect D0–D1, and so on; a floppy device should support it |
| 1Ch | Timer and Protect Page | Timeout and software write protect (SWPP bit) |

Medium-type codes (Medium Type in the MODE header, summary of UFI §4.5.3): floppies are encoded by the 2DD/2HD/capacity combination (for example the 00h–1Ch segment is 720K/1.44M and so on); flash-drive firmware generally fills in 00h.

## 2. CDB field by field (UFI 12-byte CDB, multi-byte big-endian)

**READ(10) 28h / WRITE(10) 2Ah (UFI Table 25/47; the two have the same field layout):**

| Byte | Field | Description |
|---|---|---|
| 0 | Operation Code (28h/2Ah) | — |
| 1 | LUN (high 3 bits) \| DPO (bit 4) \| FUA (bit 3) \| reserved | DPO/FUA/RelAdr should be set to 0 in UFI |
| 2–5 | Logical Block Address (MSB–LSB) | Starting LBA, 32-bit big-endian |
| 6 | Reserved | — |
| 7–8 | Transfer Length (MSB, LSB) | Block count; 0 = no transfer, and that is not an error |
| 9–11 | Reserved | — |

(READ(12)/WRITE(12): bytes 6–9 are a 32-bit Transfer Length, and bytes 10–11 are reserved.)

**INQUIRY 12h (UFI Table 7 / SPC):**

| Byte | Field | Description |
|---|---|---|
| 0 | Operation Code (12h) | — |
| 1 | LUN \| EVPD (bit 0) | When EVPD=1, Byte2 is the page code (0x80 = serial number); a standard INQUIRY uses EVPD=0 |
| 2 | Page Code | Reserved when EVPD=0 |
| 3–4 | Allocation Length | The host usually requests 36h |
| 5 | Control | — |

The layout of the 36B of standard data returned is in [01-SCSI命令与UFI.md](01-SCSI命令与UFI.md) (peripheral type 0x00 direct-access block / 0x04 floppy / RMB bit 7 = 1 removable).

**REQUEST SENSE 03h (UFI Table 38):**

| Byte | Field | Description |
|---|---|---|
| 0 | Operation Code (03h) | — |
| 1 | LUN \| reserved | — |
| 2–3 | Reserved | — |
| 4 | Allocation Length | Usually 18 |
| 5–11 | Reserved | — |

Specification requirement: the Sense data of the previous command must be fetched with this command, or the next command overwrites it. REQUEST SENSE itself does not clear Sense. A UNIT ATTENTION condition is cleared after it is fetched (UFI §4.11).

**Other short CDBs in common use (UFI):**

| Command | Key fields |
|---|---|
| TEST UNIT READY 00h | Only Byte0 = opcode, the high 3 bits of Byte1 are the LUN, the rest reserved; no data stage |
| PREVENT/ALLOW 1Eh | Byte4: 00h allow removal / 01h prevent / 10h reserved / 11h persistent prevent |
| START-STOP UNIT 1Bh | Byte1 bit 0 IMMED (UFI ignores it); Byte7 bit 1 LoEj, bit 0 Start: Start=1 enables medium access, LoEj=1 and Start=0 ejects the medium |
| READ CAPACITY 25h | High 3 bits of Byte1 are the LUN; Byte8 = RelAdr should be 0. Returns 8B: Bytes0–3 = last logical block address (LBA, MSB first), Bytes4–7 = block length (bytes) |
| VERIFY 2Fh | Byte1 contains BYTCHK (bit 2): 0 = verify the medium only (no data), 1 = the host sends the data to compare |

**READ FORMAT CAPACITIES 23h (a removable-medium specialty, UFI §4.10):** returns a Capacity List: a 4B header (capacity-list length) + an 8B current-medium capacity descriptor (block count (3B) + descriptor code (1B: 01h unformatted / 02h formatted / 03h no medium) + block length (3B)) + N formattable-capacity descriptors (the same 8B structure).

## 3. Sense Data, 18 bytes, field by field (UFI Table 39, Request Sense Standard Data)

| Offset | Field | Description |
|---|---|---|
| 0 | Error Code (70h) + Valid (bit 7) | 70h = current error; Valid=1 means Information is valid |
| 1 | Reserved | (when the segmented service is 71h, this means a deferred error) |
| 2 | Sense Key (low 4 bits) | See §4 |
| 3 | Reserved | — |
| 4–7 | Information (MSB–LSB) | Usually the LBA in error, valid when Valid=1 |
| 8 | Additional Sense Length | Fixed fill 10h (10 more bytes follow) |
| 9–10 | Reserved | — |
| 11 | ASC | Additional sense code (required) |
| 12 | ASCQ | Additional sense code qualifier (required) |
| 13–17 | Reserved | — |

## 4. Complete Sense Key table (UFI Table 50)

| Key | Name | Meaning (translated from the UFI text) |
|---|---|---|
| 0h | NO SENSE | No specific information (the command succeeded) |
| 1h | RECOVERED ERROR | Completed successfully after a recovery action |
| 2h | NOT READY | Cannot be accessed (operator intervention may be required) |
| 3h | MEDIUM ERROR | An unrecoverable error caused by a medium defect or corrupted data |
| 4h | HARDWARE ERROR | An unrecoverable hardware failure |
| 5h | ILLEGAL REQUEST | The CDB or the parameter data contains an illegal value |
| 6h | UNIT ATTENTION | The medium may have been changed / the device was reset |
| 7h | DATA PROTECT | A write attempt on write-protected medium was rejected |
| 8h | BLANK CHECK | Blank medium, or an end-of-format-data mark, was encountered |
| 9h | Vendor Specific | Vendor-defined |
| Ah | Reserved | — |
| Bh | ABORTED COMMAND | The command was aborted; a retry may recover |
| Ch–Fh | Reserved | — |

## 5. Complete Sense Key / ASC / ASCQ combination table (UFI Tables 51–53, 40 entries)

> 🔍 Adversarial spot check (evolve #16): 5 groups picked at random (02/3A00, 06/2800, 07/2700, 2Bh SEEK, Sense Key 7) match a grep of the cached UFI original.

| Key | ASC | ASCQ | Meaning | | Key | ASC | ASCQ | Meaning |
|---|---|---|---|---|---|---|---|---|
| 00 | 00 | 00 | NO SENSE | | 05 | 25 | 00 | Logical unit not supported |
| 01 | 17 | 01 | Data recovered after retries | | 05 | 26 | 00 | Illegal parameter-list field |
| 01 | 18 | 00 | Data recovered by ECC | | 05 | 26 | 01 | Parameter not supported |
| 02 | 04 | 01 | Becoming ready (BECOMING READY) | | 05 | 26 | 02 | Illegal parameter value |
| 02 | 04 | 02 | Initialization required | | 05 | 39 | 00 | Saving parameters is not supported |
| 02 | 04 | 04 | Format in progress | | 06 | 28 | 00 | Not-ready transition — medium has been changed |
| 02 | 04 | FF | Device busy | | 06 | 29 | 00 | Power-on reset / bus reset occurred |
| 02 | 06 | 00 | Reference position not found | | 06 | 2F | 00 | Command cleared by another initiator |
| 02 | 08 | 00 | LUN communication failure | | 07 | 27 | 00 | Write-protected medium |
| 02 | 08 | 01 | LUN communication timeout | | 03 | 30 | 01 | Cannot read medium — unknown format |
| 02 | 08 | 80 | LUN communication overload | | 03 | 31 | 01 | Format command failed |
| 02 | 3A | 00 | **Medium not present (no card / no disk)** | | 03 | 02 | 00 | Seek not complete |
| 02 | 54 | 00 | USB-to-host-system interface failure | | 03 | 03 | 00 | Write fault |
| 02 | 80 | 00 | Insufficient resources | | 03 | 10 | 00 | ID CRC error |
| 02 | FF | FF | Unknown error | | 03 | 11 | 00 | Unrecoverable read error |
| 03 | 12 | 00 | ID-field address mark not found | | 05 | 1A | 00 | Parameter-list length error |
| 03 | 13 | 00 | Data-field address mark not found | | 05 | 20 | 00 | **Illegal command opcode** |
| 03 | 14 | 00 | Record entity not found | | 05 | 21 | 00 | **LBA out of range** |
| 04 | 40 | NN | Diagnostic failure of component NN (80h–FFh) | | 05 | 24 | 00 | **Illegal CDB field** |
| 0B | 4E | 00 | Overlapped command attempted | | — | — | — | The complete table is in SPC-3/SBC-2 |

A short list of the combinations a BOT host stack uses most (matching the table above): `02/3A00` no medium, `02/0401` becoming ready, `05/2000` illegal command, `05/2400` illegal CDB field, `05/2100` LBA out of range, `06/2800` medium changed, `06/2900` power-on reset, `07/2700` write protected, `03/1100` unrecoverable read error. The SBC case also has general values such as `02/0402` LU initializing and `00/0000` GOOD directly (the complete ASC/ASCQ table is in the SPC-3 appendix and is not cached in this library).

Two further combinations that are outside the UFI tables but standard in SPC (marked SPC; firmware can leave an error path for them first): `02/0400` LOGICAL UNIT NOT READY (cause not reported), `06/2A00` PARAMETERS CHANGED (mode parameters modified by another initiator).

**Truncation and clearing rules (UFI §4.11):** when the Allocation Length of REQUEST SENSE is shorter than the available Sense length, the device returns only the requested number of bytes and **must not** shrink the Additional Sense Length field to match. A PERSISTENT failure and a UNIT ATTENTION condition are cleared after the Sense is fetched by REQUEST SENSE.

## 6. Outline of the UASP command IU (UASP-1.0 white paper + T10 [UAS])

Pipe model (white paper §5.3, Figure 2–9): a **Command pipe** (Bulk-OUT, the host sends a CIU) + a **Status pipe** (Bulk-IN, the device returns an RIU/SIU) + **Data-IN/OUT pipes** (Bulk, Streams may be configured, SID associated with the command). High-speed mode uses xHCI/EHCI to emulate a subset of the [USB3] Streams protocol.

| IU | Identifier | Direction / pipe | Role |
|---|---|---|---|
| COMMAND IU (CIU) | 0x01 | OUT / Command | Carries the CDB, LUN, Task Tag, expected data length, and direction flags |
| SENSE IU (SIU) | 0x03 | IN / Status | On Check Condition, carries SCSI Status + Sense data |
| RESPONSE IU (RIU) | 0x04 | IN / Status | Command-completion response (includes SCSI status; a non-data command has no Data-pipe activity) |
| TASK MANAGEMENT IU | 0x05 | OUT / Command | Task management such as ABORT TASK (completion returns through a RESPONSE IU) |
| READ READY IU (RRIU) | 0x06 | IN / Status | Tells the host it may read on the data IN stream (Streams arbitration) |
| WRITE READY IU (WRIU) | 0x07 | IN / Status | Tells the host it may write to the data OUT stream |
| DATA OUT IU | see the note | OUT / Data-OUT | Carries write data and the Task Tag |

Note: IU identifier values are taken from the public content of the T10 [UAS] specification (d2095). The UASP-1.0 white paper cached in this library gives only the names and example timing of CIU/RIU/SIU/RRIU/WRIU, and does not print a code table — for the identifier of DATA OUT IU, follow the T10 original. It is not invented here. At the descriptor level, UASP relies on the Pipe Usage Class Specific Descriptor to declare what a pipe is for (white paper Table 1).

**Sense/Status IU layout (T10 UAS, the same shape as the Linux uas driver):**

| Offset | Field | Description |
|---|---|---|
| 0 | IU ID (0x03) | Identifies this IU type |
| 1 | Reserved | — |
| 2–3 | Tag (LE) | Echoes the command Tag of the COMMAND IU |
| 4–5 | Status Qualifier | Status qualifier |
| 6 | bStatus | SCSI status: 00h GOOD, 02h CHECK CONDITION, 08h BUSY, 28h TASK SET FULL (SAM standard values) |
| 7 | Sense Length | Length of the Sense data that follows |
| 8– | Sense Data | 18B standard Sense (the layout of §3) |

Timing points (white paper §5.3): a non-data command uses only the Command + Status pipes (CIU → RIU); a high-speed device emulates Streams with a pair of Bulk endpoints, and SuperSpeed uses real Streams (SID); commands may complete out of order, and the host pairs them by Tag.

## Related nodes

- Parent sub-branch: [00-MSC概述与BOT.md](00-MSC概述与BOT.md) (CBW/CSW, transport timing)
- Command practice and the minimum set: [01-SCSI命令与UFI.md](01-SCSI命令与UFI.md)
- Cached originals: [../../80-参考资料/README.md](../../80-参考资料/README.md) (MSC-UFI-1.0.pdf, MSC-BOT-1.0.pdf, UASP-1.0.zip)
