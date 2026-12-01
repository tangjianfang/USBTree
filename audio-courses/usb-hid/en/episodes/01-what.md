---
id: 01-what
module: cls-hid
title: Episode 1. What HID is, and which layer it sits on
cover: HID
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md
  - 20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md
---
# Episode 1. What HID is, and which layer it sits on

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is about the Human Interface Device class, HID. It has six episodes.
- The beginner course stopped at enumeration and the standard requests.
- This episode answers one question: why a keyboard does not need a brand-new class driver.
- It does not cover Bluetooth, and it does not take the report descriptor apart item by item.

### You will learn

- HID is a class declared on an interface. It is not another kind of plug.
- The class code is 0x03. At the device level, the class is often still 0.
- Only subclass 1 talks about a boot keyboard or a boot mouse.
- Input, output, and feature reports travel on different pipes.
- An interrupt endpoint is still polled by the host. The device never cuts in line.

### Chapter: Why the OS does not ship a driver for every keyboard

- Keyboards, mice, and gamepads give their buttons very different meanings.
- If every new shape needed its own driver, the host side would explode.
- HID's answer is simple: the device carries its own instruction sheet.
- That sheet is called the report descriptor.
- It tells the host which bits in the coming bytes are keys, and which bits are motion.
- The HID class driver on the host reads that sheet, then hands reports up the stack.
- So the firmware's job is not to invent a new kind of transfer.
- Its job is to make the report descriptor and the report bytes agree.
- When they disagree, the device still enumerates, but the keys do nothing.
- You will meet that symptom again and again in the later episodes.

### Chapter: It is declared on the interface descriptor

```diagram
caption: 设备级不绑类，HID 写在接口上
caption_en: The device class stays unbound. HID is declared on the interface.
mermaid: |
  flowchart TB
  Dev["Device class 0"]:::device
  Cfg["Configuration"]:::state
  If["Interface class 03"]:::hw
  Ep["Interrupt IN"]:::host
  Dev --> Cfg --> If --> Ep
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- The order of enumeration does not change.
- It is still the device descriptor first, then the configuration, and only then interfaces.
- Many composite devices put 0 in the device class field.
- That means: do not guess who I am at the device level. Look at each interface.
- HID is written in the class field of the interface descriptor.
- That value is 0x03.
- A keyboard-and-mouse combo is often two HID interfaces.
- One interface for the keyboard, one interface for the mouse.
- Do not look for a "keyboard" class code in the device descriptor.
- In a capture, expand the interface first, then read bInterfaceClass.

### Chapter: Subclass and protocol only pair up on a boot interface

- Interface subclass 0 means the boot protocol is not supported.
- Most gamepads, touchpads, and custom keypads use 0.
- Only subclass 1 says this interface supports the boot protocol.
- Protocol 0 carries no boot meaning when the subclass is 0.
- Protocol 1 is a boot keyboard.
- Protocol 2 is a boot mouse.
- Those two numbers only have their spec meaning when the subclass is 1.
- If the subclass is 0 but the protocol says 1, the host should not treat it as a boot keyboard.
- The BIOS needs the keyboard before any class driver is loaded.
- It cannot parse an arbitrary report descriptor.
- So the boot protocol fixes one report layout in advance.
- The keyboard gets eight bytes. The first three bytes of a mouse report are fixed too.
- Episodes five and six take those two layouts apart.
- For now, remember: the fixed layout is for the BIOS, not the final form Windows uses.

### Chapter: How the host switches between the two protocols

- After power-up, a device uses the report protocol by default.
- That means bytes are read according to the report descriptor.
- A boot-subclass device must support SET_PROTOCOL.
- Its request code is 0x0B, and it goes from host to device.
- wValue 0 switches to the boot protocol.
- wValue 1 switches back to the report protocol.
- HID 1.11, section 7.2.6, says the host should not assume which one is active.
- During setup, it should set the protocol it wants.
- A non-boot device that receives this request should STALL.
- So if an analyzer shows SET_PROTOCOL being stalled,
- check whether the subclass is 0 before you blame the firmware.
- GET_PROTOCOL reads the current value back, in one data byte.
- 0 means boot, 1 means report. Its request code is 0x03.

### Chapter: Three reports, not three new transfer types

```diagram
caption: 输入走中断输入，特性报告只走控制管道
caption_en: Input uses interrupt IN. Feature reports use the control pipe only.
mermaid: |
  flowchart TB
  In["Input report"]:::device
  Out["Output report"]:::state
  Feat["Feature report"]:::note
  IntIn["Interrupt IN"]:::hw
  IntOut["Interrupt OUT, optional"]:::hw
  Ctrl["Control pipe"]:::host
  In --> IntIn
  Out --> IntOut
  Out --> Ctrl
  Feat --> Ctrl
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- There are three kinds of report. Their number goes in the wValue of the class request.
- 1 is input: state the device hands to the host.
- 2 is output: state the host hands to the device, such as keyboard lights.
- 3 is feature: used to read and write settings, not a stream of key presses.
- The normal path for an input report is the interrupt IN endpoint.
- In the table in HID 1.11, section 4.4, interrupt IN is required.
- The same section lists the control pipe as the other one. Interrupt OUT is optional.
- The table has no bulk, and no isochronous.
- Output can use interrupt OUT, or SET_REPORT on the control pipe.
- Interrupt OUT is optional. Without it, the lights go over control.
- Feature reports use the control pipe only.
- They use GET_REPORT and SET_REPORT, with report type 3.
- Do not wait for a feature report on the interrupt endpoint.
- It will never show up in that stream.

