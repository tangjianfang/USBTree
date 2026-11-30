# Episode 1. SuperSpeed wires and encoding

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

This album is USB 3.x and the link state machine, three episodes.

This one is the extra wires, and two encodings.

## You will learn

SuperSpeed adds two pairs. It does not speed up D+ and D-.

5 gigabits uses 8b/10b.

10 gigabits uses 128b/132b.

## Chapter: The old pair stays

USB 2.0 D+ and D- are still there.

SuperSpeed adds two unidirectional pairs. The USB 2.0 pair stays.

```mermaid
flowchart TB
Dp["D+ and D-"]:::hw
Tx["SSTX"]:::host
Rx["SSRX"]:::device
Link["SuperSpeed link"]:::state
Dp --> Link
Tx --> Link
Rx --> Link
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

SuperSpeed adds SSTX and SSRX.

Each pair is one direction.

The link is full duplex.

Lose the SuperSpeed pairs, and the device can fall back to USB 2.0.

## Chapter: Rate and encoding

Generation 1 line rate is 5 gigabits per second.

The encoding is 8b/10b.

The lesson puts the payload near 4 gigabits per second.

Generation 2 line rate is 10 gigabits per second.

The encoding changes to 128b/132b.

Two lanes of 10 gigabits is 20. That needs Type-C.

A box that says 3.2 may be any of those three.

Read the rate, not only the version.

## Recap

The old pair stays. Two new pairs are unidirectional.

5 goes with 8b/10b. 10 goes with 128b/132b.

20 is two lanes, and it needs Type-C.

## Next

Next is how the link acknowledges a packet, and how it asks for a replay.
