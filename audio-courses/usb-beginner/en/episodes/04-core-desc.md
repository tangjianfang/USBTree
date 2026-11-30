---
id: 04-core-desc
module: core-desc
title: Episode 4. Descriptors
cover: Descriptors
sources:
  - 10-树干-USB核心/07-描述符详解.md
---

# Episode 4. Descriptors

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- A device introduces itself with a stack of descriptors.

### You will learn

- Device, configuration, interface, endpoint: four nested types.
- In USB 2.0, endpoint zero's max packet is a byte count.
- Bits 12 and 11 of wMaxPacketSize apply to high-speed isochronous and interrupt.

### Chapter: Nested descriptors

```diagram
caption: 设备下面是配置，配置下面是接口和端点
caption_en: A device contains configurations, then interfaces, then endpoints.
mermaid: |
  flowchart TB
  Dev["Device"]:::device
  Cfg["Configuration"]:::state
  If["Interface"]:::note
  Ep["Endpoint"]:::hw
  Dev --> Cfg --> If --> Ep
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- The outside is the device descriptor. Type hex 01. Length 18 bytes.
- It says how many configurations, how big endpoint zero is, and who made it.
- The configuration descriptor is type hex 02. The header is 9 bytes.
- The host reads those 9 bytes, takes the total length, then reads the whole bundle.
- An interface descriptor is type hex 04, also 9 bytes.
- An endpoint descriptor is type hex 05, 7 bytes.
- A string is type hex 03. It is fetched by index, not embedded in the configuration bundle.

### Chapter: Fields in the device descriptor

- The device descriptor therefore starts with 18 and type 01.
- bcdUSB 0200 means USB 2.0.
- 0210 is tied to link power management. 0300 enters USB 3.x.
- Many devices put zero in class, subclass, and protocol.
- Zero means: read the class from the interface. That is the common case.
- A hub puts hex 09 at device level.
- CDC is an exception. Its class can appear at device level, code hex 02.
- The endpoint-zero field is bMaxPacketSize0.
- In USB 2.0 and earlier it is a byte count, not a power of two.
- Legal values are only 8, 16, 32, and 64. High speed must be 64.
- In USB 3.2 the legal exponent is hex 09.
- That is 2 to the 9th, 512 bytes.
- If you see 64, read 64 bytes. Do not read 2 to the 64th.
- Three string indexes point at vendor, product, and serial. Zero means absent.
- A non-zero serial separates two devices of the same model.
- The last byte is the number of configurations. Most devices have one.

### Chapter: What one configuration wraps

- Configuration value 0 is not a normal configuration. It unconfigures the device.
- In the attributes byte, bit 7 must be 1. That bit is historical.
- Bit 6 means self-powered. Bit 5 means remote wake.
- The low five bits are reserved. Do not hide a private flag there.
- Max power is in units of 2 milliamps, not 1.
- 500 milliamps is written as 250, which is hex FA.
- Interface numbers start at 0. Alternate settings prepare several endpoint sets.
- Video often uses alternate setting 0 with no bandwidth, and setting 1 to stream.
- The interface's endpoint count does not include endpoint zero.
- Three class codes are enough for now: hex 03 human interface, 08 mass storage, 01 audio.
- The full class table stays in the notes. This episode does not read from 01 to FF.

### Chapter: Transactions in the high bits

```diagram
caption: 高速同步和高速中断，用 bit 12 到 11 表示每个微帧的事务数
caption_en: High-speed isochronous and interrupt use bits 12 and 11 for transactions per microframe.
mermaid: |
  flowchart TB
  Lo["Bits 10 to 0, packet size"]:::note
  Hi["Bits 12 to 11"]:::host
  A["0 means 1"]:::state
  B["1 means 2"]:::state
  C["2 means 3"]:::state
  Lo --> Hi
  Hi --> A
  Hi --> B
  Hi --> C
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- In the endpoint address byte, bit 7 is direction.
- IN sets that bit, so the address often carries hex 80.
- The low four bits are the endpoint number.
- The low two bits of the attributes choose the transfer type.
- 00 is control, 01 isochronous, 10 bulk, 11 interrupt.
- wMaxPacketSize is not a plain integer.
- The low 11 bits, bit 10 through bit 0, are the packet size.
- Bits 12 and 11 are for high-speed isochronous and high-speed interrupt.
- Those two bits are additional transactions: 0, 1, or 2.
- Together that is 1, 2, or 3 transactions per microframe.
- The field is section 9.6.6. The microframe relationship is section 5.7.4.
- It is not isochronous only. Interrupt uses the same bits.
- It does not turn 125 microseconds into 1 millisecond.
- A high-bandwidth endpoint must also set the polling interval to 1.
- The last byte is bInterval. Without speed and transfer type, it has no fixed unit.

### Chapter: A few more standard descriptors

- Strings are little-endian UTF-16. Index 0 is the language table, not a sentence.
- The interface association descriptor type is hex 0B.
- BOS type is hex 0F.
- The lesson says BOS is required when bcdUSB reaches 0201, or the device is USB 3.x.

### Chapter: Two parser rules

- The first GET_DESCRIPTOR may ask for only 64 bytes, or even 8.
- The device must truncate. It must not insist on pushing all 18 bytes.

### Chapter: Eighteen bytes of one mouse

- The first byte is 18, the length of this descriptor.
- The next two bytes are little-endian 0200, meaning USB 2.0.
- Low byte first, so the stream shows 00 and then 02.
- Class, subclass, and protocol are zero. The class code is on the interface.
- The next byte is 64. Endpoint zero takes at most 64 bytes.
- The lesson's example vendor id is hex 2341.
- The example product id is 0001. That is this mouse, not every mouse.
- The example device release is 0100.
- The example serial index is 0, so there is no serial number.
- The last byte is 1. One configuration.
- Those 18 bytes do not yet tell you the interfaces and endpoints.
- If that 64 is wrong, and the endpoint sends another length, the next step fails.

### Recap

- Device, configuration, interface, endpoint: types 01, 02, 04, and 05.
- The class code is usually on the interface. Device-level zero means that.
- USB 2.0 endpoint zero is 8, 16, 32, or 64 bytes. High speed must be 64.
- Exponent 09 means 512. That is SuperSpeed, not USB 2.0.
- Max power is in units of 2 milliamps. 500 milliamps is written 250.
- Bits 12 and 11 serve high-speed isochronous and high-speed interrupt.
- Additional 0, 1, or 2 means 1, 2, or 3 transactions per microframe.

### Next

- Next episode chooses among the four transfer types.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Device, configuration, interface, endpoint types 01, 02, 04, 05 | Knowledge-tree descriptor chapter | Lengths 18, 9, 9, and 7 | 知识树 |
| bMaxPacketSize0 in USB 2.0 is 8, 16, 32, or 64 bytes | Knowledge-tree descriptor chapter | High speed must be 64. It is not an exponent | 知识树 |
| USB 3.2 endpoint-zero exponent hex 09 means 512 bytes | Knowledge-tree descriptor chapter | Do not read a USB 2.0 value of 64 as an exponent | 知识树 |
| Bits 12 and 11 add 0, 1, or 2 transactions | USB 2.0 section 9.6.6 and 5.7.4 | High-speed isochronous and high-speed interrupt | 已核对 |
| Max power unit is 2 mA. 500 mA is the value 250 | Knowledge-tree descriptor chapter | Bit 6 self-powered, bit 5 remote wake | 知识树 |

## Show notes

- [Descriptors](../../../../10-树干-USB核心/07-描述符详解.md)
