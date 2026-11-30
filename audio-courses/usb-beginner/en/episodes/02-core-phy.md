---
id: 02-core-phy
module: core-phy
title: Episode 2. Wires, pull-ups, and NRZI
cover: Wires
sources:
  - 10-树干-USB核心/03-物理层与电气特性.md
  - 10-树干-USB核心/04-信号编码与比特流.md
---

# Episode 2. Wires, pull-ups, and NRZI

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode is the wires, the pull-up that announces speed, and NRZI.

### You will learn

- Which wire is power, and which pair is data.
- Why a zero flips the level, and a run of ones must be broken.
- How long the host waits after attach before it may reset.

### Chapter: Four wires

```diagram
caption: USB 2.0 电缆里，数据只靠一对差分线
caption_en: In a USB 2.0 cable, data uses one differential pair.
mermaid: |
  flowchart TB
  V["VBUS"]:::hw
  Dm["D-"]:::hw
  Dp["D+"]:::hw
  G["GND"]:::hw
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- In a USB 2.0 cable, data uses one pair.
- VBUS supplies the device.
- At the source, the lesson's range is 4.75 to 5.25 volts.
- At the device, the worst case in the lesson can fall to 4.4 volts.
- D- and D+ are the differential pair.
- The lesson states 90 ohms, plus or minus 15 percent. It does not invent a section number.
- Ground is the return path.
- Mini and Micro add an ID pin for OTG. That pin is not data.
- The suggested full-speed cable is about 5 meters. Low speed is about 3 meters.
- That is a recommendation, not a formula that fails at one extra meter.
- A charge-only cable has no D+ and D-. The host sees nothing.

### Chapter: The pull-up announces speed

- The host pulls both data lines down.
- The lesson states that pulldown as 15 kilohms.
- A full-speed device pulls D+ up, inside itself, with 1.5 kilohms.
- A low-speed device pulls D- up with 1.5 kilohms.
- Chirp, after reset, is how a device asks for 480 megabits.

### Chapter: Wait at least 100 milliseconds

- After attach, the host waits out the debounce.
- The name in the spec is TATTDB.
- It is USB 2.0 section 7.1.7.3, Figure 7-29.
- The minimum is 100 milliseconds. Shorter than that is not the spec interval.
- Reset is both data lines low, for at least 10 milliseconds.
- Both lines low is called SE0.

### Chapter: Levels, J, and K

- The lesson writes full-speed and low-speed single-ended swing as the 0 to 3.3 volt range.
- The differential receiver must recognize at least 200 millivolts.
- The single-ended thresholds sit between 0.8 volts and 2.0 volts.
- Full-speed edges are about 4 to 20 nanoseconds. Low speed is about 75 to 300.
- The four states you will hear are J, K, SE0, and illegal SE1.
- SE0 is both lines low. SE1 is both lines high. The spec treats SE1 as illegal.
- The same differential one is called J at full speed and K at low speed.

### Chapter: NRZI

- USB 2.0 data has no separate clock wire.
- A data zero flips the line between J and K.
- A data one holds the level.
- A long run of ones gives the receiver no edges, and its clock drifts.
- From USB 3 onward the encodings are 8b/10b or 128b/132b.
- Stuffing, sync, and end of packet in this episode are still USB 2.0 NRZI.

### Chapter: Bit stuffing

- After six ones in a row, a zero is inserted, whatever the next data bit was.
- That forces an edge at least about every seven bit times.
- The inserted zero is not data. The receiver deletes it.
- The count starts at the last one of the sync field.
- The sections are USB 2.0 7.1.9 and 8.3.5.
- The end of packet is not stuffed.
- If the CRC ends in six ones, the stuffed zero sits between the CRC and end of packet.
- Seven ones in a row inside a packet is a bit-stuffing error.
- The receiver drops that packet and does not answer.

### Chapter: Sync

- Full speed and low speed use an 8-bit sync field.
- The waveform is K J K J K J K K. The bits are 00000001.
- High speed uses 32 bits: fifteen KJ pairs, then KK.
- The lesson states that 32-bit length. The longer sync is for locking at 480 megabits.

### Chapter: End of packet, reset, suspend, wake

- Full-speed and low-speed end of packet is SE0 for two bit times, then one bit time of J.
- High speed does not use that SE0. It ends the packet with a deliberate NRZI error.
- Do not describe the high-speed end of packet as two bits of SE0.
- Reset is SE0 for at least 10 milliseconds.
- Suspend is idle for at least 3 milliseconds. Full-speed idle is its own J.
- Wake is the K state for at least 20 milliseconds, then a low-speed end of packet.
- The physical-layer lesson states 2.5 milliamps after suspend.
- It does not cite a spec section for that current, so this episode does not invent one.
- USB 3 unit load and suspend current are a different set of numbers.

### Chapter: High speed is negotiated

- After the reset SE0, a high-speed device sends Chirp K.
- That K lasts 1 to 7 milliseconds. The name is TUCH.
- Each host chirp bit is 40 to 60 microseconds. The name is TDCHBIT.
- Both ranges are USB 2.0 Table 7-5. The knowledge base corrected older chirp numbers.
- The device then switches to the high-speed transceiver and removes the 1.5 kilohm pull-up.
- Traffic continues at 480 megabits per second. Termination becomes about 45 ohms.
- The lesson states full-speed device tolerance as plus or minus 0.25 percent.
- High speed is plus or minus 500 ppm. A plain RC oscillator often misses the full-speed window.

### Chapter: From plug-in to the first packet

- Debounce is at least 100 milliseconds. Before that, attach is not stable.
- Then the host drives SE0 for at least 10 milliseconds. That is reset.
- A device that wants high speed sends Chirp K for 1 to 7 milliseconds after reset.
- Every six ones are broken by a stuff bit.
- The end of packet is not part of that count.

### Recap

- TATTDB is at least 100 milliseconds, and only then reset.
- Reset is SE0 for at least 10 milliseconds.
- NRZI: a zero flips, a one holds. After six ones, insert a zero.
- Stuffing runs from the last one of sync through the CRC. The end of packet is not stuffed.
- Seven ones inside a packet is an error. Drop the packet and do not answer.
- Suspend is idle for at least 3 milliseconds. Wake is K for at least 20 milliseconds.

### Next

- Next is the 8-bit PID: four type bits and four inverted bits.
- Then tokens, data, handshake, and how DATA0 and DATA1 prevent duplicates.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| TATTDB minimum 100 ms | USB 2.0 section 7.1.7.3, Figure 7-29 | Debounce before reset | 已核对 |
| Reset is SE0 for at least 10 ms | USB 2.0 reset timing in the same chapter family | Spoken with the debounce, not as a firmware deadline | 已核对 |
| Bit stuffing from the last 1 of SYNC | USB 2.0 section 7.1.9 and 8.3.5 | EOP is not stuffed. Seven ones is an error | 已核对 |
| Chirp K 1 to 7 ms, host chirp 40 to 60 us | USB 2.0 Table 7-5 | Older chirp numbers were corrected in the knowledge base | 已核对 |
| Suspend idle at least 3 ms, resume K at least 20 ms | Knowledge-tree physical layer | 2.5 mA suspend current is the lesson's figure, no section spoken | 知识树 |
| Source 4.75 to 5.25 V, 90 ohm pair | Knowledge-tree electrical chapter | Spoken as the lesson, without an invented section | 知识树 |

## Show notes

- [Physical layer](../../../../10-树干-USB核心/03-物理层与电气特性.md)
- [Encoding](../../../../10-树干-USB核心/04-信号编码与比特流.md)
