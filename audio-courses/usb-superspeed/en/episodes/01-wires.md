---
id: 01-wires
module: hs-usb3
title: Episode 1. SuperSpeed wires and encoding
cover: Wires
sources:
  - 40-枝干-高速演进/01-USB3x与SuperSpeed.md
---
# Episode 1. SuperSpeed wires and encoding

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB 3.x and the LTSSM. This is episode one.
- The advanced course stopped at the test modes on D+ and D−.
- SuperSpeed did not replace those two wires. It added a transmit pair and a receive pair.

### You will learn

- A USB 3.2 host carries a SuperSpeed bus and a USB 2.0 bus at the same time.
- At the physical layer, transmit and receive are separate and can run at once.
- Gen 1 signals at 5 Gbps. After 8b/10b, the raw throughput is 500 MB/s.
- Gen 2 signals at 10 Gbps. After 128b/132b, the raw throughput is about 1.2 GB/s.
- Dual-lane doubles that bandwidth. The x1 and x2 in the names are the lane count.

### Chapter: Two buses side by side

```diagram
caption: D+、D− 仍在。超速是旁边另一对收、另一对发
caption_en: D+ and D- remain. SuperSpeed adds a separate transmit pair and a receive pair.
mermaid: |
  flowchart TB
  Host["USB 3.2 host"]:::host
  Usb2["USB 2.0 bus"]:::note
  Ess["Enhanced SuperSpeed"]:::hw
  Host --> Usb2
  Host --> Ess
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- Section 3.1: a USB 3.2 host has both an Enhanced SuperSpeed interface and a USB 2.0 interface.
- They are parallel buses, and both can be active at the same time.
- A peripheral that wants backward compatibility has to implement both.
- So a SuperSpeed device in a USB 2.0-only port can still show up as high-, full-, or low-speed.
- Reset, chirp, and suspend on D+ and D− are not repealed by this chapter.
- If the SuperSpeed link fails, the port can fall back to USB 2.0. That is the Disabled state,
- which we cover two episodes from now.
- An analyzer clipped only on D+ and D− sees enumeration, but no SuperSpeed packets.
- To see SuperSpeed, the probe must sit on the transmit and receive pairs.

### Chapter: Transmit and receive go their own way

- Chapter 3 describes the link layer: the physical layer has separate transmit and receive links.
- So one port can transmit and receive at the same time.
- Section 4.3.1.1 calls this dual-simplex.
- USB 2.0 shares one pair, and question and answer take turns on it.
- SuperSpeed does not wait for one packet's handshake before sending the next.
- On one SuperSpeed bus, at most one IN transaction is in progress at a time.
- That is the limit in section 4.4. The OUT direction can have several outstanding.
- An endpoint answers in the order packets arrived. Across endpoints, the device picks the order.
- So ACKs interleaved with data in a capture are two directions overlapping, not a confused host.

### Chapter: Rate names and coding overhead

- Table 3-1: Gen 1 is 5.0 Gbps, Gen 2 is 10 Gbps.
- Section 4.4.11 writes out the throughput after coding.
- Gen 1 single-lane uses 8b/10b. Of every 10 bits at 5 Gbps, only 8 are data.
- The raw throughput is 500 MB/s.
- After flow control, framing, and protocol, the useful bandwidth to the app is 450 MB/s or less.
- Gen 1 dual-lane doubles that useful bandwidth.
- Gen 2 single-lane uses 128b/132b. The raw throughput is about 1.2 GB/s.
- At best, about 1.1 GB/s or less reaches the application.
- Gen 2 dual-lane doubles that again.
- The spec says "approximately". This script does not turn 1.2 into a more precise bit rate.
- Names: Gen 1x1 is Gen 1 single-lane. Gen 2x2 is Gen 2 dual-lane.
- Figure 3-2 calls the Gen 1 architecture SuperSpeed,
- and the Gen 2 architecture SuperSpeedPlus.
- Together they are called Enhanced SuperSpeed.
- Casual "USB 3" talk cannot tell those three layers apart.

### Chapter: Wires and power are two separate things

- Section 3.1.2: the power budget on a SuperSpeed bus is higher than on USB 2.0.
- Single-lane and dual-lane have to be considered separately too.
- We skip the milliamp figures here. The power album covers them by descriptor and port type.
- The extra power levels on Type-C are not in the USB 3.2 spec,
- but in the Type-C and PD specs.
- Link power saving is another matter: U1, U2, and U3.
- They pause the SuperSpeed link. They do not rerun the suspend timers on D+ and D−.
- Episode three places those three states inside the state machine.

### Recap

- SuperSpeed and USB 2.0 are two parallel buses, and D+ and D− are still there.
- Transmit and receive are separate, and can run at the same time.
- 5 Gbps after 8b/10b is 500 MB/s.
- 10 Gbps after 128b/132b is about 1.2 GB/s.
- Dual-lane doubles both. Useful numbers are lower: 450 MB/s and about 1.1 GB/s in the spec.
- For power milliamps and U states, this episode only points to their chapters.

### Next

- Next episode is about packets.
- A packet starts with a 16-byte header: 12 bytes of information, a 2-byte CRC-16,
- and a 2-byte link control word.
- Framing symbols are not counted in those 16 bytes.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| The host has both Enhanced SuperSpeed and USB 2.0 interfaces, active at the same time | USB 3.2 section 3.1 | Backward-compatible peripherals need both | 已核对 |
| Physical-layer transmit and receive are separate; a port can send and receive at once | Section 3 link description; section 4.3.1.1 | Dual-simplex. No need to wait for a handshake | 已核对 |
| At most one IN transaction at a time on one SuperSpeed bus | Section 4.4 | OUT can have several outstanding | 已核对 |
| Gen 1 is 5.0 Gbps, Gen 2 is 10 Gbps | Table 3-1 | Gen 1 architecture is SuperSpeed, Gen 2 is SuperSpeedPlus | 已核对 |
| Gen 1x1 raw 500 MB/s, useful about 450 MB/s or less | Section 4.4.11 | 8b/10b. x2 doubles it | 已核对 |
| Gen 2x1 raw about 1.2 GB/s, useful about 1.1 GB/s or less | Same | 128b/132b. The spec says approximately | 已核对 |
| Calling the 16-byte header 32 bytes | Conflicts with section 4.3.1.2 | Not spoken | 待核实 |

## Show notes

- [USB 3.x and SuperSpeed](../../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)

500 MB/s is the raw throughput after 8b/10b, not the 5 Gbps on the wire. The script keeps both numbers so you do not memorize only one.
