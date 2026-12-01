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
- Every number follows the spec-check table in the show notes.
- This is the Human Interface Device album, episode six, the last one.
- Last time, the keyboard was an eight-byte array.
- A mouse is three bytes of relative motion, plus optional extensions.
- And media keys do not belong in the keyboard's top-level collection.

### You will learn

- The first three bytes of a boot mouse: buttons, X, Y. The BIOS only knows those three.
- The wheel is not in the boot descriptor. It is desktop usage 0x38.
- Horizontal scroll is AC Pan on the consumer page, 0x0238, and needs two bytes.
- How to turn a polling interval into reports per second, using the USB 2.0 formula, not the box.
- How report IDs divide the work when one interface has several top-level collections.

### Chapter: The first three bytes

```diagram
caption: 启动鼠标至少三个字节，后面的扩展 BIOS 忽略
caption_en: A boot mouse has three required bytes. The BIOS ignores anything after them.
mermaid: |
  flowchart LR
  B0["0 buttons"]:::device
  B1["1 X"]:::state
  B2["2 Y"]:::state
  Ext["3 to n optional"]:::note
  B0 --> B1 --> B2 --> Ext
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- In the Appendix B.2 input report, the first three bytes are fixed.
- In byte 0, bits 0, 1, and 2 are Button 1, 2, and 3.
- In the descriptor, those three bits come from the button page, usages 1 to 3.
- They usually mean left, right, and middle, but the clause just says Button 1 to 3.
- The other five bits are constant padding. Do not treat bit 3 as a fourth standard button.
- Byte 1 is the relative X motion. Byte 2 is Y.
- The logical range is minus 127 to 127, signed.
- Example: 01, 0A, FC. The low bits say Button 1 is down.
  朗读：Example: zero one, zero A, F C. The low bits say Button 1 is down.
- 0x0A means X is plus 10. 0xFC is minus 4, not plus 252.
- The sign follows the same rule as 0x15 0x81 in episode three.
- Byte 3 and beyond are device-specific and optional, the appendix says.
- The BIOS ignores those extensions. A wheel in byte 3 usually does nothing in firmware.
- The boot descriptor has no Wheel usage.
- So "no scroll wheel in the BIOS" matches the appendix. It is not a driver losing data.

### Chapter: The wheel and horizontal scroll

- The wheel usage is on the Generic Desktop page, ID 0x38.
- It is relative. One notch usually reports 1 or minus 1.
- The usage tables define Wheel as a rotary control, not a boot-protocol field.
- To scroll in the operating system, the descriptor must add that usage in report protocol.
- A common approach keeps the first three bytes identical to the boot layout.
- The wheel goes in byte 4. Then after SET_PROTOCOL to boot, the first three bytes still work.
  朗读：The wheel goes in the fourth byte. Then after SET PROTOCOL to boot, the first three bytes still work.
- For horizontal scroll, do not use desktop 0x38. That is the vertical Wheel.
- In the usage tables, AC Pan is 0x0238 on page 0x0C.
- 0x0238 does not fit in one byte, so the local usage item needs its two-byte form.
- The prefix is 0x0A, and the data is little-endian: 0x38, 0x02.
- Write it as 0x09 0x38, and the host reads usage 0x38 on that page, which is something else.
- If you send a wheel step but never the report that returns to 0, scrolling stalls.
  朗读：If you send a wheel step but never the report that returns to zero, scrolling stalls.
- Relative values have no "release". Each report is the change since the last one.
- You may skip reports whose change is 0, but do not leave the last 1 in the endpoint to repeat.

### Chapter: bInterval and reports per second

- At full-speed and low-speed, bInterval is in milliseconds, USB 2.0 section 5.7.4.
- With a 10 millisecond interval, the host asks about 100 times a second.
- With 1 millisecond, about 1000 times a second. That is 1000 divided by the milliseconds.
- Low-speed's minimum is 10 milliseconds, so a low-speed mouse cannot reach 1000 per second.
- At high-speed, the unit is a 125 microsecond microframe.
- The period is 2 to the power of bInterval minus 1, times 125 microseconds.
- With bInterval 4, the exponent is 3, and 2 to the 3rd is 8.
- 8 times 125 microseconds is 1 millisecond.
- With bInterval 1, the exponent is 0, and the period is just 125 microseconds.
- 125 microseconds means 8000 per second. That comes from the formula, not a marketing tier.
- Suppose a device writes bInterval 1, but its firmware only updates motion once a millisecond.
- An analyzer will show many identical reports, or many NAKs.
- That is not the host asking too slowly. The device simply has no new data.

### Chapter: Keep consumer controls out of the keyboard collection

- Play, Mute, Volume Up and Volume Down live on consumer page 0x0C.
- In Usage Tables 1.3, 0xCD is Play/Pause. 0xE2 is Mute.
- 0xE9 is Volume Increment. 0xEA is Volume Decrement.
- The application collection usage is 0x01 on that page, named Consumer Control.
- These keys are usually a bitmap: 1 when pressed, 0 when released.
- Send the press but not the release, and the system thinks the key is still held.
- Volume keeps climbing, or the media key gets stuck on play.
- The device should not auto-repeat while held. Repeat is the host's decision.
- If the device repeats too, it stacks on the system's repeat, and the volume jumps very fast.
- Put them in the keyboard's top-level collection, and some systems miss the consumer controls.
- Give them their own application collection, with their own report ID.
- One common numbering: 1 for keyboard input, 2 for the lights.
- 3 for the mouse, 4 for consumer controls, 5 for system control.
- That is an example plan, not numbers the spec assigns.
- System power, sleep, and wake are on the desktop page, not the keyboard page's Power key.
- Those exact IDs come from the usage tables. This episode does not read the whole table.

### Chapter: Checking the whole descriptor

- One interface with one interrupt IN endpoint can carry several top-level collections.
- Each top-level collection is one report, told apart by report ID.
- If the keyboard report must stay boot-compatible, the order of its eight bytes cannot change.
- Add a report ID in front, and that ID must disappear in boot protocol.
- So devices that need both boot and several reports often split into two interfaces.
- One interface is the boot keyboard, with no report ID.
- The other carries the mouse and consumer controls, with report IDs.
- Report size times count, plus the report ID, must not exceed the endpoint's max packet.
- Miss one End Collection, 0xC0, and the parser fails partway through.
- The device enumerates, yet Device Manager shows no usable keys or pointer.
- Use usbhid-dump, or save the transfer that reads descriptor type 0x22.
- Check that logical minimum is treated as signed, then check each section is padded to a byte.
- Every debugging story in these six episodes comes back to those two checks.

### Recap

- A boot mouse is the low three button bits, plus signed X and Y.
- The wheel is desktop 0x38. Horizontal is consumer 0x0238, with a two-byte item.
- Rate follows bInterval and speed. High-speed uses a power of two times 125 microseconds.
- Media keys are a consumer-page bitmap, and a release must send 0 again.
- Several collections need report IDs. With a boot keyboard too, split into two interfaces.

### Next

- This album ends here.
- If the next album starts with hubs, port status and split transactions are another thread.
- Human interface bytes still grow out of the descriptors from these six episodes.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Boot mouse byte 0 is Buttons 1 to 3 plus padding, byte 1 X, byte 2 Y; byte 3 onward optional | HID 1.11 Appendix B.2 | Logical range minus 127 to 127. The BIOS ignores extensions | 已核对 |
| 01 0A FC means Button 1, X = +10, Y = minus 4 | Read directly from the signed Appendix B layout | FC is minus 4, not 252 | 已核对 |
| Wheel is desktop 0x38 and not in the boot descriptor | HUT 1.3 section 4; Appendix B.2 has no such field | No wheel in the BIOS matches the appendix | 已核对 |
| AC Pan is consumer 0x0238 | HUT 1.3 section 15.16 | Needs a two-byte Usage, prefix 0x0A, data 38 02 | 已核对 |
| Full- and low-speed bInterval in ms; high-speed period is 2^(bInterval minus 1) times 125 µs | USB 2.0 section 5.7.4 | 10 ms is about 100 per second, 1 ms about 1000; high-speed bInterval 1 is 125 µs | 已核对 |
| Play/Pause 0xCD, Mute 0xE2, Volume Increment 0xE9, Decrement 0xEA | HUT 1.3 consumer page | Application usage is 0x01 on page 0x0C | 已核对 |
| A report never spans top-level collections; with report IDs every transfer starts with one byte | HID 1.11 sections 8.4 and 8.2 | Boot reports carry no ID byte | 已核对 |
| Report IDs 1 keyboard, 2 LEDs, 3 mouse, 4 consumer, 5 system control | One plan in the knowledge-tree full descriptor page | Not spec-assigned numbers | 知识树 |
| The wheel described as a third standard boot-protocol button | Appendix B.2 has no Wheel | Not spoken | 待核实 |

## Show notes

- [Mouse in detail](../../../../20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md)
- [Consumer control and media](../../../../20-枝干-设备类协议/HID-人机接口设备/07-消费控制与多媒体.md)
- [A complete report descriptor](../../../../20-枝干-设备类协议/HID-人机接口设备/11-实战完整报告描述符.md)
- [HID and HOGP close reading](../../../../tech-doc/02-hid-class-hogp.md)

The knowledge-tree consumer-control example once used inconsistent report IDs. The script does not adopt any one of them; it only says report IDs must stay consistent, and gives one plan as an example.
