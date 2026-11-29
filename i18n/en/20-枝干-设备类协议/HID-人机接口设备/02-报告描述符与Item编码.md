---
title: "Report Descriptors and Item Encoding"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md
---
# Report Descriptors and Item Encoding

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → leaf [report descriptor]
> ⬆️ Parent: [00-HID概述与定位.md](00-HID概述与定位.md)

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Report descriptors and<br/>Item encoding"))
    A self-describing byte stream
    Two shapes of an Item
      Short Item
      Long Item
    The three Item classes
      Main
      Global
      Local
    Global persists<br/>vs Local is discarded
    Bit padding and alignment of report fields
    Report ID rules
    Example: the descriptor of an<br/>8-byte Boot keyboard report
```

## 1. A self-describing byte stream

A report descriptor is not a "field table." It is a **packed bytecode**: Items laid out in order. The host HID parser "executes" those Items in order and builds the bit-level layout of the report. It sits between a "data-structure declaration" and a "small programming language" — a report descriptor is to HID data what a DTD/Schema is to XML.

Traits:

- Length is arbitrary (a few tens of bytes to a few hundred), declared by `wDescriptorLength` in the HID class descriptor;
- How it is fetched: `GET_DESCRIPTOR(wValue=0x2200)` (see [01-HID描述符.md](01-HID描述符.md));
- By convention the Item sequence ends with `0xC0` (End Collection), but strictly the parser stops when it has "read wDescriptorLength bytes."

## 2. Two shapes of an Item

### 2.1 Short Item

1 byte of header + 0/1/2/4 bytes of data:

```text
  bit  7 6 5 4 | 3 2 | 1 0
     ┌─────────┼─────┼─────┐
     │  bTag   │bType│bSize│
     └─────────┴─────┴─────┘
  bSize: 00=0 bytes  01=1 byte  10=2 bytes  11=4 bytes   (byte count of the data part)
  bType: 00=Main  01=Global  10=Local
  bTag:  Item function code (namespace depends on bType)
