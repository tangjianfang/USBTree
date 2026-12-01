---
id: 04-contract
module: pwr-pd
title: Episode 4. How a PD contract is made
cover: Contract
sources:
  - 30-枝干-接口与供电/04-USBPD协议.md
  - 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
shownotes_only:
  - tech-doc/03-usb-pd-messages-timers.md
---
# Episode 4. How a PD contract is made

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is Type-C and USB PD. This is episode four.
- Last episode's charger ports only offered current at 5 volts.
- PD negotiates voltage and current on CC. Until then, the sink stays at Type-C's 5 volt default.

### You will learn

- The bit rate is nominally 300 kbps, allowed from 270 to 330.
- The preamble is 64 alternating zeros and ones, without 4b5b coding.
- A 16-bit header: extended, object count, message ID, power role, spec revision, data role, type.
- GoodCRC copies the ID of the message just received. Without a GoodCRC, the sender retries.
- The first power object must be the 5 volt fixed supply, with current in 10 milliamp units.
- An explicit contract exists only after PS_RDY. Standard Power Range goes up to 100 watts,
- and Extended Power Range to 240 watts.

### Chapter: Bits on CC, not USB packets

```diagram
caption: 每一条消息都要等 GoodCRC。功率切换要等 PS_RDY
caption_en: Every message waits for GoodCRC. The new supply is not explicit until PS_RDY.
mermaid: |
  flowchart TB
  Cap["Source_Capabilities"]:::host
  Req["Request"]:::device
  Acc["Accept"]:::state
  Rdy["PS_RDY"]:::hw
  Cap --> Req --> Acc --> Rdy
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- PD uses BMC on CC, half-duplex.
- The table's bit rate, fBitRate, is 270 minimum, 300 nominal, 330 maximum,
  朗读：The table's bit rate, f Bit Rate, is 270 minimum, 300 nominal, 330 maximum,
- in kilobits per second.
- The preamble is 64 alternating bits, starting with 0. Chapter 5 says it is not 4b5b coded.
- After the preamble come 4b5b symbols, which form the SOP.
- The message header is 16 bits. Table 6.2.
- Bit 15 is Extended. 0 means a control or data message, 1 means an extended message.
- Bits 14 to 12 are the number of 32-bit data objects.
- Bits 11 to 9 are the message ID, the sender's own rolling counter.
- Bit 8 is the power role: 0 sink, 1 source. A receiver must not soft reset over a wrong bit here.
- Bits 7 and 6 are the spec revision. Binary 10 means 3.x. 00 is deprecated,
  朗读：Bits 7 and 6 are the spec revision. Binary one zero means 3 point x. Zero zero is deprecated,
- and is read as 2.0 when received.
- Bit 5 is the data role: 0 upstream, 1 downstream.
- If a received data role equals your own current role, and the message is not GoodCRC,
- perform Type-C error recovery.
- Bits 4 to 0 are the message type. Extended and the object count decide which table to read.

### Chapter: Four control messages to know first

- With an object count of 0, read Table 6.4.
- GoodCRC is 1. Accept is 3. Reject is 4.
- PS_RDY is 6.
  朗读：P S ready is 6.
- GoodCRC means the last message arrived intact. Its ID copies the received one. Section 6.3.1.
- The sender starts waiting for GoodCRC at the end of its own packet.
- The receiver must start sending the preamble within tTransmit.
- Cable plugs do not retry. Large unchunked extended messages do not retry either.
- Other messages may be retried. The retry counter limit is 2.
- That is nRetryCount in Table 7.12.
- With an object count above 0 and not extended, read Table 6.5.
- Source_Capabilities is 1. Request is 2.
- Vendor_Defined is 15.
- Section 6.4.1: the first power object must be a vSafe5V fixed supply.
  朗读：Section 6.4.1: the first power object must be a v Safe 5 V fixed supply.
- Fixed-supply maximum current is in 10 milliamp units. See the field table in section 6.4.1.
- Per the glossary, Standard Power Range tops out at 100 watts, Extended Power Range at 240.
- If a port can exceed 100 watts but the cable is not EPR rated, it must offer at most 100 watts.

### Chapter: From the first packet to an explicit contract

- Before the first explicit contract, the source sends capabilities on its SourceCapabilityTimer.
- The interval is tTypeCSendSourceCap: 100 minimum, 150 nominal,
- 200 milliseconds maximum.
- When GoodCRC for those capabilities arrives, the timer stops and the source waits for Request.
- After 50 attempts in a row with no GoodCRC,
- the source may switch to tTypeCSendSourceCapIdle.
- That idle interval is 100 milliseconds minimum, 5 seconds maximum. nCapsCount is the 50.
- Messages that need an answer use the SenderResponseTimer.
- tSenderResponse is 27 milliseconds minimum, 50 milliseconds maximum.
- The spec's example is Get_Source_Cap.
- That window is not the PPS keep-alive. The keep-alive is in seconds, next episode.
- After the source accepts a new request, PS_RDY must arrive within tPSTransition.
- Standard Power: 450 minimum, 500 nominal, 550 milliseconds maximum.
- Timing starts at the end of the GoodCRC packet that acknowledges Accept.
- It stops at the end of the GoodCRC packet that acknowledges PS_RDY. Section 7.31.5.1.
- On timeout, a hard reset follows, back to USB default operation.
- Hard reset is retried at most nHardResetCount times, which is 2.
- The no-response timer is 4.5 to 5.5 seconds, 5 seconds nominal.
- An explicit contract is only established after PS_RDY is acknowledged. Before that,
- the sink uses the 5 volt current advertised by Type-C.
- If an analyzer shows only Source Capabilities and GoodCRC,
- with no Request, the contract has not started.
- With Accept but no PS_RDY, the voltage should not have jumped to 9 or 15 volts yet.

### Recap

- Bit rate 270 to 330 kbps. A 64-bit preamble, not 4b5b coded.
- GoodCRC copies the ID. Fixed current is in 10 milliamp units. The first PDO must be 5 volts.
- Capabilities repeat every 100 to 200 milliseconds. After 50 unanswered, as slow as 5 seconds.
- The answer window is 27 to 50 milliseconds. The power transition window is 450 to 550.
- No PS_RDY, no explicit contract. Standard Power is 100 watts, Extended is 240.

### Next

- Next episode is PPS.
- A sink requests voltage in 20 millivolt steps. A source advertises in 100 millivolt steps.
- Keep-alive: request again within 10 seconds. After 12 to 15 silent seconds, the source resets.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| BMC bit rate 270 / 300 / 330 kbps | PD R3.3 physical-layer table, fBitRate | 64-bit alternating preamble, not 4b5b | 已核对 |
| 16-bit header: extended, object count, ID, power role, revision, data role, type | Table 6.2 | Wrong power role must not cause soft reset. Same data role and not GoodCRC means error recovery | 已核对 |
| GoodCRC=1, Accept=3, Reject=4, PS_RDY=6 | Table 6.4 | GoodCRC carries the acknowledged ID. Section 6.3.1 | 已核对 |
| Source_Capabilities=1, Request=2, Vendor_Defined=15 | Table 6.5 | First PDO must be vSafe5V fixed. Fixed current in 10 mA units | 已核对 |
| Capabilities every 100 to 200 ms before a contract; idle interval after 50 without GoodCRC | Section 7.31.3.1, Tables 7.10 and 7.12 | tTypeCSendSourceCap nominal 150 ms. Idle 100 ms to 5 s | 已核对 |
| tSenderResponse is 27 to 50 ms | Table 7.10, section 7.31.2 | For messages that need an answer, e.g. Get_Source_Cap. Not the PPS keep-alive | 已核对 |
| SPR tPSTransition 450 / 500 / 550 ms | Table 7.10, section 7.31.5.1 | From Accept's GoodCRC to PS_RDY's GoodCRC. Hard reset on timeout | 已核对 |
| Hard reset at most 2 times; no-response timer 4.5 to 5.5 s | Tables 7.12 and 7.10 | nHardResetCount, tNoResponse | 已核对 |
| SPR up to 100 W, EPR up to 240 W | Glossary | Without an EPR cable, capability stays at 100 W | 已核对 |

## Show notes

- [USB PD protocol](../../../../30-枝干-接口与供电/04-USBPD协议.md)
- [USB PD in depth: state machines and message tables](../../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [PD messages and timers (document)](../../../../tech-doc/03-usb-pd-messages-timers.md)

Extended Power tPSTransition is 830 to 1020 milliseconds. It is kept for the next episode, alongside the second-scale PPS timers, so it does not get mixed up with 550 milliseconds.
