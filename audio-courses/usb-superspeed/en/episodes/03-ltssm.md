---
id: 03-ltssm
module: hs-usb3
title: Episode 3. LTSSM from Polling to U0
cover: LTSSM
sources:
  - 40-枝干-高速演进/01-USB3x与SuperSpeed.md
  - 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
  - 90-附录/03-时序参数全表.md
---
# Episode 3. LTSSM from Polling to U0

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- Once packets can be acknowledged, the link still has states.
- This episode goes from the handshake to U0, then three sleeps.

### You will learn

- The first handshake is a low-frequency pulse. It does not need the high-speed clock.
- U0 is the state that carries data.
- U1, U2, and U3 are deeper sleep.

### Chapter: Handshake first

```diagram
caption: 先用低频脉冲握手，再进 U0，睡眠靠 U1 到 U3
caption_en: Low-frequency pulses handshake first. U0 is the link. U1 to U3 are the sleep states.
mermaid: |
  flowchart TB
  Lfps["Polling.LFPS"]:::hw
  U0["U0"]:::state
  U1["U1"]:::note
  U2["U2"]:::note
  U3["U3 suspend"]:::device
  Lfps --> U0
  U0 --> U1
  U0 --> U2
  U0 --> U3
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Polling.LFPS is a burst of low-frequency pulses.
- The two sides do not need the high-speed clock locked yet.
- The burst width, tBurst, is 0.6 to 1.4 microseconds.
- The repeat, tRepeat, is 6 to 14 microseconds.
- The source is Table 6-30.
- After the handshake comes training, then U0.

### Chapter: Four U states

- U0 is the link at work.
- U1 is a light sleep, and it wakes quickly.
- U2 sleeps deeper.
- U3 is suspend, the link-level match for device suspend.
- Leaving these states still uses LFPS.
- Two older timer names do not appear in the spec text the appendix searched.
- Those two timeouts are left out of the recording.

### Recap

- LFPS first, then U0.
- The pulse is 0.6 to 1.4 microseconds. The repeat is 6 to 14.
- U3 is the suspend.

### Next

- The SuperSpeed album ends here.
- USB4 tunnels are not in these three episodes.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Polling.LFPS tBurst 0.6 to 1.4 us | USB 3.2 Table 6-30 | Typical 1.0 us | 已核对 |
| Polling.LFPS tRepeat 6 to 14 us | USB 3.2 Table 6-30 | Typical 10 us | 已核对 |
| U0 works. U1, U2, and U3 sleep | Knowledge-tree USB 3.x | U3 matches device suspend | 知识树 |
| Leaving sleep still uses LFPS | Same chapter | It does not require the high-speed clock to be locked first | 知识树 |
| tNoCommonMode and tNoRxTermination | The timing appendix did not find these names in the spec text | Left out of the recording | 待核实 |

## Show notes

- [SuperSpeed](../../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
- [Packets and LTSSM](../../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
