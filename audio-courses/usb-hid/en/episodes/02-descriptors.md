---
id: 02-descriptors
module: cls-hid
title: Episode 2. The class descriptor and class requests
cover: Descriptors
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md
  - 20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md
---
# Episode 2. The class descriptor and class requests

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This is the Human Interface Device album, episode two.
- Last time we learned that the class code lives on the interface.
- This time we line up the class descriptor and the six class requests, field by field.
- The class-request fields are read straight from HID 1.11, section 7.2.

### You will learn

- The configuration descriptor carries a nine-byte HID class descriptor.
- The report descriptor is not in those nine bytes. It needs a separate read.
- In GET_REPORT, the high byte is the report type and the low byte is the report ID.
- In SET_IDLE, the high byte is the duration, in units of 4 milliseconds.
- The phrase "high-speed" in HID 1.11 is not USB 2.0 High-Speed.

### Chapter: Nine bytes that say an instruction sheet exists

```diagram
caption: 类描述符只声明报告描述符的类型和长度
caption_en: The class descriptor only names the report descriptor type and its length.
mermaid: |
  flowchart TB
  Hid["HID descriptor 0x21"]:::hw
  Len["wDescriptorLength"]:::note
  Get["GET_DESCRIPTOR 0x22"]:::host
  Rep["Report descriptor"]:::device
  Hid --> Len --> Get --> Rep
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Right after the interface descriptor comes the HID class descriptor.
- Its type is 0x21.
- With a single report descriptor, its length is usually 9.
- The fields are: length, type, bcdHID, country code, and number of descriptors.
- Then the type and length of each subordinate descriptor.
- bcdHID is in BCD. HID 1.11 is written as 0x0111.
- Country code 0 means not specified. In the keyboard appendix, 33 means US.
- We will not memorize the country table. 0 is the most common value.
- The number of descriptors is at least 1, because a report descriptor is mandatory.
- Subordinate type 0x22 is the report descriptor.
- The next two bytes are its length, little-endian.
- In the boot keyboard example, it is 0x3F, which is 63 bytes.
- Type 0x23 is the physical descriptor. It is optional, and we skip it here.

### Chapter: The report descriptor is read on its own

- The configuration read brings up the device, configuration, interfaces, and endpoints in one go.
- The report descriptor is not in that read.
- Next, the host sends a standard GET_DESCRIPTOR.
- bmRequestType is 0x81.
- That means: device to host, standard request, recipient is the interface.
- bRequest is 06, the same request code used to read the device descriptor.
- The difference is in wValue. The high byte is the descriptor type.
- For the report descriptor, the high byte is 0x22 and the low byte is index 0.
- So wValue is written as 0x2200.
- wIndex is the interface number. wLength is the length from the class descriptor.
- If an analyzer shows the configuration descriptor but no 0x22 read,
- the class driver never got its instruction sheet, and keys will not reach the system.
- If the returned length differs from wDescriptorLength, parsing goes out of step.
- That is the most common descriptor problem of all.

### Chapter: Six class requests, request codes first

- The recipient of a class request is the interface.
- For reads, bmRequestType is 0xA1.
- In binary that is 10100001: device to host, type class, recipient interface.
  朗读：In binary that is 1 0 1 0 0 0 0 1: device to host, type class, recipient interface.
- For writes it is 0x21, binary 00100001.
  朗读：For writes it is hex 2 1, binary 0 0 1 0 0 0 0 1.
- There are only six request codes. HID 1.11, section 7.2, lists them in one table.
- 01 is GET_REPORT. 02 is GET_IDLE.
- 03 is GET_PROTOCOL. 04 through 08 are reserved.
- 09 is SET_REPORT. 0A is SET_IDLE.
  朗读：0 9 is SET REPORT. 0 A is SET IDLE.
- 0B is SET_PROTOCOL.
  朗读：0 B is SET PROTOCOL.
- The table notes say every device must support GET_REPORT.
- GET_PROTOCOL and SET_PROTOCOL are only required of boot devices.
- Do not treat 05 as GET_PROTOCOL. 05 is in the reserved range.
- A device with subclass 0 should STALL a protocol request.

### Chapter: The high and low bytes of wValue

- GET_REPORT and SET_REPORT share the same wValue layout.
- HID 1.11, section 7.2.1, says the high byte is the report type.
- The low byte is the report ID. Without report IDs, the low byte is 0.
- Type 1 is input, 2 is output, 3 is feature.
- So reading an input report with no report ID gives 0x0100.
- High byte 01 is input. Low byte 00 is the report ID.
- On the wire, wValue is little-endian. The low byte goes first.
- In a capture you see 00 first, then 01. Do not match it in written order.
- Put the type in the low byte, and the device will STALL, or send the wrong report.
- SET_IDLE goes the other way: the duration is in the high byte.
- The low byte is the report ID. Low byte 0 means every input report on this interface.
- High byte 0 means an infinite duration. The endpoint only sends data when the report changes.
- Polls with no change are held off with NAK.
- When the high byte is not 0, the unit is 4 milliseconds.
- High byte 1 means 4 milliseconds. High byte 4 means 16 milliseconds.
- The range is 4 milliseconds to 1.020 seconds.
- The accuracy is plus or minus ten percent, plus 2 milliseconds.
- The recommended default idle rate for a keyboard is 500 milliseconds.
- For mice and joysticks it is infinite, which means report only on change.
- If the duration is shorter than the polling interval, reports follow the polling interval.
- A device cannot report more often than the host comes to ask.

### Chapter: Two transactions that match on an analyzer

- Turning on the Caps Lock light uses SET_REPORT.
- Request code 09, bmRequestType 0x21.
- For an output report without a report ID, the wValue high byte is 02 and the low byte is 0.
- One data byte. Caps Lock is bit 1 of that byte, so the value is 02.
- The light is absolute state. 02 means on. It does not mean "toggle once".
- To turn the light off, the host must send that bit as 0.
- Reading eight bytes of keyboard input uses GET_REPORT.
- bmRequestType 0xA1, request code 01.
- wValue is 0x0100, wLength is 8.
- This control read returns the same format as the input report on the interrupt endpoint.
- It is good for grabbing the current state during setup.
- The spec says: do not use it in place of the interrupt endpoint for routine polling.

### Chapter: A wording trap in the endpoint packet size

- HID 1.11, section 5.6, puts a limit on the data in one transaction.
- For low-speed, it is 8 bytes.
- It calls the other tier "high-speed", with a limit of 64 bytes.
- The same sentence allows one transaction per USB frame, and a frame is 1 millisecond.
- A 1 millisecond frame is full-speed, not the 125 microsecond microframe of High-Speed.
- So "high-speed" here only means faster than low-speed.
- Do not file it under the 480 megabit tier.
- USB 2.0 High-Speed interrupt endpoints have their own limit, up to 1024 bytes.
- That is USB 2.0 sections 5.7.4 and 9.6.6 from the beginner course, not this HID 1.11 line.
- The example boot keyboard endpoint has a max packet of 8 and a bInterval of 10.
- At full-speed, bInterval is in milliseconds.
- USB 2.0, section 5.7.4: full-speed can ask for 1 to 255 milliseconds.
- Low-speed can only ask for 10 to 255 milliseconds, nothing denser.
- The power-of-two meaning for high-speed microframes waits for the mouse episode.

### Recap

- The class descriptor is type 0x21. It only declares report descriptor type 0x22 and its length.
- The report descriptor is read with a standard GET_DESCRIPTOR, wValue 0x2200.
- In GET_REPORT the high byte is the type. In SET_IDLE the high byte is the duration.
- The duration unit is 4 milliseconds. 0 means report only on change.
- The 64 bytes in that section are not USB 2.0 High-Speed.

### Next

- Next episode takes apart the short items in a report descriptor.
- Two prefix bits for the type and two for the size decide how many data bytes follow.
- It also explains why report IDs are all or nothing.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| HID class descriptor type 0x21, report descriptor type 0x22 | HID 1.11; knowledge-tree HID descriptors | Class descriptor sits in the configuration. Report descriptor is read separately | 已核对 |
| bcdHID example 0x0111 | Knowledge-tree HID descriptors; HID 1.11 | BCD for 1.11 | 已核对 |
| Report descriptor read: bmRequestType 0x81, bRequest 0x06, wValue 0x2200 | HID 1.11 descriptor requests; knowledge tree | High byte is descriptor type. wIndex is the interface | 已核对 |
| Class requests: read 0xA1, write 0x21; bRequest 01, 02, 03, 09, 0A, 0B | HID 1.11 section 7.2 table | 04 to 08 reserved. GET_REPORT required for all; protocol requests only for boot | 已核对 |
| Get_Report wValue: high byte report type, low byte report ID | HID 1.11 section 7.2.1 | Type 01 input, 02 output, 03 feature. Low byte 0 without IDs | 已核对 |
| Set_Idle: high byte duration, low byte report ID | HID 1.11 section 7.2.4 | 0 is infinite. Otherwise 4 ms per LSB, range 4 ms to 1.020 s | 已核对 |
| Idle accuracy plus or minus (10% + 2 ms); keyboard default 500 ms, mouse and joystick infinite | HID 1.11 section 7.2.4 | If shorter than polling, polling interval wins | 已核对 |
| Section 5.6 limits: low-speed 8 bytes, "high-speed" 64 bytes, described with 1 ms frames | HID 1.11 section 5.6 | Not USB 2.0 High-Speed; that limit is in USB 2.0 section 5.7.4, up to 1024 | 已核对 |
| Full-speed interrupt period 1 to 255 ms, low-speed 10 to 255 ms | USB 2.0 section 5.7.4 | Same unit as boot keyboard bInterval 10. High-speed uses powers of two | 已核对 |
| Knowledge-tree page puts report ID in the GET_REPORT high byte and the SET_IDLE duration in the low byte | Opposite of HID 1.11 sections 7.2.1 and 7.2.4 | Not spoken | 待核实 |

## Show notes

- [HID descriptors](../../../../20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md)
- [Transfers and class requests](../../../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)

The knowledge-tree Setup example `A1 01 01 00 00 00 08 00` assumes the type is in the low byte, which conflicts with HID 1.11 section 7.2.1. The script follows the spec: reading an input report with report ID 0 uses wValue `0x0100`, sent little-endian as `00` then `01`, so the whole packet is `A1 01 00 01 00 00 08 00`. Likewise, SET_REPORT for the Caps Lock light is `21 09 00 02 00 00 01 00`.
