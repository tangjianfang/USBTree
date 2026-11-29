---
title: "USB 3.x and SuperSpeed"
layer: 枝干/高速演进
doc-path: 40-枝干-高速演进/01-USB3x与SuperSpeed.md
---
# USB 3.x and SuperSpeed

> 🌿 Knowledge-tree location: trunk → branch [High-speed evolution] → leaf
> ⬆️ Back: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md) ｜ Sibling: [02-USB4与雷电整合.md](02-USB4与雷电整合.md) ｜ [03-各版本对比速查.md](03-各版本对比速查.md)

USB 3.0 (2008) is not "a faster 2.0." It is an architectural revolution: an independent SuperSpeed bus, full-duplex dual differential pairs, credit-based flow control, and packet routing straight to the target port. The polled transactions of 2.0 were replaced as a whole. This leaf takes it apart as physical layer → link layer → protocol layer → power/hub.

## 1. The architectural revolution: a topology with two buses side by side

```mermaid
flowchart TB
    subgraph 主机["Host"]
        XHC["xHCI host controller"] --> SSROOT["SS root hub<br/>SSTX/SSRX"]
        XHC --> HSROOT["2.0 root hub<br/>D+/D-"]
    end
    SSROOT --> SHUB["3.x hub SS logic"]
    HSROOT --> HHUB["3.x hub 2.0 logic"]
    SHUB --> SSDEV["SS device"]
    HHUB --> HSDEV["2.0/compatible device"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class XHC,SSROOT,HSROOT host
    class SHUB,HHUB hw
    class SSDEV,HSDEV device
```

- Each 3.x single-lane port (Standard-A/B, Micro-B, and so on) physically has **3 differential pairs**: SSTX±, SSRX± (two unidirectional SuperSpeed differential pairs, full duplex; USB 3.2 §6.2.2 "two unidirectional differential pairs") + D+/D− (USB 2.0, half duplex). Type-C is dual-lane, with up to 4 SS pairs (TX1/RX1/TX2/RX2);
- The two buses are **electrically independent and protocol-independent**: an SS transaction never travels on D+/D−, and a 2.0 transaction never travels on an SS pair;
- Which bus a device attaches to is decided by its own capability and the connection path (see the clarification subsection of [03-各版本对比速查.md](03-各版本对比速查.md));
- Inside, a 3.x hub is actually two sets of logic back to back, "one 2.0 hub + one 3.x hub" (see section 6).

## 2. Physical layer

### 2.1 Encoding and effective bandwidth

| Generation | Marketing rate | Line coding | Effective data rate | Description |
| --- | --- | --- | --- | --- |
| Gen 1 (USB 3.0/3.1 Gen1/3.2 Gen1x1) | 5 Gbps | **8b/10b** | 4 Gbps (80%) | Every 10 bits carry 8 bits of data |
| Gen 2 (USB 3.1 Gen2/3.2 Gen2x1) | 10 Gbps | **128b/132b** | about 9.7 Gbps (≈97.7%) | Overhead drops to about 2.3%, at the cost of a stronger equalization requirement |

Both generations use **scrambling**: a linear-feedback shift register scrambles the data stream, flattening the spectrum and guaranteeing the 0/1 transition density that clock recovery needs. Gen 2 adds receiver equalization (EQ, FSF/BT adjustment parameters) and training.

### 2.2 Full duplex

2.0 is half duplex: at one moment only the host or the device can transmit. The SS bus **transmits and receives at the same time on independent TX and RX pairs**, removing half the latency of the token-handshake round trip, and also laying the base for flow control.

## 3. Link layer

### 3.1 Link training and the state machine (LTSSM)

The LTSSM (Link Training and Status State Machine) establishes the link at power-up/recovery. The simplified skeleton:

```mermaid
stateDiagram-v2
    [*] --> Rx_Detect: Detect the far-end termination
    Rx_Detect --> Polling: Device detected
    Polling --> Polling_LFPS: Exchange the LFPS handshake
    Polling_LFPS --> Configuration: TS1/TS2 negotiate rate and equalization
    Configuration --> U0: Link ready
    U0 --> U1: Low-power standby (fast wake)
    U1 --> U0: LFPS wake
    U0 --> U2: Deeper standby
    U0 --> Recovery: CRC error / retrain
    Recovery --> U0
    U0 --> U3: Suspend
    U3 --> Recovery: Wake
    U0 --> HotReset: Port reset
```

Training uses **TS1/TS2 ordered sets** as its language: the two sides send TS1 to each other, the far end confirms with TS2, they exchange rate capability and equalization parameters, and then they enter L0 (U0).

### 3.2 Ordered sets

| Ordered set | Role |
| --- | --- |
| TSEQ | Sequence/equalization reference at the start of training |
| TS1 / TS2 | Link training and configuration (rate, equalization, power-capability negotiation) |
| LFPS | Low-frequency periodic signaling (Polling handshake, U1/U2/U3 wake, Reset); it does not depend on the high-speed clock |
| Skip (SOS) | Compensates elastic-buffer drift caused by the clock difference between the two ends; inserted periodically |

There are also LGO*/LGOOD*/LBAD, IDL, EIEOS, and others for link confirmation and Gen2 equalization. See the specification.

### 3.3 LCRC and retransmission

- Every link-level packet carries **CRC-32 (LCRC)**. If the receiver's check fails, it discards the packet and recovery is by **timeout + retransmission**;
- The sender keeps a sequence number for every Data Packet. The receiver answers with a link packet of the ACK/NRDY/STALL class;
- The difference from 2.0: 2.0's handshake is at the protocol layer (every transaction has a token + a handshake). 3.x sinks reliability down to **link-layer point-to-point**, and protocol-layer transactions are greatly simplified.