```

- The header is the encoding: `prefix = bTag<<4 | bType<<2 | bSize`. For example, `Usage Page` has bTag=0x0, bType=01, and 1 byte of data → prefix `0b0000_01_01 = 0x05`.
- **Data is little-endian**, and the specification interprets it as a **signed number**: if the value is negative and the data is only 1 or 2 bytes, the parser **sign-extends it to 32 bits**. So `Logical Minimum (-127)` is encoded as `15 81` (0x81 is −127), while `0x15 0xFF` means **−1, not 255** — the most common encoding accident (see the error list in [11-实战完整报告描述符.md](11-实战完整报告描述符.md)).

Multi-byte encoding examples:

| Item byte sequence | Reading |
|---|---|
| `05 01` | Usage Page (Generic Desktop), 1 byte of data |
| `26 FF 0F` | Logical Maximum (4095); prefix 0x26 = bSize 10 (2 bytes of data, little-endian) |
| `27 00 00 01 00` | Logical Maximum (65536); bSize=11 → 4 bytes of data |
| `15 81` | Logical Minimum (−127), negative sign extension |
| `26 FF FF` | Logical Maximum (**−1**), the classic sign-extension bug |
| `85 03` | Report ID (3) |
| `A4` / `B4` | Push / Pop; bSize=0, no data |

### 2.2 Long Item

The prefix is fixed at `0xFE` (bTag=0xF, bType=11, bSize=10), followed by 1 byte of explanation: high nibble `bLongItemTag`, low nibble `bDataSize`, then 0–255 bytes of data. A Long Item is an extension channel reserved by the specification. HID 1.11 defines no concrete Long Item, and a real descriptor should not contain one.

## 3. The three Item classes

### 3.1 Main (bType=00) — data and structure

| Item | Prefix (1-byte data item) | Role |
|---|---|---|
| Input | `0x80` + bitmap → in practice, for example `81 02` | Declare a "device → host" data field |
| Output | `0x90` base → for example `91 02` | A "host → device" data field (LEDs and so on) |
| Feature | `0xB0` base → for example `B1 02` | A bidirectional configuration field; control channel only |
| Collection | `A1 <type>` | Open a collection (for example `A1 01` = Application) |
| End Collection | `C0` | Close a collection |

The 1 byte of data on Input/Output/Feature is a **flag bitmap**:

| Bit | 0 | 1 | Description |
|---|---|---|---|
| bit0 | Data | Constant | Constant = padding / reserved bit |
| bit1 | Array | Variable | Array = key-code array; Variable = an independent bit field |
| bit2 | Absolute | Relative | Absolute coordinates vs relative displacement (mouse X/Y = Relative) |
| bit3 | No Wrap | Wrap | Numeric wrap |
| bit4 | Linear | Non Linear | Whether the physical mapping is linear |
| bit5 | Preferred State | No Preferred State | Whether there is a default state to fall back to |
| bit6 | No Null Position | Null State | Null State = there is a "meaningless" value (for example hat switch 8–15) |
| bit7 | Non Volatile | Volatile | Meaningful only for Output/Feature: whether the host may rewrite it |
| bit8 | Bit Field | Buffered Bytes | Packed by bit vs buffered by byte |

Common combinations to remember: `81 02` = Data,Var,Abs (ordinary bitmap); `81 00` = Data,Array,Abs (key-code array); `81 06` = Data,Var,Rel (mouse displacement); `81 03` = Const,Var,Abs (padding byte); `81 42` = Data,Var,Abs,**Null State** (hat switch).

### 3.2 Global (bType=01) — stateful, in effect across Items

| Item | bTag | Typical prefix (1 byte of data) | Role |
|---|---|---|---|
| Usage Page | 0x0 | `05 <page>` | Set the current Usage Page (the high 16 bits) |
| Logical Minimum | 0x1 | `15 <n>` | Numeric lower bound of the field (report value domain) |
| Logical Maximum | 0x2 | `25 <n>` | Numeric upper bound |
| Physical Minimum | 0x3 | `35 <n>` | Physical-quantity lower bound |
| Physical Maximum | 0x4 | `45 <n>` | Physical-quantity upper bound |
| Unit Exponent | 0x5 | `55 <e>` | Physical-unit exponent |
| Unit | 0x6 | `65 <u>` | Physical-unit encoding |
| Report Size | 0x7 | `75 <n>` | Bit width of each field |
| Report ID | 0x8 | `85 <id>` | Assign a number 1–255 to the reports that follow |
| Report Count | 0x9 | `95 <n>` | Number of fields of the same Size |
| Push | 0xA | `A4` (no data) | Push and save the entire Global state |
| Pop | 0xB | `B4` (no data) | Pop and restore |

### 3.3 Local (bType=10) — one-shot tags

| Item | bTag | Typical prefix | Role |
|---|---|---|---|
| Usage | 0x0 | `09 <id>` | Attach a Usage tag to the following Main Item |
| Usage Minimum | 0x1 | `19 <id>` | Starting Usage of an Array / bitmap field |
| Usage Maximum | 0x2 | `29 <id>` | Ending Usage |

## 4. Global persists vs Local is discarded

The mental model that makes a report descriptor make sense: **the parser keeps a Global state stack and a Local tag list**. The main loop does one thing: read an item, update state according to bType, and when it meets a Main, emit a field and clear Local.

```mermaid
flowchart TB
    RD["Read the next item<br/>prefix holds bTag, bType, bSize"]
    Q1(["Which kind of bType?"])
    GL["Global<br/>write state and keep it"]
    LC["Local<br/>accumulate the Usage list"]
    MN["Main<br/>emit a field or collection"]
    CL["Clear the Local list"]
    Q2(["Descriptor finished?"])
    LAY["Report bit layout"]
    RD --> Q1
    Q1 -->|"Global"| GL --> Q2
    Q1 -->|"Local"| LC --> Q2
    Q1 -->|"Main"| MN --> CL --> Q2
    Q2 -->|"no"| RD
    Q2 -->|"yes, wDescriptorLength consumed"| LAY
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class RD,GL,LC,MN,CL state
    class Q1,Q2 decision
    class LAY note
```

A Long Item (prefix 0xFE) does not enter these three classes. HID 1.11 also defines no concrete long item, and a real descriptor should not contain one. Push / Pop are Global items. What they push or restore is the whole Global state; they do not clear Local.



```text
Global state: { Usage Page, Logical Min/Max, Phys Min/Max,
                Unit/Exponent, Report Size, Report Count, Report ID }
   → stays in effect until a new Global Item overwrites it or Pop restores it

Local tags: { Usage, the accumulated Usage Min/Max list }
   → each time a Main Item (Input/Output/Feature/Collection) is met,
     they are attached to that Main Item, then cleared
