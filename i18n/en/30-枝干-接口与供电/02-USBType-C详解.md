---
title: "USB Type-C in detail"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/02-USBType-C详解.md
---
# USB Type-C in detail

> 🌿 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Back: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md) ｜ Sibling: [01-接口形态演进.md](01-接口形态演进.md) ｜ [04-USBPD协议.md](04-USBPD协议.md)

Type-C (USB Type-C Cable and Connector Specification, USB-IF) is a 24-pin, reversible, symmetric connector. Its core innovation is not "more pins." It is the **CC pin system**: orientation detection, connection detection, power advertisement, and PD communication are all carried by two CC wires. This leaf takes apart the pins, the resistor encoding, the roles, and the connection state machine.

## 1. Full 24-pin table

The receptacle has two rows, A and B, of 12 pins each:

| Pin | Signal | Pin | Signal |
| --- | --- | --- | --- |
| A1 | GND | B1 | GND |
| A2 | TX1+ | B2 | RX1+ |
| A3 | TX1− | B3 | RX1− |
| A4 | VBUS | B4 | VBUS |
| A5 | CC1 | B5 | CC2 |
| A6 | D+ | B6 | D+ |
| A7 | D− | B7 | D− |
| A8 | SBU1 | B8 | SBU2 |
| A9 | VBUS | B9 | VBUS |
| A10 | RX2+ | B10 | TX2+ |
| A11 | RX2− | B11 | TX2− |
| A12 | GND | B12 | GND |

Key points:

- **VBUS ×4 / GND ×4**: raise current capacity and lower voltage drop, supporting 3 A and 5 A (the PD EPR era) power.
- **2 TX pairs + 2 RX pairs**: 4 high-speed lanes, shared by USB 3.x/USB4/Alt Mode (see leaf 05).
- **D+/D−**: the USB 2.0 differential pair, always wired straight through in either orientation.
- **CC1/CC2**: control and negotiation, the subject of this leaf.
- **SBU1/SBU2**: low-speed sideband signals. In Alt Mode they are often DisplayPort AUX. In audio-accessory mode they are the microphone.

## 2. How the reversible plug works

Inside the cable there is **only one physical path**: one TX pair, one RX pair, one CC wire straight through (through the chip when an E-marker is present), D+/D−, and SBU. The two receptacle rows A/B are exact mirrors. Depending on plug orientation, the plug contacts mate with receptacle row A or row B:

1. The Source places an Rp pull-up on each of CC1 and CC2;
2. Inside the plug, **only one CC wire is pulled down through Rd** to the device; the other goes to GND or to the cable chip;
3. Whichever CC the Source sees an Rd divider on tells it the cable orientation and that a connection exists;
4. The data path switches with it: orientation A uses the TX1/RX2 pairs, orientation B uses the TX2/RX1 pairs (switched by a MUX before or after PD or link training).

Orientation is **adapted at protocol level**. The user does not have to notice it.

## 3. The four functions of the CC pins

| Function | Mechanism |
| --- | --- |
| Orientation Detection | Whichever CC sees the Rd divider → decide upright or flipped |
| Attach Detection | Rp and Rd form a divider loop → both sides confirm the connection, then decide to supply VBUS |
| Power Advertisement | The Source uses the Rp value to advertise the current tier the Sink may draw at 5 V |
| PD communication carrier | After connection, CC becomes a BMC half-duplex link and carries every USB PD message (see leaf 04) |

## 4. The resistor-encoding system

Type-C uses a **pull-up/pull-down resistor combination** to finish a low-cost advertisement of "who supplies power, and how much" before power negotiation happens.

### 4.1 Source-side pull-up Rp

| Power tier (current the Sink may draw at 5 V) | Rp to 3.3 V | Rp to 5.0 V | Current-source scheme |
| --- | --- | --- | --- |
| Default USB current (500 mA on a 2.0 port / 900 mA on a 3.0 port) | 56 kΩ | 36 kΩ | 80 µA |
| 1.5 A | 22 kΩ | 12 kΩ | 180 µA |
| 3.0 A | 10 kΩ | 4.7 kΩ | 330 µA |

### 4.2 Device-side pull-down Rd

**Rd = 5.1 kΩ (±10%)** to ground. A device (Sink/peripheral) places one Rd on each CC. The Source uses that to detect connection and orientation.

### 4.3 CC in the cable, and Ra

- **Passive cable**: the CC wire goes straight through (one in, one out) and connects no resistor;
- **Cable with an E-marker** (5 A, USB4 40 Gbps, Thunderbolt, and so on): the chip in the cable clamps **one end** of CC through **Ra ≈ 1 kΩ** (specification range about 800 Ω–1.2 kΩ), telling the Source "this is a cable with a chip; please supply me with VCONN";
- The Source then supplies **VCONN** on that CC and talks to the cable chip on the **SOP'** channel (read the current tier and rate capability; see leaf 05).

> Memory anchor: Rp is on the "power supplier," Rd is on the "power consumer," Ra is on the "cable chip." The voltage windows of the three are strictly separated. A wrong fit (for example, Rp used by mistake on the device side) burns the port or refuses the connection.

## 5. Three role states and the cable role

