---
id: 02-packets
module: hs-usb3
title: Episode 2. Packets, credit, and replay
cover: Packets
sources:
  - 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
  - 40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md
---
# Episode 2. Packets, credit, and replay

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- The wires exist. How is a packet acknowledged?
- This episode is the link's ack and replay, not the whole packet poster.

### You will learn

- A received packet gets an acknowledgement.
- A bad packet asks for a replay.
- Credit limits how far ahead the sender may run.

### Chapter: Ack and replay

```diagram
caption: 链路先确认包，出错再请求重发
caption_en: The link acknowledges a packet, or asks for it again.
mermaid: |
  flowchart TB
  Hp["Header packet"]:::host
  Good["LGOOD"]:::state
  Bad["LBAD"]:::error
  Retry["Replay"]:::device
  Hp --> Good
  Hp --> Bad
  Bad --> Retry
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- LGOOD means the link accepted the packet.
- LBAD means this one is wrong. Send it again.
- The replay unit is a link packet, not a USB 2.0 three-packet transaction.
- The lesson writes both commands for SuperSpeed and SuperSpeedPlus.
- How far the sequence number counts differs by generation.
- This episode does not collapse that width into one number.

### Chapter: Credit

- The sender cannot run ahead without limit.
- Credit says whether the other side still has buffer.
- When credit is gone, stop, and wait for it to return.
- This is not the same mechanism as a USB 2.0 NAK.
- NAK is a transaction handshake. Credit is link buffer.

### Recap

- LGOOD acknowledges. LBAD asks for a replay.
- The unit of replay is a link packet.
- Credit is about buffer that has not been freed.

### Next

- Next walks the link from the handshake to U0, then into sleep.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| LGOOD acknowledges. LBAD asks for replay | Knowledge-tree packet and timer chapter | Both generations. Sequence width differs | 知识树 |
| Replay unit is a header packet | Same chapter | Not a USB 2.0 three-packet transaction | 知识树 |
| Credit limits unacknowledged packets | Knowledge-tree USB 3.x | Not the same layer as NAK | 知识树 |
| Sequence width differs by generation | Knowledge-tree packet chapter | Not spoken as a single width | 知识树 |
| Later millisecond rows of table 7-12 | Timing appendix parse note | Left out of the recording. The PDF extract has been mis-aligned | 待核实 |

## Show notes

- [Packets and LTSSM](../../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [Normative packet timers](../../../../40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md)