```

So the usual writing order is: "set Global parameters (Page/Logical/Size/Count) → attach Local tags → emit a field with Main." The same `95 08` (Report Count=8) can serve several Input Items in a row until it is overwritten; each Input must have its Usage attached again.

## 5. Bit padding and alignment of report fields

- Fields are **packed continuously starting at the least significant bit (LSB)** of each byte; a field may cross a byte boundary (for example 12-bit X followed by 12-bit Y occupies 3 bytes).
- **When a bitmap (Variable) field does not fill a whole byte, Constant bits must pad it to a byte boundary**, or the entire report is misaligned from that point on:
  `Report Size(1), Report Count(3)` (3 buttons) + `Report Size(1), Report Count(5)` (Constant padding) = 1 byte.
- An Array field means "a value" (the value is a Usage number), and the unit is Report Size bits. The Boot keyboard's 6-key array is six 8-bit Array fields.
- Total report length = Σ(Report Size × Report Count), rounded up to a byte, and it must not exceed the endpoint `wMaxPacketSize`.

## 6. Report ID rules

- `85 <id>` assigns a number 1–255 to "the report defined next"; **Report ID 0 is not allowed** (0 is reserved for "no Report ID").
- Once a Report ID is used, **the first byte of that report on the wire is always the Report ID**, and the data follows; the host dispatches by ID to different parse branches.
- Within one interface, Input/Output/Feature **share one ID number space**, and each ID is unique.
- Once any report in the interface uses a Report ID, **every report must carry an ID** (there is no mixed state of "some have it").
- A device that does not use Report IDs has **no ID byte** in the report. The first byte is data.
- A Boot-protocol report is a fixed format and never contains a Report ID byte (see [04-传输与类特定请求.md](04-传输与类特定请求.md)).

## 7. Example: the descriptor of an 8-byte Boot keyboard report (commented line by line)

This is an equivalent form of the Boot keyboard descriptor in the HID 1.11 appendix, **63 bytes (0x3F)** in all, matching `wDescriptorLength=0x003F` in the example of [01-HID描述符.md](01-HID描述符.md):

```text
05 01        Usage Page (Generic Desktop)      ; Global: page=0x01
09 06        Usage    (Keyboard)               ; Local: TLC Usage = keyboard
A1 01        Collection (Application)          ; top-level collection starts
  05 07      Usage Page (Keyboard/Keypad)      ; switch to the key-code page
  19 E0      Usage Minimum (0xE0)              ; Left Ctrl
  29 E7      Usage Maximum (0xE7)              ; Right GUI
  15 00      Logical Minimum (0)               ; bit domain 0–1
  25 01      Logical Maximum (1)
  75 01      Report Size (1)                   ; 1 bit per field
  95 08      Report Count (8)                  ; 8 of them → the 1st byte
  81 02      Input (Data,Var,Abs)              ; [byte 0] modifier-key bitmap
  95 01      Report Count (1)
  75 08      Report Size (8)
  81 03      Input (Const,Var,Abs)             ; [byte 1] reserved, always 0
  95 06      Report Count (6)                  ; six 8-bit Array fields
  75 08      Report Size (8)
  15 00      Logical Minimum (0)               ; 0 = no event
  25 65      Logical Maximum (101)             ; 0x65 = key-code ceiling
  19 00      Usage Minimum (0)                 ; Array value domain maps Usage 0x00–0x65
  29 65      Usage Maximum (101)
  81 00      Input (Data,Array,Abs)            ; [bytes 2–7] 6-key array
  05 08      Usage Page (LEDs)                 ; the LED Output report follows
  19 01      Usage Minimum (Num Lock)
  29 05      Usage Maximum (Kana)
  15 00      Logical Minimum (0)
  25 01      Logical Maximum (1)
  75 01      Report Size (1)
  95 05      Report Count (5)
  91 02      Output (Data,Var,Abs)             ; 5 LED bits
  95 03      Report Count (3)
  91 03      Output (Const,Var,Abs)            ; [bits 5–7] padding to fill 1 byte
C0           End Collection                    ; top-level collection ends
```

The corresponding report byte stream (no Report ID):

| Byte | bit7 | bit6 | bit5 | bit4 | bit3 | bit2 | bit1 | bit0 |
|---|---|---|---|---|---|---|---|---|
| 0 | Right GUI | Right Alt | Right Shift | Right Ctrl | Left GUI | Left Alt | Left Shift | Left Ctrl |
| 1 | Reserved (always 0) | | | | | | | |
| 2–7 | Key-code array (0 = no key, value domain 0x00–0x65) | | | | | | | |

## Related nodes

- Parent: [00-HID概述与定位.md](00-HID概述与定位.md)
- Fetching the descriptor: [01-HID描述符.md](01-HID描述符.md)
- Usage semantics: [03-Usage体系与集合.md](03-Usage体系与集合.md)
- Combined practice and the error list: [11-实战完整报告描述符.md](11-实战完整报告描述符.md)
- Trunk foundation: [07-描述符详解.md](../../10-树干-USB核心/07-描述符详解.md)
