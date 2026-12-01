---
id: 03-report-id
module: cls-hid
title: Episode 3. Report items and report ID
cover: Items
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md
---
# Episode 3. Report items and report ID

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This is the Human Interface Device album, episode three.
- Last time, the host read the report descriptor.
- This time: how the host splits that string of bytes into items.
- And why a report ID cannot be used on just one of your reports.

### You will learn

- A short-item prefix splits into three fields: tag, type, and size.
- There are only three types: main, global, and local.
- Global items stay in effect. Local items are cleared by the next main item.
- Data is signed and little-endian, so 0x15 0x81 means minus 127.
- Once you use report IDs, the first byte of every report is the ID.

### Chapter: One prefix decides how many bytes follow

- A report descriptor is not a struct. It is a string of short items.
- Each short item starts with one prefix byte.
- The top four bits are the tag. They say what kind of item this is.
- The middle two bits are the type. The bottom two bits are the data size.
- Size code 00 means no data follows.
  朗读：Size code zero zero means no data follows.
- 01 means 1 byte. 10 means 2 bytes.
  朗读：Zero one means 1 byte. One zero means 2 bytes.
- 11 means 4 bytes, not 3.
  朗读：One one means 4 bytes, not 3.
- Type 00 is main, 01 is global, 10 is local.
  朗读：Type zero zero is main, zero one is global, one zero is local.
- The data itself is little-endian, and it is read as a signed number.
- So prefix 0x15 followed by 0x81 sets a logical minimum of minus 127.
- Not unsigned 129.
- Two bytes of all ones means minus 1, not 65535.
- Get the sign wrong, and a mouse's negative motion turns into a huge positive number.
- A long item's prefix is 0xFE.
- HID 1.11 defines no actual long items. They should not appear in a normal descriptor.

### Chapter: Only main items put bits into the report

