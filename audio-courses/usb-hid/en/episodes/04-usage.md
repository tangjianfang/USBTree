---
id: 04-usage
module: cls-hid
title: Episode 4. Usages and collections
cover: Usages
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md
---
# Episode 4. Usages and collections

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This is the Human Interface Device album, episode four.
- Last time we learned to split short items.
- This time: which control each of those numbers stands for.
- Usage page numbers follow HID Usage Tables version 1.3.

### You will learn

- A usage is 32 bits: the high 16 bits are the page, the low 16 bits are the ID.
- The keyboard application is on the desktop page. Key codes are on the keyboard page.
- Collection types 0, 1, and 2 are physical, application, and logical.
- The top-level collection must be an application collection.
- Nested collections are allowed. The spec does not forbid an application inside an application.

### Chapter: Always say the page and the ID together

- "Usage 06" on its own, with no page, tells you almost nothing.
- HID 1.11, section 5.5, defines a usage as a 32-bit unsigned number.
- The high 16 bits are the usage page. The low 16 bits are the usage ID within that page.
- A descriptor usually writes them in two steps: a global usage page, then a local usage.
- In Usage Tables 1.3, page 0x01 is Generic Desktop.
- Page 0x07 is Keyboard and Keypad. Page 0x08 is LEDs. Page 0x09 is Button.
- Page 0x0C is Consumer, where the media keys live.
- Vendor-defined pages run from 0xFF00 to 0xFFFF.
- Those page numbers are not repeated in every section of HID 1.11.
- They live in the index of the usage tables. This script follows version 1.3.

### Chapter: The same 06 means two things on two pages