### Chapter: The word "interrupt" is easy to mishear

- The beginner course said: on the bus, the host always speaks first.
- HID does not break that rule.
- Interrupt IN means the host asks at the rate set by bInterval.
- If the device has a new report, it puts it in a data packet.
- If it has nothing new, it can answer NAK, meaning nothing right now.
- When a key press seems to reach the PC instantly, that is the host asking often enough.
- It is not the keyboard grabbing a frame on the bus.
- SET_IDLE lets the device keep answering NAK while the report has not changed.
- When the idle time runs out, it must send a report even without a change.
- The exact bytes and the 4 millisecond unit come in the next episode.
- For now, remember: silence is protocol behavior. It does not mean the wire is broken.
- If an analyzer shows interrupt IN answering NAK all the time,
- first tell apart "no key was pressed" from "the idle rate suppressed repeat reports".

### Chapter: What to check first when debugging

- When Device Manager shows a human interface device, that only proves the interface class is 03.
- It does not prove the report descriptor can be parsed.
- If parsing fails, key presses never reach the system.
- Yet the enumeration log may already have reached the configured state.
- So first note the interface class, subclass, and protocol from the configuration descriptor.
- Then look separately at the read of the report descriptor.
- That read is not part of the configuration descriptor.
- It is a later GET_DESCRIPTOR, with type 0x22.
- Its length must match the length declared in the HID class descriptor.
- Too short or too long, and the host parser goes out of step from some item onward.
- The next episode starts from that nine-byte class descriptor.

### Recap

- HID is interface class 0x03, and it describes itself with a report descriptor.
- Only subclass 1 has the boot protocol. Protocol 1 is keyboard, 2 is mouse.
- After power-up the default is the report protocol. Only the BIOS switches to boot.
- Input uses interrupt IN. Feature reports use the control pipe only.
- Interrupt is still host polling. Constant NAKs are not necessarily a fault.

### Next

- Next episode walks through the nine-byte HID class descriptor.
- Then it lines up the high and low bytes of wValue for the six class requests against HID 1.11.
- It also explains why the report descriptor does not arrive with the configuration.

## Spec check

Spoken numbers follow HID 1.11. Where the knowledge tree disagrees with the spec, the script uses the spec and flags the conflict here.

| Claim | Source | Note | Status |
|---|---|---|---|
| Interface class code 0x03 | HID 1.11; knowledge-tree HID overview | On the interface descriptor. Device class is often 0 | 已核对 |
| Subclass 0 is not boot, subclass 1 is boot | HID 1.11 section 4.2 | Protocol numbers mean keyboard or mouse only when subclass is 1 | 已核对 |
| Protocol 1 keyboard, protocol 2 mouse | HID 1.11 section 4.3 | Pairs with the row above | 已核对 |
| Report protocol is the power-up default; host should send SET_PROTOCOL | HID 1.11 section 7.2.6 | wValue 0 is boot, 1 is report. Non-boot devices should STALL | 已核对 |
| GET_PROTOCOL bRequest 0x03, SET_PROTOCOL 0x0B | HID 1.11 section 7.2 request table | bmRequestType 10100001 for GET, 00100001 for SET | 已核对 |
| Report type 1 input, 2 output, 3 feature | HID 1.11 section 7.2.1 | In the high byte of Get_Report wValue | 已核对 |
| Input on interrupt IN; feature only on the control pipe | HID 1.11 section 7.2.1 remarks | Interrupt OUT optional. No bulk or isochronous for reports | 已核对 |
| GET_REPORT required for all devices; protocol requests only for boot devices | HID 1.11 section 7.2 table notes | 0x05 is not GET_PROTOCOL | 已核对 |
| Boot keyboard report at most 8 bytes; first 3 mouse bytes fixed | HID 1.11 Appendix B | Details in episodes 5 and 6. BIOS ignores extensions | 已核对 |
| Any knowledge-tree wording that feature reports can ride the interrupt stream | Conflicts with section 7.2.1 | Not spoken | 待核实 |

## Show notes

This episode covers the first half of "HID basics" on the HID path. Listen alongside the articles; you do not need to finish them first.

- [HID overview](../../../../20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md)
- [Transfers and class requests](../../../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)

Bluetooth HID uses the same report model. Its service UUIDs are not part of this album.
