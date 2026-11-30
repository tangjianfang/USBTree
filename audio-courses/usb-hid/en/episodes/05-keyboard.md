---
id: 05-keyboard
module: cls-hid-adv
title: Episode 5. Eight bytes of a boot keyboard
cover: Keyboard
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md
shownotes_only:
  - tech-doc/02-hid-class-hogp.md
---
# Episode 5. Eight bytes of a boot keyboard

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- From here the reports are concrete.
- Start with the eight keyboard bytes.

### You will learn

- A boot keyboard input report is fixed at 8 bytes.
- Byte 0 is the modifier bitmap.
- Those 8 bytes do not include a report id.

### Chapter: Eight bytes

```diagram
caption: 启动键盘的输入报告固定 8 字节，不含报告号
caption_en: A boot keyboard input report is 8 bytes and has no report ID byte.
mermaid: |
  flowchart TB
  M["Byte 0 modifiers"]:::device
  R["Byte 1 reserved"]:::note
  K["Bytes 2 to 7 key codes"]:::state
  M --> R --> K
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- Subclass 1 and protocol 1 is a boot keyboard.
- Under the boot protocol the input report is 8 bytes.
- It does not grow with the report descriptor.
- Byte 0 is the bitmap of eight modifiers.
- Byte 1 is reserved.
- Bytes 2 through 7 hold at most six key codes.
- There is no report-id byte in front.

### Chapter: N-key rollover is a different report

- Six key codes fill up, and another key collides.
- N-key rollover uses another report format.
- A bitmap, or several report ids, is the usual shape.
- That is no longer these eight boot bytes.
- The lesson's boot keyboard descriptor is 63 bytes long.
- In hex that is 3F. This episode remembers the length, not every item.

### Recap

- Boot keyboard: 8 bytes, modifiers first.
- No report-id byte.
- N-key rollover is another report.

### Next

- Next is the boot mouse, and why media keys are another page.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Boot keyboard subclass 1, protocol 1 | HID 1.11 section 4.2 and 4.3 | Same interface fields as episode 1 | 已核对 |
| Boot keyboard input report is 8 bytes | Knowledge-tree keyboard chapter | Independent of the report descriptor | 知识树 |
| The boot report has no report-id byte | Knowledge-tree keyboard chapter | Even if the descriptor uses report ids | 知识树 |
| Byte 0 is modifiers. Byte 1 is reserved. Then at most six keys | Knowledge-tree keyboard chapter | Fixed boot layout | 知识树 |
| The lesson's boot keyboard descriptor is 63 bytes | Knowledge-tree keyboard chapter, hex 3F | The recording states the length only | 知识树 |

## Show notes

- [Keyboard](../../../../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md)
- [HID and HOGP notes](../../../../tech-doc/02-hid-class-hogp.md)
The HOGP page is a cross-check. This episode does not speak Bluetooth service UUIDs.
