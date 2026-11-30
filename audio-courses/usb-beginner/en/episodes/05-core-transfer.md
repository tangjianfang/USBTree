---
id: 05-core-transfer
module: core-transfer
title: Episode 5. Four transfer types
cover: Transfers
sources:
  - 10-树干-USB核心/06-四种传输类型.md
  - 10-树干-USB核心/13-总线带宽与调度计算.md
---

# Episode 5. Four transfer types

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode chooses a transfer by the promise it makes.

### You will learn

- Control, bulk, interrupt, and isochronous promise different things.
- The same bInterval means different times at different speeds.
- High-bandwidth bits do not turn 125 microseconds into 1 millisecond.

### Chapter: Four promises

```diagram
caption: 四种传输承诺的东西不一样
caption_en: The four transfers promise different things.
mermaid: |
  flowchart TB
  Q1(["Which promise?"]):::decision
  Ctl["Control"]:::host
  Bulk["Bulk"]:::state
  Int["Interrupt"]:::device
  Iso["Isochronous"]:::hw
  Q1 --> Ctl
  Q1 --> Bulk
  Q1 --> Int
  Q1 --> Iso
  classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- Control carries commands, configuration, and enumeration.
- It retries. Time is not guaranteed. Endpoint zero keeps a reserved share.
- Bulk moves large data. It retries. Correctness is kept. Bandwidth is not promised.
- Interrupt is for small packets that need a maximum gap.
- It retries. The host promises to ask on the interval.
- Isochronous is for audio and video that cannot wait.
- It reserves bandwidth, and it does not retry.
- A keyboard on bulk stalls when the bus is busy.
- A disk on interrupt spends a precious slot on bulk cargo.
- Live audio on bulk sounds fine until the bus is busy, then it breaks.

### Chapter: Three stages of control

- Control is the only transfer whose shape is fixed.
- Stage one is setup. The host sends SETUP and 8 bytes. The device must ACK.
- Stage two is data. It may be empty. If present, it starts on DATA1.
- Stage three is status, in the opposite direction from the data stage.
- The device reports success with a zero-length data packet.
- To refuse the request, STALL in the data stage or the status stage.
- That STALL clears when the next SETUP arrives.
- A STALL on another endpoint stays until the host clears it.
- Endpoint zero max packet: low speed 8.
- Full speed may be 8, 16, 32, or 64. High speed is 64. SuperSpeed is 512.
- In USB 2.0 those are byte counts. The exponent belongs to SuperSpeed.
- Enumeration, standard requests, and class requests all use this pipe.

### Chapter: Bulk

- Bulk tries to finish quickly without starving isochronous and interrupt.
- Max packet: full speed 64 bytes, high speed 512. Low speed has no bulk.
- The lesson quotes a full-speed theoretical ceiling near 1.216 megabytes per second.
- That comes from the chapter 5 bandwidth table, not from one measured cable.
- A measurement will be lower. Do not call about 1 megabyte per second the spec cap.

### Chapter: Interrupt is scheduled polling

- Interrupt is the host asking on a reservation, not a device IRQ line.
- Max packet: low speed 8, full speed 64, high speed 1024.

### Chapter: One byte, four meanings

- Low-speed interrupt: bInterval is a frame count. One frame is 1 millisecond.
- The legal range is 10 to 255.
- So the fastest low-speed interrupt is about 100 hertz, not 1000.
- Full-speed interrupt is also a frame count, range 1 to 255.
- bInterval 1 is 1 millisecond, which is 1000 hertz.
- A 1000 hertz mouse can be a full-speed interrupt endpoint.
- Full-speed isochronous uses 2 to the bInterval minus 1, in frames.
- bInterval runs from 1 to 16, from 1 millisecond out to 32.768 seconds.
- High-speed interrupt and isochronous use 2 to the bInterval minus 1.
- Multiply that by 125 microseconds.
- bInterval is still 1 to 16.
- The minimum is 125 microseconds, which is 8000 hertz when bInterval is 1.
- The maximum is 2 to the 15th times 125 microseconds, which is 4.096 seconds.
- It is not 16 microframes, and it is not 256 milliseconds. The lesson struck that old line.
- For 1 millisecond at high speed, set bInterval to 4.
- 2 to the 3rd is 8. Eight times 125 microseconds is 1 millisecond.
- SuperSpeed interrupt and isochronous use the same formula. The unit is still 125 microseconds.
- How to fill the field is section 9.6.6. The periods point at sections 5.6.4 and 5.7.4.

### Chapter: High bandwidth adds attempts

- Bits 12 and 11 add 0, 1, or 2 extra transactions per microframe.
- Together that is 1, 2, or 3 transactions per microframe.
- A high-bandwidth endpoint must set bInterval to 1.
- Those bits do not mean: I want 1 millisecond, so I write interval 1.
- Interval 1 at high speed is 125 microseconds.
- For 1 millisecond, write the exponent 4. Do not change those two bits.

### Chapter: Isochronous does not retry

- Full-speed isochronous is at most 1023 bytes per frame.
- High speed is at most 1024 bytes per transaction, times 1 to 3 per microframe.
- That 1 to 3 is the high-bandwidth field.
- A missed packet is not repeated. The next slot is the next chance.

### Chapter: Who sits down first

- A high-speed microframe is 125 microseconds.
- The lesson says one microframe can hold about thirteen 512-byte bulk transactions.
- A full-speed 1 millisecond frame uses the same order.
- The lesson checks one full-speed 64-byte bulk transaction.
- Payload 64 bytes, protocol overhead 13 bytes, matching Table 5-9.
- Those 13 bytes cover sync, PID, checks, and the gap between packets.
- A full-speed frame has 12000 bit times.
- That is 12 megabits times 1 millisecond, section 11.2.2.

### Chapter: Three devices

- A keyboard uses interrupt. At full speed, interval 1 means 1 millisecond.
- At high speed, to keep 1 millisecond, write interval 4, not 1.
- High-speed interrupt with interval 1 is 125 microseconds, 8000 hertz.
- That is a faster rate, not another spelling of 1 millisecond.
- A disk uses bulk. Full speed max packet 64, high speed 512. Low speed cannot do bulk.

### Chapter: Four selection lines

- Commands, status, and configuration use control, on endpoint zero.
- Large correct data uses bulk.
- Small data with a deadline uses interrupt.
- Audio and video that must be on time use isochronous, and accept no retry.

### Recap

- Low speed has no bulk. Full-speed bulk max packet is 64. High speed is 512.
- Full-speed interrupt interval 1 is 1 millisecond.
- High-speed interrupt interval 1 is 125 microseconds.
- The high-speed interval ceiling is 4.096 seconds, not 256 milliseconds.
- High bandwidth means more transactions per microframe, and the interval must be 1.

### Next

- Next episode opens the 8-byte Setup packet on endpoint zero.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Bits 12 and 11 mean 1, 2, or 3 transactions per microframe | USB 2.0 section 9.6.6 and 5.7.4 | High-bandwidth bInterval must be 1 | 已核对 |
| High-speed bInterval 1 is 125 us, and 4 is 1 ms | USB 2.0 section 9.6.6 | 2 to the 3rd times 125 us. Not 256 ms | 已核对 |
| Low-speed interrupt bInterval 10 to 255 frames | Knowledge-tree transfer chapter | Fastest is about 100 hertz | 知识树 |
| Full-speed bulk max packet 64, high speed 512, no low-speed bulk | Knowledge-tree transfer chapter | 1.216 MB/s is the chapter 5 table, not a measurement | 知识树 |
| Full-speed frame has 12000 bit times | USB 2.0 section 11.2.2 | 64-byte bulk overhead of 13 bytes matches Table 5-9 | 已核对 |

## Show notes

- [Four transfer types](../../../../10-树干-USB核心/06-四种传输类型.md)
- [Bandwidth](../../../../10-树干-USB核心/13-总线带宽与调度计算.md)
