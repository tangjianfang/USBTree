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
- Every number follows the spec-check table in the show notes.
- This is the Human Interface Device album, episode five.
- The first four episodes laid out the class, descriptors, items, and usage pages.
- This one walks only the boot keyboard. Full n-key rollover in report protocol comes at the end.
- The Bluetooth route is in the show notes. The script does not cover it.

### You will learn

- The BIOS does not read the report descriptor. It only knows the eight-byte layout.
- Byte 0 is the modifier bitmap. Byte 1 is reserved.
- Bytes 2 through 7 are six slots for non-modifier keys.
- With more than six keys, or a ghost key, all six slots are filled with ErrorRollOver.
- The keyboard does not track its own lights. It must wait for SET_REPORT.

### Chapter: Why the BIOS needs a fixed report

- At power-on, the operating system's HID class driver is not loaded yet.
- The BIOS needs the keyboard to pick a boot entry, and it will not parse an arbitrary descriptor.
- So the boot subclass fixes the byte layout the BIOS expects.
- HID 1.11, Appendix B: the first eight bytes of a keyboard report must follow this layout.
- The first three bytes of a mouse report must follow its layout too. That is the next episode.
- A device may append data after that, but the report for the BIOS cannot exceed eight bytes.
- The BIOS ignores any extension. It does not read the report descriptor either.
- So the descriptor is allowed to differ from the boot layout.
- Once the class driver loads, it sends SET_PROTOCOL to switch to the report protocol.
- After a reset, the keyboard must return to the non-boot protocol its descriptor describes.
- That is the same power-up default, report protocol, from episode one.
- If firmware stays in boot protocol after reset, the host parses by descriptor and data shifts.

### Chapter: What each of the eight bytes is

