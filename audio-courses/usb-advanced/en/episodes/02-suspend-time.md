---
id: 02-suspend-time
module: core-timing
title: Episode 2. Suspend and resume limits
cover: Suspend
sources:
  - 90-附录/03-时序参数全表.md
  - 10-树干-USB核心/10-电源管理与挂起唤醒.md
---
# Episode 2. Suspend and resume limits

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- Suspend was named in the last album.
- This episode puts the milliseconds back on the table.

### You will learn

- A frame and a microframe have a tolerance, not only a typical value.
- Three different 10 millisecond limits are not one number.
- Resume K, the first frame, and remote wake each have a bound.

### Chapter: How long a frame is

- A full-speed frame is typically 1.000 milliseconds.
- The allowed range is 0.9995 to 1.0005 milliseconds.
- The section is USB 2.0 7.1.12.
- A high-speed microframe is typically 125.0 microseconds.
- The range is 124.9375 to 125.0625 microseconds. Same section.
- A hub also has a full-speed frame-timer tracking range.
- That range is not the frame interval.
- This episode does not call 12000 the number of bits in a frame.

### Chapter: Two milliseconds of suspend

```diagram
caption: 空闲进入挂起，恢复用一段 K，然后再等帧
caption_en: Idle becomes suspend. Resume is a K, then the frame returns.
mermaid: |
  flowchart TB
  Idle["Idle"]:::hw
  Sus["Suspend"]:::state
  K["Resume K"]:::host
  Sof["Frame returns"]:::note
  Idle --> Sus --> K --> Sof
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- Idle longer than 3.0 milliseconds starts suspend. Section 7.1.7.6.
- Suspend current only, within 10 milliseconds. Same section.
- That 10 milliseconds is not the software-must-wait limit after reset.
- Recovery after resume also has a 10 millisecond minimum, TRSMRCY, section 7.1.7.7.
- Reset has another 10 milliseconds, TRSTRCY, section 7.1.7.5.
- Three limits of 10 milliseconds. Ask which one before you use the number.

### Chapter: Resume and remote wake

- Downstream resume K is at least 20 milliseconds. TDRSMDN, section 7.1.7.7.
- The first start-of-frame is due within 3 milliseconds. Same section.
- Before remote wake, the bus must have been idle at least 5 milliseconds. TWTRSM.
- The device drives K for 1 to 15 milliseconds. TDRSMUP.
- The hub reflects or replays that resume within 1 millisecond. TURSM.
- An intermediate hub drives resume upstream for 1 to 15 milliseconds as well.
- The power page said about 10 milliseconds until the device can talk.
- The table's communication limit is the first frame, within 3 milliseconds.
- The about-10 sentence is not spoken.

### Recap

- Frame 1 millisecond. Microframe 125 microseconds. Both in 7.1.12.
- Suspend starts past 3.0 milliseconds and is in effect within 10.
- Resume K is at least 20 milliseconds. The frame returns within 3.
- Remote wake waits 5 milliseconds, then drives K for 1 to 15.

### Next

- Next is the transaction timeout, in bit times, and the gap between packets.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Frame 1.000 ms, range 0.9995 to 1.0005 | USB 2.0 section 7.1.12 | Microframe 125.0 us, range 124.9375 to 125.0625 | 已核对 |
| Idle past 3.0 ms, fully suspended within 10 ms | USB 2.0 section 7.1.7.6 | Not TRSMRCY and not TRSTRCY | 已核对 |
| TRSMRCY and TRSTRCY are different 10 ms limits | USB 2.0 section 7.1.7.7 and 7.1.7.5 | Ask which 10 ms | 已核对 |
| Resume K at least 20 ms. First SOF within 3 ms | USB 2.0 section 7.1.7.7 | TDRSMDN | 已核对 |
| Remote wake idle at least 5 ms, device K 1 to 15 ms | USB 2.0 section 7.1.7.7 | Hub reflect within 1 ms. The about-10 talk time is not spoken | 已核对 |

## Show notes

- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
- [Suspend](../../../../10-树干-USB核心/10-电源管理与挂起唤醒.md)
