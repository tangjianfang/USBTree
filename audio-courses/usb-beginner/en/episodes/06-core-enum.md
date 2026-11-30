---
id: 06-core-enum
module: core-enum
title: Episode 6. Enumeration and the eight-byte Setup
cover: Enumeration
sources:
  - 10-树干-USB核心/08-枚举流程与标准请求.md
shownotes_only:
  - tech-doc/01-usb2-ch9-control.md
---

# Episode 6. Enumeration and the eight-byte Setup

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode is how the host uses endpoint zero to give a device an address.
- The core is 8 bytes. The standard requests all fit in those 8 bytes.

### You will learn

- What each field of the Setup packet means.
- The order from attach to SET_CONFIGURATION.
- Which recipient codes are defined, and which are reserved.

### Chapter: Eight bytes

- The data packet is fixed at 8 bytes, and it uses DATA0.
- Bit D7 is direction. 1 means data from device to host, which is IN.
- D6 and D5 are the type. 00 standard, 01 class, 10 vendor, 11 reserved.
- The low five bits, D4 through D0, are the recipient.
- 00000 is the device. 00001 is the interface. 00010 is the endpoint. 00011 is other.
- From 00100 through 11111, the codes are reserved.
- 00011 means other.
- This episode does not invent a job for that code.
- Bytes five and six are wIndex. A device request often uses 0.
- An interface request puts the interface number there.
- An endpoint request puts the endpoint address there.

### Chapter: The get-descriptor line

- The lesson gives eight example bytes for reading the device descriptor.
- They are 80, 06, 00, 01, 00, 00, 40, 00.
- 80 means IN, standard, recipient device.
- 06 is GET_DESCRIPTOR.
- 00 01 puts the descriptor type in the high byte and the index in the low byte.
- Type 01 is the device descriptor. Index 0.
- The next two zeros are wIndex. For a device descriptor this is not a language id.
- 40 00 is length 64, little-endian, low byte first.
- The first read often asks for 64 bytes, or fewer, to probe endpoint zero.
- An 18-byte descriptor does not exceed that request.

### Chapter: Eleven standard requests

- The lesson lists eleven standard requests. The numbers are not a neat 0 to 11.
- GET_STATUS is 0, direction IN. It reads self-powered, remote wake, or halt.
- SET_ADDRESS sets an address from 1 to 127.
- SET_CONFIGURATION writes the configuration value. Writing 0 unconfigures.
- An unknown request should STALL cleanly. Do not wedge endpoint zero.

### Chapter: From attach to configured

```diagram
caption: 从插上、复位、地址 0，到设地址，再设配置
caption_en: Attach, reset, address 0, then set address, then set configuration.
mermaid: |
  flowchart TB
  Att["Attach"]:::hw
  Rst["Reset"]:::state
  A0["Address 0"]:::device
  Desc["Get descriptor"]:::host
  Addr["Set address"]:::host
  Cfg["Set configuration"]:::state
  Att --> Rst --> A0 --> Desc --> Addr --> Cfg
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- The device pulls D+ or D- high. The host sees the attach.
- The host waits out debounce, then drives the port into reset.
- Reset is SE0 for at least 10 milliseconds. A high-speed device then chirps.
- After reset, the device waits on address 0.
- The host sends GET_DESCRIPTOR for the device descriptor, often length 64.
- That step probes how much endpoint zero can take.
- Many hosts reset once more. The lesson says most hosts, not every host must.
- Then SET_ADDRESS gives a non-zero address.
- The device switches address only after the status stage completes.
- The host uses the new address and reads all 18 bytes of the device descriptor.
- Then the configuration. First the 9-byte header, for the total length, then the whole bundle.
- Strings: language table first, then vendor, product, and serial by index.
- Last is SET_CONFIGURATION. The device is configured, and the class driver binds.
- After reset, firmware must answer on address 0.
- The lesson mentions a shorter millisecond figure with no spec section.
- That figure is left out of the recording. Address 0 must answer when reset ends.
- Endpoint zero must not NAK forever on SETUP or on the status stage.
- A long descriptor is split on endpoint zero's max packet.
- A class descriptor, such as a report descriptor, is routed to its interface.

### Chapter: SET_ADDRESS unpacked

- SET_ADDRESS moves from host to device, so D7 is 0.
- The type is standard. The recipient is the device. The low five bits are all 0.
- So the first byte is 0. That is the opposite of the 80 used to read a descriptor.
- The request number is 5. The lesson's table writes it as hex 05.
- wValue carries the new address, from 1 to 127.
- wIndex is 0. wLength is 0. There is no data stage.
- The device finishes the status stage before it leaves address 0.
- If SET_ADDRESS was ACKed and the device still answers only address 0, it switched late.
- Reading a configuration uses GET_DESCRIPTOR with type 02.
- The first wLength can be just enough for the 9-byte header.

### Chapter: Where it stopped

- If the device never leaves address 0, look at the clock and at the declared packet size.

### Chapter: Class requests use the same pipe

- After enumeration, the class driver keeps using endpoint zero.
- It sets the type bits to class, D6 and D5 equal to 01.
- A human-interface set-report uses request hex 09.
- A communications-class line coding uses request hex 20.
- A vendor request sets the type bits to 10.
- Every class request table starts by reading those five recipient bits.
- A composite device puts class 0 at device level, or the miscellaneous class code.

### Recap

- Eight-byte Setup. The first byte is direction, type, and recipient.
- Recipients: 00000 device, 00001 interface, 00010 endpoint, 00011 other.
- 00100 through 11111 are reserved. Do not name them.

### Next

- The next album continues with hubs, suspend, and errors.
- Human interface, Type-C, and SuperSpeed are separate albums.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Recipient 00000 device, 00001 interface, 00010 endpoint, 00011 other | USB 2.0 chapter 9 | 00100 through 11111 are reserved | 已核对 |
| Example GET_DESCRIPTOR bytes 80 06 00 01 00 00 40 00 | Knowledge-tree enumeration chapter | 80 is IN, standard, device. 06 is GET_DESCRIPTOR. Length 64 | 知识树 |
| SET_ADDRESS is request 5, wLength 0, address 1 to 127 | Knowledge-tree enumeration chapter | The device changes address after the status stage | 知识树 |
| Reset is SE0 for at least 10 ms, then address 0 | USB 2.0 reset timing | The uncited shorter firmware limit is not spoken | 已核对 |
| First device-descriptor read is often 64 bytes | Knowledge-tree enumeration chapter | It probes endpoint zero. It is not a rule that every host must reset twice | 知识树 |

## Show notes

- [Enumeration](../../../../10-树干-USB核心/08-枚举流程与标准请求.md)
- [Chapter 9 control transfers](../../../../tech-doc/01-usb2-ch9-control.md)