```diagram
caption: 键盘应用在桌面页，键码在键盘页
caption_en: The keyboard application lives on the desktop page. Key codes live on the keyboard page.
mermaid: |
  flowchart TB
  App["Desktop 01, usage 06 Keyboard"]:::host
  Keys["Keyboard page 07"]:::device
  Mod["E0 to E7 modifiers"]:::state
  App --> Keys --> Mod
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- On the Generic Desktop page, usage 0x06 is named Keyboard.
- It goes on the application collection and says: this is a keyboard.
- The key codes themselves are usages on the Keyboard page.
- Left Control is 0xE0 on the Keyboard page. Left Shift is 0xE1.
- Left Alt is 0xE2. Left GUI is 0xE3.
- The right-hand four are 0xE4 to 0xE7, in the same order: Control, Shift, Alt, GUI.
  朗读：The right-hand four are hex E 4 to hex E 7, in the same order: Control, Shift, Alt, GUI.
- Do not put these codes into the key-code array.
- HID 1.11, section 8.3, requires them to be a bitmap.
- One array entry can report only one key, and modifiers must work at the same time.
- Desktop usage 0x02 is Mouse, another application-collection usage.
- 0x01 is Pointer, usually on the physical collection inside it.
- On the desktop page, 0x30 is X, 0x31 is Y, 0x32 is Z, and 0x38 is Wheel.
- Do not use 0x08 as X. On this page, 0x08 is a multi-axis controller.
- The wheel is 0x38. It is not a convention added to the three boot-mouse bytes.

### Chapter: Collections bind controls together

- A collection is a main item. Its type code follows 0xA1.
- 0 is a physical collection: data from one geometric point, like a pointer's X, Y, and buttons.
- 1 is an application collection: the one function that software opens.
- 2 is a logical collection: it binds related usages, but is not a new application.
- 03 through 06 are report, named array, usage switch, and usage modifier.
- This episode does not cover those last four.
- A collection produces no report bits. But every collection needs a usage first.
- HID 1.11, section 6.2.2.6: collections may be nested.
- Nested collections are optional.
- The only thing you cannot leave out is the top-level application collection.
- Section 8.4 says it again: every top-level collection must be an application collection.
- A single report cannot span two top-level collections.
- An application collection inside another application is not forbidden by section 6.2.2.6.

### Chapter: How the host uses top-level collections

- A top-level application collection is the boundary the class driver uses to route reports.
- The keyboard is one top-level collection, the mouse another, and media keys a third.
- They can share one interface, separated by report IDs.
- Or they can be split across several interfaces.
- Windows creates one HID device for each top-level application collection.
- That is operating-system behavior. Neither HID 1.11 nor the usage tables say it.
- If media keys are placed inside the keyboard's top-level collection,
- some systems will not treat them as consumer controls.
- The system volume bar or media-key overlay will not appear.
- The fix is a separate application collection, with usage page 0x0C.
- The Consumer Control application usage is usage 0x01 on page 0x0C.
- The exact play and volume codes are matched up in episode six.

### Chapter: Do not mix arrays and bitmaps for the same job

- An array item reports an index into a range of usages.
- Its logical value must fall between usage minimum and usage maximum.
- If the range does not cover it, the host cannot map the index back to a key name.
- Keys that are not mutually exclusive cannot share one array field.
- Section 8.3's example is a function key used like a modifier.
- Then you need at least two array fields, with report count set to 2.
- Or switch to a bitmap, one bit per usage.
- A bitmap uses logical minimum 0, logical maximum 1, and report size 1.
- Report count equals the number of keys.
- The eight modifier bits are exactly that kind of bitmap.
- The six slots for ordinary keys are an array, not a bitmap.
- Next episode puts both parts side by side inside the eight bytes.

### Recap

- A usage is page plus ID. Desktop 0x06 is the keyboard application, not a key code.
- Key codes are on page 0x07. X, Y, and Wheel are desktop 0x30, 0x31, and 0x38.
- The top level must be an application collection. Collections may nest.
- One report never spans two top-level collections.
- An application inside an application is not forbidden. Do not memorize that as a rule.

### Next

- Next episode walks the eight bytes of a boot keyboard, following Appendix B.
- That covers modifiers, the reserved byte, the six key slots, and the LED output byte.
- When more than six non-modifier keys are down, the array is filled with ErrorRollOver.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| A usage is 32 bits: high 16 page, low 16 ID | HID 1.11 section 5.5 | Written in a descriptor as Usage Page plus Usage | 已核对 |
| Page 0x01 desktop, 0x07 keyboard, 0x08 LED, 0x09 button, 0x0C consumer; vendor 0xFF00 to 0xFFFF | HID Usage Tables 1.3 index | Page numbers from 1.3 | 已核对 |
| Desktop 0x02 Mouse, 0x06 Keyboard, 0x30 X, 0x31 Y, 0x38 Wheel | HUT 1.3 section 4 | 0x08 is not X | 已核对 |
| Keyboard page E0 to E7 are left and right Control, Shift, Alt, GUI | HUT 1.3 keyboard page; HID 1.11 section 8.3 | Must be a bitmap, not in the key array | 已核对 |
| Collection types 0 physical, 1 application, 2 logical | HID 1.11 section 6.2.2.6 | 03 to 06: report, named array, usage switch, usage modifier | 已核对 |
| Collections may nest; the top-level application collection is required | HID 1.11 section 6.2.2.6 | Collections carry no data but need a usage | 已核对 |
| Every top-level collection is an application; a report never spans two | HID 1.11 section 8.4 | A separate clause from the row above | 已核对 |
| Windows builds one HID device per top-level application collection | Knowledge-tree usages | Platform behavior; the spec names no OS | 知识树 |
| Knowledge-tree line "an application collection cannot nest another application" | Does not match the nesting wording in section 6.2.2.6 | Not spoken | 待核实 |

## Show notes

- [Usages and collections](../../../../20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md)

Usage IDs are checked against HID Usage Tables 1.3. Later versions such as 1.7 add entries; every ID spoken here (01, 02, 06, 30, 31, 38, E0 to E7) already exists in 1.3.
