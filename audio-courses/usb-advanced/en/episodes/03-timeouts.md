---
id: 03-timeouts
module: core-timing
title: Episode 3. Timeouts and inter-packet gaps
cover: Timeouts
sources:
  - 90-附录/03-时序参数全表.md
  - 10-树干-USB核心/11-错误处理与可靠性.md
---
# Episode 3. Timeouts and inter-packet gaps

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- A missing reply is a timeout.
- This episode separates full speed from high speed, in bit times.

### You will learn

- Full-speed and low-speed timeout is a dozen bit times, not eight hundred.
- High speed has a floor, before which you must not time out, and a ceiling.
- SYNC and end of packet change with speed.
- Two high-speed gaps are not the same error.

### Chapter: Timeout

```diagram
caption: 主机发出包以后，要在规定的位时间内等到回答
caption_en: After the host sends, the reply has to arrive inside the timeout.
mermaid: |
  flowchart TB
  Tx["Host sends"]:::host
  Wait["Wait for reply"]:::state
  Ok["Reply in time"]:::device
  Bad["Timeout"]:::error
  Tx --> Wait
  Wait --> Ok
  Wait --> Bad
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
```

- At full speed and low speed, 16 to 18 bit times with no reply is a timeout.
- The section is USB 2.0 7.1.19.1.
- High speed must not time out before 736 high-speed bit times.
- By 816 high-speed bit times, it must have timed out. Section 7.1.19.2.
- 816 is a high-speed bit time. Do not apply it to full speed or low speed.
- One error page wrote 816 next to full speed. That sentence is not spoken.
- A NAK is not a timeout. NAK is ordinary flow control.

### Chapter: SYNC and end of packet

- Full-speed and low-speed SYNC is 8 bits. High speed is 32. Section 8.2.
- Full-speed end of packet is 2 bit times of SE0, then 1 of J. Section 7.1.7.4.1.
- Low speed is 1 bit time of SE0, then 1 of J, in low-speed bit times.
- High-speed end of packet is 8 bits. The table points at Table 5-3 and Table 5-10.
- Those lengths are packet edges, not the timeout.

### Chapter: Between two packets

- Back-to-back high-speed packets in one direction wait at least 88 bit times.
- The name is THSIPDSD. Section 7.1.18.2, Table 7-13.
- A reply from a device or the root port waits at most 192 high-speed bit times.
- The name is THSRSPIPD1. Same section, same table.
- One gap is how long you must leave when you send again.
- The other is how long the other side may take to answer.

### Recap

- Full speed and low speed: 16 to 18 bit times.
- High speed: not before 736, and by 816.
- SYNC is 8 or 32. Same-direction gap at least 88. A reply at most 192.

### Next

- The last episode is test mode, and its five selectors.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Full-speed and low-speed timeout 16 to 18 bit times | USB 2.0 section 7.1.19.1 | Not 816 | 已核对 |
| High speed must not time out before 736 bit times | USB 2.0 section 7.1.19.2 | Must time out by 816 high-speed bit times | 已核对 |
| 816 next to full speed | Error-page sentence that mixed the speeds | Not spoken | 待核实 |
| SYNC 8 bits at full and low speed, 32 at high speed | USB 2.0 section 8.2 | EOP lengths are packet edges, not the timeout | 已核对 |
| Same-direction gap at least 88. Reply at most 192 | USB 2.0 section 7.1.18.2, Table 7-13 | THSIPDSD and THSRSPIPD1 | 已核对 |

## Show notes

- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
- [Errors](../../../../10-树干-USB核心/11-错误处理与可靠性.md)
