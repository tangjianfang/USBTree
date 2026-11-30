---
id: 01-reset-chirp
module: core-timing
title: Episode 1. Reset and chirp, from the table
cover: Reset
sources:
  - 90-附录/03-时序参数全表.md
  - 10-树干-USB核心/12-TestMode与调试模式.md
---
# Episode 1. Reset and chirp, from the table

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This album reads the timing table.
- This episode is how wide a reset is, and the chirp window.

### You will learn

- A downstream reset and a root-port reset do not share one minimum.
- The device detects reset on a much shorter SE0.
- Chirp K has a window. Longer is not better.
- With no alternating K and J, the device stays at full speed.

### Chapter: How wide

```diagram
caption: 复位之后，高速设备用 Chirp 告诉主机自己能上高速
caption_en: After reset, a high-speed device chirps so the host can move it up.
mermaid: |
  flowchart TB
  Se["SE0 reset"]:::hw
  K["Device chirp K"]:::device
  Hj["Host chirp"]:::host
  Hs["High speed"]:::state
  Se --> K --> Hj --> Hs
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- A hub downstream reset is at least 10 milliseconds. The name is TDRST.
- The section is USB 2.0 7.1.7.5.
- A root-port reset is wider. The minimum is 50 milliseconds. The name is TDRSTR.
- A root port may reset in pieces. The gap between pieces is under 3 milliseconds.
- That gap is TRHRSI. Each piece of SE0 is still at least 10 milliseconds.
- The device detects reset from upstream SE0 of at least 2.5 microseconds.
- The name is TDETRST. Do not merge it with the host's 10 milliseconds.

### Chapter: The handshake window

- From full speed, the high-speed handshake window is 2.5 microseconds to 3.0 milliseconds.
- The name is TWTRSTFS, still section 7.1.7.5.
- A device already at high speed falls back in a window of 3.0 to 3.125 milliseconds.
- After the fallback, it samples the bus for 100 to 875 microseconds.
- These are windows in the procedure, not a vague wait.

### Chapter: The chirp

- Device chirp K lasts 1.0 to 7.0 milliseconds.
- The hub ignores a glitch shorter than 2.5 microseconds.
- The hub starts its K and J reply within 100 microseconds.
- Each chirp bit is 40 to 60 microseconds.
- The sequence stops 100 to 500 microseconds before reset ends.
- After enough alternation, the device moves to high speed within 500 microseconds.
- If 1.0 to 2.5 milliseconds pass with no KJKJKJ, it stays at full speed.
- Only the bounds in the timing table are spoken. Older corrected numbers are not.

### Recap

- Downstream reset at least 10 milliseconds. Root port at least 50.
- Device chirp K is 1 to 7 milliseconds. Each bit is 40 to 60 microseconds.
- No alternating sequence, and it falls back inside 1.0 to 2.5 milliseconds.

### Next

- Next matches suspend and resume to the same table.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Downstream reset TDRST at least 10 ms | USB 2.0 section 7.1.7.5 | Each piece of a split root reset is still at least 10 ms | 已核对 |
| Root-port reset TDRSTR at least 50 ms | USB 2.0 section 7.1.7.5 | Gap between pieces, TRHRSI, under 3 ms | 已核对 |
| Device detects reset at 2.5 us, TDETRST | USB 2.0 section 7.1.7.5 | Not the host's 10 ms | 已核对 |
| Chirp K 1.0 to 7.0 ms, each bit 40 to 60 us | USB 2.0 section 7.1.7.5 | Hub starts the reply within 100 us | 已核对 |
| No KJKJKJ within 1.0 to 2.5 ms means stay at full speed | USB 2.0 section 7.1.7.5 | Older chirp numbers are not spoken | 已核对 |

## Show notes

- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
- [Test mode](../../../../10-树干-USB核心/12-TestMode与调试模式.md)
