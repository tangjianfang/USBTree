---
id: 03-core-packet
module: core-packet
title: Episode 3. Packets, transactions, and DATA toggle
cover: Packets
sources:
  - 10-树干-USB核心/05-包格式与事务.md
---

# Episode 3. Packets, transactions, and DATA toggle

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode names packets, transactions, and the DATA toggle.

### You will learn

- A PID is four type bits plus four inverted bits.
- DATA0 and DATA1 stop a payload from being delivered twice.
- A PING is answered with ACK or NAK, not NYET.

### Chapter: Three scales

- A packet is one frame on the wire.
- A transaction is token, then data, then handshake.
- A transfer is the whole job: control, bulk, interrupt, or isochronous.

### Chapter: Eight-bit PID

- After sync, every packet has an 8-bit PID.
- The low four bits are the type. The high four bits are their inverse.
- If they do not match, the packet is dropped.
- A handshake can omit CRC. The eight PID bits are its check.
- OUT is 0001. IN is 1001. SOF is 0101. SETUP is 1101.
- DATA0 is 0011. DATA1 is 1011.
- High speed also has DATA2 and MDATA, for high-bandwidth isochronous.
- ACK is 0010. NAK is 1010. STALL is 1110.
- High speed also has NYET. Its low four bits are 0110.
- PING is in the special group. Its low four bits are 0100.
- This episode does not invent a whole-byte hex PID.
- That number is easy to mix up with the low four bits.

### Chapter: Three packet shapes

- A token is PID, a 7-bit address, a 4-bit endpoint, and a 5-bit CRC.
- Address 0 is still the default address during enumeration.
- CRC5 covers the address and endpoint, not the PID.
- The polynomial is x to the fifth, plus x squared, plus 1.
- SETUP goes only to endpoint zero. It is the first beat of a control transfer.
- SOF replaces the address with an 11-bit frame number. It does not carry application data.
- A data packet is PID, payload, 16-bit CRC, then end of packet.
- A payload may be zero bytes. An empty packet is legal. The status stage uses it.
- Maximum payload depends on speed. The section is 8.4.4.
- Low speed is at most 8 bytes. Full speed is at most 1023. High speed is at most 1024.
- Do not remember 1024 for every speed. Low speed is not 1023.
- CRC16 covers the whole payload.
- Its polynomial is x to the 16th, plus x to the 15th, plus x squared, plus 1.
- DATA0 and DATA1 are for duplicates, not two grades of reliability.
- DATA2 and MDATA are only for high-speed, high-bandwidth isochronous.
- They mark several packets inside one microframe.

### Chapter: Four handshakes

- ACK means accepted.
- NAK means busy. Try again. It is not a fatal error.
- STALL means the request is refused, or the endpoint is halted.
- NYET is not the answer to PING. It tells an OUT that next time the host should ask first.

### Chapter: Three transactions

```diagram
caption: 一笔事务是令牌、数据和握手
caption_en: A transaction is token, data, then handshake.
mermaid: |
  flowchart TB
  Tok["Token, from the host"]:::host
  Dat["Data"]:::note
  Hs["Handshake"]:::state
  Tok --> Dat --> Hs
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- An IN transaction: the host sends IN with address and endpoint.
- If the device has data, it returns a data packet, and the host answers ACK.
- If the device has nothing yet, it returns NAK. The host retries. That is not an error count.
- An OUT transaction is the other way. The host sends OUT, then data.
- The device ACKs if it keeps the data. If it is busy, it NAKs and discards the packet.
- The host sends the same packet again later.
- A SETUP transaction is SETUP plus one DATA0.
- That payload is fixed at 8 bytes, and the device ACKs.
- Those 8 bytes are the Setup packet in the enumeration episode.
- Today, remember that packet must be DATA0.
- The device must accept SETUP. It cannot NAK it, and it cannot STALL it.
- USB 2.0 section 8.4.6.4 says the function shall not STALL or NAK a SETUP token.
- A later data stage or status stage may STALL an unknown request.
- Do not collapse that into: a control transfer can never STALL.

### Chapter: PING is ACK or NAK

```diagram
caption: PING 的回答只有 ACK 或 NAK
caption_en: A PING is answered with ACK or NAK.
mermaid: |
  flowchart TB
  P["PING"]:::host
  A["ACK, space free"]:::state
  N["NAK, busy"]:::error
  P --> A
  P --> N
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
```

- High-speed bulk OUT can ask before it sends a large packet.
- The host sends PING to ask whether the endpoint has room.
- Room means ACK. Then the host sends the real OUT and data.
- Still busy means NAK. The host keeps asking, and holds the large packet.
- The answers are those two: ACK or NAK. Not NYET.
- The section is USB 2.0 8.5.1.
- The packet lesson and the transfer lesson say the same sentence.

### Chapter: Frames and the toggle

- A full-speed or low-speed frame is 1 millisecond, opened by SOF.
- High speed splits that millisecond into 8 microframes of 125 microseconds, each with SOF.
- After a successful transfer, the toggle moves between DATA0 and DATA1.
- A control transfer does not start its data stage on DATA0.
- The data stage starts on DATA1. The status stage is DATA1.
- When the endpoint halt is cleared, the toggle returns to DATA0.

### Chapter: Read one capture

- After a token, expect a data packet, DATA0 or DATA1.
- On address 0, SETUP carries 8 bytes, and the PID must be DATA0.
- An unknown PID: match the low four bits against the four groups.

### Recap

- PID low four bits are the type. High four bits are the inverse.
- Payload caps: 8 bytes low speed, 1023 full speed, 1024 high speed.
- A frame is 1 millisecond. High speed also has a 125 microsecond microframe.
- PING answers ACK or NAK. NYET is a different handshake.

### Next

- Next episode: in the device descriptor, endpoint zero's max packet is a byte count in USB 2.0.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Payload at most 8, 1023, and 1024 bytes | USB 2.0 section 8.4.4 | Low, full, and high speed | 已核对 |
| PING response is ACK or NAK, not NYET | USB 2.0 section 8.5.1 | NYET belongs to high-speed OUT data | 已核对 |
| SETUP data is DATA0 and 8 bytes | Knowledge-tree packet chapter | The device must ACK. It must not NAK or STALL the token | 已核对 |
| Function shall not NAK or STALL a SETUP token | USB 2.0 section 8.4.6.4 | A later stage may still STALL | 已核对 |
| Frame 1 ms, microframe 125 us, eight per frame | Knowledge-tree packet chapter | High-speed SOF in every microframe | 知识树 |

## Show notes

- [Packets and transactions](../../../../10-树干-USB核心/05-包格式与事务.md)