| Role | English | Behavior |
| --- | --- | --- |
| Downstream port | DFP (Downstream Facing Port) | Power supplier (Source) + host side, equivalent to a traditional host |
| Upstream port | UFP (Upstream Facing Port) | Power consumer (Sink) + device side, equivalent to a traditional peripheral |
| Dual-role port | DRP (Dual-Role Port) | After power-up it alternates between DFP and UFP on a period until the far end settles the role; phones and laptops generally use this |
| Powered cable | Powered Cable | A cable chip with an E-marker, powered by VCONN; it is not a data endpoint |

The specification gives a range for the DRP toggle period and duty cycle (tDRP is on the order of 50–100 ms; see the Type-C specification for the exact value). When two DRPs connect, random jitter avoids deadlock.

## 6. Connection state machine overview

The Type-C state machine (Connection State Machine) is split into state sets such as Source/Sink/Audio Accessory (removed starting with R2.5; see the note in section 9)/Debug Accessory. The core skeleton is:

```mermaid
stateDiagram-v2
    [*] --> Unattached_SRC: Source powers up
    [*] --> Unattached_SNK: Sink powers up
    Unattached_SRC --> Attached_SRC: Rd detected (CC debounce)
    Unattached_SNK --> Attached_SNK: Rp divider detected
    Attached_SRC --> Unattached_SRC: VBUS disconnect / unplug
    Attached_SNK --> Unattached_SNK: VBUS gone
    Unattached_SRC --> AudioAccessory_SRC: Ra detected on both CC pins
    Unattached_SRC --> DebugAccessory_SRC: Rd detected on both CC pins
    Attached_SRC --> PoweredCableAttached_SRC: Ra first, then Rd (E-marker cable)
```

Key debounce parameter: tCCDebounce is about 100–200 ms (connection confirm). See the specification for the exact value. An E-marker cable connection has one extra VCONN-assignment substate.

## 7. Current-determination timing

```mermaid
sequenceDiagram
    autonumber
    participant S as Source (power supplier)
    participant C as Cable (may have an E-marker)
    participant D as Sink (power consumer)
    S->>C: Rp pull-ups on CC1/CC2
    C->>S: The orientation-side CC connects through the cable to Rd
    S->>S: Detect the Rd divider → debounce (≈100–200 ms)
    S->>D: VBUS powered at 5 V
    Note over D: Sink reads the CC voltage and infers the Rp tier<br/>(default / 1.5 A / 3.0 A)
    D->>D: Decide the current it may draw from the tier
    opt Need >3 A or voltage negotiation
        D->>S: BMC on CC: PD message (Request)
        S->>D: Accept → PS_RDY, switch voltage/current
    end
```

Key point: **when PD is not running, the Sink "reads" the Rp tier by measuring the voltage on its own CC**. That is why the same device shows "slow charge/fast charge" on different chargers. Current above 3 A must go through PD negotiation, and it needs a 5 A cable (E-marker).

## 8. The declaration that rate and connector are decoupled

**A C port ≠ USB 3.x+**. Type-C specifies only the form and the CC mechanism. The rate depends on:

1. Whether the cable contains SuperSpeed pairs (a charge cable may have only the 2.0 pair, or even no data pair);
2. Whether the chips at both ends support the corresponding rate;
3. The cable generation in the E-marker (a USB4 40 Gbps cable must carry a marker).

Engineering consequence: a full-featured cable, a charge cable, and a Thunderbolt cable have exactly the same physical outline. Acceptance has to be measured (see the buying guide and checklist on leaf 05).

## 9. Audio Accessory mode

> ⚠️ Specification-version note (evolve #6): analog audio accessory mode was **deprecated and removed in Type-C R2.5 (2026-03)** (to mitigate liquid corrosion, the AudioAccessory state was deleted from the Source state machine and replaced by liquid detection/mitigation; see [09 Type-C at spec level](09-TypeC规范级-状态机与CC时序.md)). The table below describes the mechanism of R2.1 and earlier. Old devices and old firmware still in the field still behave this way.

An Analog Audio Accessory lets a headset or adapter reuse Type-C pins:

| Pin | Reused signal |
| --- | --- |
| CC1 / CC2 | Each has Ra (dual Ra is the trigger signature) |
| D+ | Right channel (or left channel, per the specification mapping) |
| D− | Left channel (or right channel) |
| SBU1 | Microphone |
| SBU2 | Analog ground AGND |

When the Source detects **Ra on both CC pins**, it enters the Audio Accessory state: it does not supply the main VBUS, and it switches D+/D−/SBU to the audio codec. That connection is not a USB data connection (USB 2.0 communication is unavailable).

## 10. Debug Accessory mode in brief

When the Source detects **Rd on both CC pins**, it enters Debug Accessory mode: data pins may be remapped as a debug channel (typically SBU1/SBU2 carry UART/JTAG, for platform-level debug, such as a board-level debug port on a phone or tablet). This mode is for developers. It does not carry normal USB traffic.

## Related nodes

- Trunk: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md)
- Trunk: [../10-树干-USB核心/02-体系架构与分层模型.md](../10-树干-USB核心/02-体系架构与分层模型.md) (DFP/UFP and bus topology)
- Sibling: [01-接口形态演进.md](01-接口形态演进.md)
- Sibling: [04-USBPD协议.md](04-USBPD协议.md) (the PD protocol on CC)
- Sibling: [05-AlternateMode与E-marker.md](05-AlternateMode与E-marker.md) (SOP' / cable chip)
- Neighboring branch: [../40-枝干-高速演进/03-各版本对比速查.md](../40-枝干-高速演进/03-各版本对比速查.md)
