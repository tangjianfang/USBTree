---
id: 06-mouse
module: cls-hid-adv
title: Episode 6. Mouse, media keys, and the full descriptor
cover: Mouse
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md
  - 20-枝干-设备类协议/HID-人机接口设备/07-消费控制与多媒体.md
  - 20-枝干-设备类协议/HID-人机接口设备/11-实战完整报告描述符.md
shownotes_only:
  - tech-doc/02-hid-class-hogp.md
---
# Episode 6. Mouse, media keys, and the full descriptor

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- The eight keyboard bytes can sit down.
- This episode is the mouse, then why media keys change page.

### You will learn

- A basic boot mouse report is 3 bytes.
- Consumer controls live on another usage page.
- The full descriptor stays in the notes.

### Chapter: Three mouse bytes

```diagram
caption: 启动鼠标的基础报告是按钮、X 和 Y
caption_en: A boot mouse report starts with buttons, X, and Y.
mermaid: |
  flowchart TB
  B["Buttons"]:::device
  X["X"]:::state
  Y["Y"]:::state
  B --> X --> Y
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- The boot mouse protocol number is 2.
- The basic input report is 3 bytes.
- Byte 0 is the buttons.
- The next two bytes are X and Y.
- A wheel is often one more byte.
- That byte is not required on every boot mouse.
- So the basic format spoken here is 3 bytes.

### Chapter: Media keys are not the keyboard page

- Volume, play, and mute are not on the keyboard page.
- They are on the consumer usage page.
- They are often another top-level collection.
- Collections are separated by report id.
- The full descriptor is linked in the notes.
- This episode does not read every item aloud.

### Recap

- Boot mouse: buttons, X, and Y.
- Media keys change page, and often change collection.
- The descriptor body is in the notes, not in the subtitles.

### Next

- The human-interface album ends here.
- Connectors and power are the Type-C album.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Boot mouse protocol 2 | HID 1.11 section 4.3 | Subclass must still be 1 | 已核对 |
| Basic boot mouse report is 3 bytes | Knowledge-tree mouse chapter | Buttons, X, and Y. A wheel byte is extra | 知识树 |
| A wheel byte is not part of the basic 3 | Knowledge-tree mouse chapter | Not spoken as required on every mouse | 知识树 |
| Consumer controls use the consumer page | Knowledge-tree consumer chapter | Separate from the keyboard page | 知识树 |
| Several top-level collections use report ids | Knowledge-tree full descriptor | Same rule as episode 4 | 知识树 |

## Show notes

- [Mouse](../../../../20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md)
- [Consumer controls](../../../../20-枝干-设备类协议/HID-人机接口设备/07-消费控制与多媒体.md)
- [A full report descriptor](../../../../20-枝干-设备类协议/HID-人机接口设备/11-实战完整报告描述符.md)
- [HID and HOGP notes](../../../../tech-doc/02-hid-class-hogp.md)