```diagram
caption: 全局项留下状态，主项才把位放进报告
caption_en: Global items keep state. A main item is what emits bits.
mermaid: |
  flowchart TB
  G["Global: page, size, count"]:::state
  L["Local: usage"]:::note
  M["Main: Input or Output"]:::device
  R["Bits in the report"]:::hw
  G --> M
  L --> M
  M --> R
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- There are five common main-item prefixes.
- Input has base value 0x80. Output is 0x90. Feature is 0xB0.
- Collection is 0xA1, followed by a type byte. End Collection is 0xC0.
- Only Input, Output, and Feature take up bits in the report.
- A collection produces no data by itself.
- If the prefix's last two bits are 01, a flags byte follows.
  朗读：If the prefix's last two bits are zero one, a flags byte follows.
- That is why you usually see 0x81, not a bare 0x80.
- The low bits of that flags byte decide how the bits are read.
- 0x81 0x02: data, variable, absolute. Good for modifier keys, one bit each.
- 0x81 0x00: data, array, absolute. Good for ordinary key codes.
- 0x81 0x06: data, variable, relative. Good for mouse X and Y.
- 0x81 0x03: constant padding. These bits hold space but carry nothing.
- Bits are packed from the low end upward.
- If a group of variable bits does not fill a byte, pad it with constant bits.
- Otherwise the lowest bit of the next group lands in the middle of this byte.
- The whole report is shifted from then on, and the host may still say the device is ready.

### Chapter: Global items stay, local items are used once

- A global item stays in effect when the next main item arrives.
- Usage page, logical minimum, and logical maximum are global items.
- Report size, report count, and report ID are global items too.
- The usage page prefix is usually 0x05, with one byte after it.
- Logical minimum is usually 0x15, logical maximum 0x25.
- A two-byte logical maximum uses 0x26, followed by two little-endian bytes.
- Report size has prefix 0x75, and its unit is bits, not bytes.
- Report count has prefix 0x95.
- The number of bits in the report is size times count.
- Swapping those two numbers is another common cause of a shifted descriptor.
- A local item only serves the next main item. When a main item appears, locals are cleared.
- Usage, usage minimum, and usage maximum are local items.
- Their prefixes are usually written 0x09, 0x19, and 0x29.
- So eight modifier keys on one page can use a single usage minimum and maximum.
- The next Input item will not inherit them.
- To change pages, you must write the global usage page again.
- Forget it, and the lights that follow are still read as keyboard-page usages.

### Chapter: A report ID is a prefix, not something you mix and match

- Report ID is a global item. Its prefix is usually 0x85, with one byte after it.
- Values run from 1 to 255. 0 is never used as a report ID.
- 0 means this descriptor does not use report IDs at all.
- Once any report declares a report ID, every report must have one.
- Input, output, and feature share the same set of IDs.
- On the wire, the first byte of every transfer is that ID.
- HID 1.11, section 8.2: without a report ID item, that prefix byte is left out.
- Boot protocol reports never contain that byte.
- The BIOS reads keys at fixed offsets. One extra byte, and the reserved byte becomes a key code.
- A single field may not span more than 4 bytes.
- A 32-bit item must start on a byte boundary.
- One USB transfer carries exactly one report.
- A report may span several transactions, but it is still one report.
- Except for the longest report, a report longer than the max packet must end with a short packet.
- Reports are byte-aligned. Any leftover bits are padded with 0 to the next byte.

### Chapter: Walk the rules through a mouse descriptor

- HID 1.11, section 8.5, has an example whose report ID is 0x0A.
- First the usage page and usage, then an application collection and a physical collection.
- Then report ID 0x0A.
- Usages X and Y, logical minimum minus 127, logical maximum 127.
- Report size 8, report count 2.
- The Input flags are data, variable, relative.
- That step puts two signed bytes into the report, X first, then Y.
- Next, logical minimum changes to 0 and maximum to 1.
- Report count 3, size 1. The usage page changes to the button page.
- Usages 1 through 3. Those are the bits for three buttons.
- Without 5 constant bits here, the next byte would start at bit 3.
- The example pads them later. Listen for that padding step.
- Report ID 0x0A appears as the first byte of every transfer.
- Without that byte, the host could not tell which report this is.

### Recap

- The last two prefix bits are the size, and 11 means 4 bytes.
  朗读：The last two prefix bits are the size, and one one means 4 bytes.
- 0x15 0x81 is minus 127. Constant bits pad to a byte boundary.
- Global items persist. Local items are cleared after a main item.
- Report IDs start at 1. Use them once and every report needs one, as its first byte.
- Boot protocol reports do not have that byte.

### Next

- Next episode covers usage pages and collections.
- A keyboard's application usage is on Generic Desktop; its key codes are on the Keyboard page.
- Mixing those two pages is why a descriptor parses, yet every key name is wrong.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Short-item prefix: bTag in bits 7 to 4, bType in bits 3 to 2, bSize in bits 1 to 0 | HID 1.11 short items; knowledge-tree report descriptor | bSize 00, 01, 10, 11 means 0, 1, 2, 4 bytes | 已核对 |
| bType 00 main, 01 global, 10 local | Same | Data little-endian and signed. 15 81 is logical minimum minus 127 | 已核对 |
| Long-item prefix 0xFE; HID 1.11 defines no long items | HID 1.11 | Should not appear in a normal descriptor | 已核对 |
| Main items Input, Output, Feature, Collection, End Collection | HID 1.11 section 6.2.2 | 81 02 variable absolute, 81 00 array absolute, 81 06 variable relative | 已核对 |
| Globals persist past a main item; locals are cleared by it | HID 1.11 item state | Usage page, Report Size, Report Count, Report ID are global | 已核对 |
| Report bits = Report Size times Report Count, packed from LSB, padded with constants | HID 1.11 sections 8.1 and 8.4 | Reports are byte-aligned | 已核对 |
| Report ID is 1 to 255; omitted when unused; otherwise each transfer starts with the 1-byte ID | HID 1.11 section 8.2 | 0 means no ID. If any report uses one, all do | 已核对 |
| A field spans at most 4 bytes; one report per transfer | HID 1.11 section 8.4 | Top-level collection must be Application | 已核对 |
| Boot protocol reports carry no report ID | HID 1.11 Appendix B | Matches the omission rule in section 8.2 | 已核对 |

## Show notes

- [Report descriptor and item encoding](../../../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)

The mouse example in section 8.5 uses report ID 0A and a logical range of minus 127 to 127. The script walks the order of items; it does not read the whole descriptor byte by byte.