```diagram
caption: 启动键盘输入报告的八个字节
caption_en: The eight bytes of a boot keyboard input report.
mermaid: |
  flowchart LR
  B0["0 modifiers"]:::device
  B1["1 reserved"]:::note
  B2["2 to 7 key slots"]:::state
  B0 --> B1 --> B2
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- Byte 0 holds eight modifier keys, one bit each, 1 when pressed.
- Bit 0 is left Control. Bit 1 is left Shift.
- Bit 2 is left Alt. Bit 3 is left GUI.
- Bits 4 to 7 are right Control, Shift, Alt, and GUI.
- These eight bits match 0xE0 to 0xE7 on the keyboard page, but 0xE0 never goes into the slots.
- Byte 1 is a constant. Appendix B says it is for the vendor, and the BIOS ignores it.
- Fill it with 0 when unused. Never put a key code into that byte.
- Bytes 2 to 7 are six slots, one key code per slot.
- An empty slot is 0. This is an array, not a stream of press and release edges.
- The full list of non-modifier keys still held down lives in those six slots.
- When a key is released, remove it from the list and send a new report.
- When everything is released, all eight bytes are 0.
- Skip that all-zero report, and the host thinks a key is still down.

### Chapter: How the report changes as keys go down

- Section 8.3 gives an example: Alt, Control, then Delete.
- Left Alt goes down: the modifier byte is binary 00000100, and the slots are still 0.
  朗读：Left Alt goes down: the modifier byte is binary 0 0 0 0 0 1 0 0, and the slots are still 0.
- That is bit 2. Then right Control goes down, giving 00010100.
  朗读：That is bit 2. Then right Control goes down, giving 0 0 0 1 0 1 0 0.
- Delete goes down: the modifier byte stays, and the first slot becomes 0x4C.
- Delete is released: the slot goes back to 0, and the modifier byte is still 00010100.
  朗读：Delete is released: the slot goes back to 0, and the modifier byte is still 0 0 0 1 0 1 0 0.
- Right Control is released: back to 00000100. Left Alt is released: back to 0.
  朗读：Right Control is released: back to 0 0 0 0 0 1 0 0. Left Alt is released: back to 0.
- The example only draws one array byte, because only one non-modifier key was down.
- A boot report still sends all eight bytes, with empty slots set to 0.
- Key codes are usages on the keyboard page, not ASCII.
- The letter A is 0x04 on that page, not the character code for A.
- Keypad Num Lock is 0x53. The keypad period is not 0x53, it is 0x63.
- Swap those two, and the keypad period turns into Num Lock.

### Chapter: Six slots full, and ghost keys

- When non-modifier keys exceed the report count, you cannot quietly drop the seventh.
- Appendix F requires every one of the six slots to be filled with Keyboard ErrorRollOver.
- Its usage ID is 0x01 on the keyboard page. It goes in all slots, not just one.
- Do the same when the device cannot tell which keys are really down together.
- The spec's own examples are a ghost key, and a rollover error.
- When the host sees all six slots at 0x01, it should discard that key event.
- Do not pass 0x01 to an application as if it were a real key.
- Full n-key rollover cannot fit in these eight bytes.
- The boot layout's array count is exactly 6.
- For more simultaneous keys, you need the report protocol and a bitmap.
- One approach: a report ID, plus a bitmap of 256 keyboard-page usages.
- 256 bits is 32 bytes. That is not the Appendix B report, and the BIOS will not accept it.
- The bitmap logic is still 0 and 1, one bit per usage.

### Chapter: The one byte for the lights

- The output report is a single byte, with no report ID.
- Bit 0 is Num Lock. Bit 1 is Caps Lock.
- Bit 2 is Scroll Lock. Bit 3 is Compose.
- Bit 4 is Kana. Bits 5 to 7 are constant.
- LED usages are on page 0x08, IDs 0x01 to 0x05.
- Usage IDs and bit masks are different numbers. Caps is usage 0x02 and mask 0x02 by chance.
- Num Lock is usage 0x01, and its mask is also 0x01.
- Scroll Lock is usage 0x03, but its mask is 0x04.
- Do not shift by the usage ID and use that as the mask.
- These lights are absolute outputs. 1 is on, 0 is off.
- 1 does not mean "toggle".
- Appendix F: without a SET_REPORT from the host, the keyboard must not keep its own light state.
- If the firmware flips Caps Lock locally, the host and the real light will fight.
- When the host turns on Caps Lock, the data byte is 0x02.
- The request is SET_REPORT, type output. Episode two already matched its high and low bytes.
- The keyboard must also support SET_IDLE.
- Appendix F says: when the interrupt endpoint is polled, send a report even with no new key.
- SET_IDLE can change that behavior, as section 7.2.4 describes.
- The recommended default idle rate is 500 milliseconds, as episode two said.

### Recap

- Eight bytes: modifiers, reserved, six key slots. Send all zeros when everything is released.
- Modifiers are a bitmap. Ordinary keys are an array, and key codes are not ASCII.
- With more than six keys, or a ghost key, all six slots carry usage 0x01.
- The lights are absolute, and only follow SET_REPORT.
- Full n-key rollover is a report-protocol bitmap, not this boot report.

### Next

- Next episode covers the first three bytes of a boot mouse.
- The wheel is not in those three bytes.
- Then we move consumer-control usages out of the keyboard collection.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| First 8 keyboard bytes and first 3 mouse bytes follow the boot layout; the BIOS report is at most 8 bytes | HID 1.11 Appendix B | The BIOS does not read the report descriptor and ignores extensions | 已核对 |
| Input byte 0 modifiers, byte 1 reserved, bytes 2 to 7 six key codes | HID 1.11 Appendix B.1 | Reserved byte should be 0 | 已核对 |
| Modifier bits: left Control to left GUI in bits 0 to 3, right side in bits 4 to 7 | HID 1.11 section 8.3 | Keyboard page E0 to E7, never in the array | 已核对 |
| Left Alt, then right Control, then Delete: modifiers 04, 14, slot 4C | HID 1.11 section 8.3 example | The example writes the modifier byte in binary. 4C is Delete | 已核对 |
| More keys than Report Count, or an undecidable combination: every array field gets ErrorRollOver | HID 1.11 Appendix F.3 | Boot keyboard limit is 6. The clause itself mentions a ghost key | 已核对 |
| ErrorRollOver is usage 0x01 on the keyboard page | HUT 1.3 keyboard page | Fill all six slots, not one | 已核对 |
| LED bits: Num, Caps, Scroll, Compose, Kana; bits 5 to 7 constant | HID 1.11 Appendix B.1 | Absolute. No local LED state without SET_REPORT, Appendix F.3 | 已核对 |
| After reset, back to the descriptor's non-boot protocol; support SET_PROTOCOL and SET_IDLE | HID 1.11 Appendix F.3 | Consistent with the default in section 7.2.6 | 已核对 |
| A 32-byte bitmap in report protocol for full n-key rollover | One approach in the knowledge-tree keyboard page | Not Appendix B. The script says the BIOS will not accept it | 知识树 |
| A matrix without diodes produces ghost keys | Appendix F only uses the term ghost key | Not spoken. Diodes are not in the clause | 待核实 |

## Show notes

- [Keyboard in detail](../../../../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md)
- [HID and HOGP close reading](../../../../tech-doc/02-hid-class-hogp.md) (show notes only; the script does not cover Bluetooth UUIDs)

Key codes follow the keyboard page of the usage tables. The script only names A as 04, Delete as 4C, Num Lock as 53, and the keypad period as 63. Do not fill in others from memory.