### 3.4 Credit-based flow control

| Dimension | USB 2.0 | USB 3.x |
| --- | --- | --- |
| Mechanism | The host polls the device endpoint (IN token); if the device has no data it returns NAK | The receiver advertises buffer **credits** in advance; the sender sends a packet only when credit is sufficient |
| Overhead when there is no data | Repeated poll + NAK, occupying bandwidth and round-trip latency | Zero overhead: no credit means no send, and the bus is left for usable traffic |
| Direction | Half-duplex polled, one way | Full-duplex, independent credit in each direction |

This is one root of the large improvement in 3.x small-packet/low-latency performance (such as a UVC camera or a network adapter).

## 4. Protocol layer

### 4.1 Route String: from broadcast to unicast

A 2.0 packet is **broadcast by the hub to every downstream port**. A 3.x packet header carries a Route String: each time it passes a hub, that hub fills the downstream port number into the corresponding 5-bit field, and hubs along the way **forward it exactly to a single port**. Bus utilization and isolation improve a great deal, and it also means that in an SS link "a sniffer hung on a port in the middle" cannot see anyone else's traffic.

### 4.2 Packet structure

| Packet | Structure | Role |
| --- | --- | --- |
| Data Packet (DP) | Link Control Word (2 B) + Header (16 B) + Data Payload (≤1024 B) + CRC-32 (4 B) | Data payload |
| Transaction Packet (TP) | Link Control + Header + CRC-32 | ACK/NRDY/STALL, flow-control response |
| Link Management Packet (LMP) | 4 B | Management between the two ends of the link (such as setting a link function) |
| ITP | Timestamp broadcast packet | The host broadcasts periodically; isochronous-transfer timestamp synchronization |

**Bandwidth payoff**: at 2.0 high speed the maximum per transaction is 1024 B, and it is sliced by microframe scheduling. A 3.x packet is 1024 B, the link is full duplex, and there is no polling. Together with bursting, most of the Gen1 4 Gbps effective bandwidth can be filled (measured references are on leaf 03).

## 5. Link power states and LFPS

| State | Name | Wake method/latency |
| --- | --- | --- |
| U0 | Normal operation | — |
| U1 | Shallow standby (the link is kept; part of the transceiver is off) | Fast LFPS exit, microsecond order of magnitude |
| U2 | Deep standby (more circuits off) | LFPS exit, a bit slower |
| U3 | Suspend (equivalent to device-level suspend; see the trunk power leaf) | The host starts the wake; LFPS + recovery sequence |

Polling.LFPS is the low-frequency signal of the initial connection handshake (a burst train on the order of tens of MHz). It does not require the two sides to lock the high-speed clock first. The Recovery state is used for a fast retrain starting from U0 (such as temperature drift or error recovery). Together with device-level suspend in the trunk [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md), this makes the complete 3.x low-power system.

## 6. The hub change: two cores in one shell

A 3.x hub implements **both 2.0 hub logic and 3.x hub logic** inside:

- Every downstream port exposes both D+/D− and SSTX/SSRX;
- A 2.0 device is served by the 2.0 logic (data travels on D+/D−, and the rate is aggregated upstream through the hub first);
- An SS device is served by the 3.x logic;
- Result: **the same physical port can have a 2.0 device and a 3.x device plugged downstream at the same time without either being slowed** — 2.0 cannot do this (under a 2.0 hub every device shares 480 Mbps).

## 7. USB 3.2: dual lane (Gen 2x2)

| Generation | Lanes | Rate |
| --- | --- | --- |
| Gen 1x1 | 1 lane × 5 Gbps (8b/10b) | 5 Gbps |
| Gen 2x1 | 1 lane × 10 Gbps (128b/132b) | 10 Gbps |
| Gen 2x2 | **2 lanes × 10 Gbps** | 20 Gbps |

- **Gen 2x2 exists only on the Type-C connector** (it needs 2 TX pairs + 2 RX pairs; Type-A/B do not have the pairs available);
- Dual lane needs **pairing and synchronization**: the two lanes scramble/train independently, and the link layer aggregates them. During training, **Lane Margining at Receiver** measures the timing/voltage margin of each lane and decides the equalization parameters;
- When a Gen 2x2 device interoperates with a Gen 2x1 host, it automatically falls back to a single lane at 10 Gbps.

## 8. The physical implementation of backward compatibility

- **Same connector, different pairs**: 3.0 A/B/Micro-B add SS pairs beyond the 2.0 pins. A 2.0 device inserted into a 3.0 port connects only the 4 pins and enumerates as usual;
- A 2.0 host + a 3.0 device: the device falls back to running at HS (the SS pairs float);
- A 3.0 cable must have all 9/10 pins conducting, and the SS pairs must be impedance-controlled, so "a 3.0 cable costs more." A common fault of a poor 3.0 cable is a miswired SS pair (SSTX/SSRX crossed wrongly); see [../30-枝干-接口与供电/01-接口形态演进.md](../30-枝干-接口与供电/01-接口形态演进.md);
- In the Type-C era, all of those pairs are mirrored into the 24 pins, but the architecture of two buses side by side does not change, until USB4 replaces it with a router topology (see leaf 02).

## Related nodes

- Trunk: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md)
- Trunk: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md) (comparison with 2.0 transactions)
- Trunk: [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md) (U3 and device suspend)
- Sibling: [02-USB4与雷电整合.md](02-USB4与雷电整合.md) (the source of the USB3 tunnel)
- Sibling: [03-各版本对比速查.md](03-各版本对比速查.md)
- Neighboring branch: [../30-枝干-接口与供电/01-接口形态演进.md](../30-枝干-接口与供电/01-接口形态演进.md) (the 9-pin connector)
