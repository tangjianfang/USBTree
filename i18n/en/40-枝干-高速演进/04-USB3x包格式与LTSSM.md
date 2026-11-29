---
title: "USB 3.x packet formats and the LTSSM"
layer: 枝干/高速演进
doc-path: 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
---
# USB 3.x packet formats and the LTSSM

> 🌿 Knowledge-tree location: trunk → branch [High-speed evolution] → leaf
> ⬆️ Siblings: [01-USB3x与SuperSpeed.md](01-USB3x与SuperSpeed.md) · [02-USB4与雷电整合.md](02-USB4与雷电整合.md) · [03-各版本对比速查.md](03-各版本对比速查.md)
> Spec-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

[Leaf 01](01-USB3x与SuperSpeed.md) covered the architectural revolution of 3.x. This leaf drills into the on-wire protocol: the four link-layer packet classes, the field-by-field structure of the 32-byte Header, the precise mechanism of credit flow control and retransmission, the ordered-set family, LFPS signaling parameters, and the state machine that "trains" the whole link, the LTSSM (Link Training and Status State Machine). Field bit layout follows USB 3.2 specification chapters 6/8. Wherever this article does not reproduce the bits one by one, it is marked "see the specification text."

## 1. Link-layer packet classification summary

| Type | Full name | Composition | Responsibility | Subtype examples |
|---|---|---|---|---|
| LMP | Link Management Packet | Link control word only (on the order of 4 B) | The two ends of the link manage themselves; the protocol layer is not involved | Set Link Function, U2 Inactivity Timeout, Port Configuration, and others (see the specification text) |
| TP | Transaction Packet | Link control word + Header (32 B) + CRC-16 | Transaction-layer handshake: flow control, retransmission, halt, notification | ACK / NRDY / ERDY / STALL / PING / PING_RESPONSE / DEV_NOTIFICATION |
| DP | Data Packet | Header (32 B) + Data Packet Payload (DPP) | Carries data; DPP = Data Payload (≤1024 B) + LCRC-32 | — |
| ITP | Isochronous Timestamp Packet | — | The host broadcasts a timestamp periodically; isochronous transfers synchronize time across devices | — |
| VLPEnd | Vendor Low Power End (ordered set) | — | Marks the end of a vendor-defined low-power (VLP) operation; paired with LGO_VLP/VLPS | — |

The fundamental difference from 2.0: there is no longer a token-packet broadcast. Every packet is **routed to a single link partner** (Route String; see [leaf 01 §4.1](01-USB3x与SuperSpeed.md)).

## 2. Header Packet: 32 bytes, field by field

Every TP and DP shares the same 32-byte header structure, distinguished by Type/SubType:

| Field | Width | Value/meaning |
|---|---|---|
| Type | 4 bit | Packet class: LMP / TP / DP / ITP |
| SubType | 4 bit | Subdivision inside the class: ACK/NRDY/ERDY/STALL/PING/DEV_NOTIFICATION and others for a TP |
| Route String | 20 bit | 5 bits × the downstream-port path of at most 4 hub levels. The host fills it when it sends; hubs along the way forward by segment (bit layout is in the specification text) |
| Device Address | 7 bit | Device address (assigned by SET_ADDRESS, the same as 2.0) |
| Direction | 1 bit | IN / OUT direction |
| Endpoint Number | 4 bit | Target endpoint number |
| Reserved | several bits | Reserved bits, set to 0 |
| CRC-16 | 16 bit | Header check; protects the routing/addressing fields (coverage is in the specification text). The link layer discards a packet whose header is in error |

Fields used only by a DP (still inside the 32-byte header):

| Field | Width | Value/meaning |
|---|---|---|
| Data Length | — | Indicates the number of valid bytes in the Data Payload (coding granularity and bit width are in the specification text; the maximum DP payload is 1024 B) |
| Sequence Number | 5 bit | Values 0–31; the DP's sequence number, used by a TP ACK response and the retransmission decision |
| Retry Bit | 1 bit | Set to 1 on a retransmission: if the receiver has already received a DP with the same sequence number, it silently discards it and sends a make-up ACK. The role is similar to the DATA0/DATA1 toggle of 2.0 |

> The exact layout of the fields across 4 DWords (including splits across DWords and reserved bits) is in chapter 8 of the specification text. When analyzing a capture, rely on the analyzer's decode rather than assembling the header by hand, bit by bit.

## 3. TP type table

| SubType | Direction | Meaning | Key fields |
|---|---|---|---|
| ACK | Receiver→sender | "The DP of sequence n has been accepted" + a flow-control report | Seq Number (the acknowledged number), Retry Bit, NumP (number of packets that can be received = credit), PP (Packet Pending), Dir |
| NRDY | Device→host | Not Ready: the endpoint cannot transmit or receive for the moment (the replacement for 2.0 NAK) | Endpoint/direction |
| ERDY | Device→host | Endpoint Ready: after NRDY, the endpoint is ready again | — |
| STALL | Device→host | A permanent endpoint error; software must intervene (the same meaning as 2.0 STALL; see trunk [leaf 11](../10-树干-USB核心/11-错误处理与可靠性.md)) | — |
| PING | Host→device | A lightweight probe: whether the receiver can accept (for example, probe first and send later after returning from a link low-power state) | — |
| PING_RESPONSE | Device→host | The response to PING | — |
| DEV_NOTIFICATION | Device→host | Device Notification (DN): a function-level asynchronous event report | Notification type/data |

The 2.0 → 3.x transaction-semantic migration: NAK → the two-stage NRDY+ERDY ("not now" and "ready" are reported separately), so the host does not have to keep polling.

## 4. Credit-based flow control

The receiver keeps telling, through a TP (the **NumP** field of ACK), "how many more DP buffers I can accept," and the sender transmits from that:

```mermaid
sequenceDiagram
    autonumber
    participant T as Sender (Tx)
    participant R as Receiver (Rx)
    Note over T,R: After the link is up, R advertises the initial credit
    T->>R: DP (Seq=5)
    R->>T: ACK(Seq=5, NumP=n)<br/>credit is replenished with the ACK
    T->>R: DP (Seq=6)
    T->>R: DP (Seq=7)
    Note over T: Credit is insufficient → locally suspended<br/>no wire signal is sent
    R->>T: ACK(Seq=7, NumP=+) credit replenished
    T->>R: DP (Seq=8)
```

| Dimension | USB 2.0 polled flow control | USB 3.x credit flow control |
|---|---|---|
| On-wire overhead when there is no data | Repeated IN tokens + NAK (HS also has the PING optimization; see trunk [leaf 11 §7](../10-树干-USB核心/11-错误处理与可靠性.md)) | **Zero**: no credit means no send; silence is idle |
| Flow-control information | Implied in the result of every transaction | An explicit NumP count, which can be granted in bulk |
| Direction | Half duplex, transaction by transaction | Full duplex, independent in each direction |
| Endpoint not ready | NAK on every poll | One NRDY declares it, one ERDY restores it, and nothing disturbs the bus in between |

Credit is counted by **the number of receive buffers** (not by bytes), the same granularity as 2.0's "retransmit the whole packet."

## 5. Retransmission and LCRC-32

Two layers of mechanism exist side by side. Keep them distinct:

**Protocol-layer DP retransmission (common to Gen1/Gen2)**:
- The tail of every DP's Data Payload carries **LCRC-32**. If the receiver's check fails → it silently discards and sends no ACK;
- The sender waits for ACK and times out → **it resends the same DP with the Retry Bit set to 1**. If the receiver had actually accepted it (only the ACK was lost), it compares the sequence number, discards the resent packet, and ACKs again. The sequence number + the Retry bit together implement "zero loss, zero duplication" (the role comparison with the 2.0 toggle is in trunk [leaf 11 §2/§3](../10-树干-USB核心/11-错误处理与可靠性.md));
- A TP/DP whose header CRC-16 fails is also treated as not received.

**Link-layer Replay (added in Gen2)**:
- Gen2 (128b/132b) requires higher throughput and fewer stalls. The link layer buffers packets it has sent in a **Replay Buffer**, and does batch acknowledgement with **LGOOD_n / LBAD_n** ordered sets: n is a 4-bit link sequence number (0–15). On LBAD_n → the sender **replays the buffered packets as a whole** from the checkpoint, and a link-layer error is no longer raised to the protocol layer packet by packet;
- Gen1 relies on the protocol-layer per-packet retransmission above. The target BER of both generations is 10⁻¹². Gen2 uses Replay to compress error recovery from "a microsecond-scale round trip" into something the link digests internally.

## 6. Ordered-set summary

An ordered set is a "link language" with no Header, made of a specific symbol sequence, used in training/low-power/compensation cases:

| Ordered set | Role |
|---|---|
| TSEQ | Sent at the very start of training: the reference sequence for receiver adaptation/equalization and the initial BER test |
| TS1 | Link training: exchange of rate, lane, and equalization capability (the lead of Polling/Recovery) |
| TS2 | Training confirmation: the far end confirms the configuration; carries flag bits such as Hot Reset / Loopback / Disable |
| EIEOS | Electrical Idle Exit ordered set; during the Gen2 equalization stage it is inserted between TS symbols, so electrical idle can be detected reliably |
| SKPOS (SKP) | Clock compensation: the reference-clock offset between the two ends is absorbed by adding or deleting periodically inserted SKP symbols in the elastic buffer (Gen1 and Gen2 differ in symbol count; see the specification text) |
| FTS | Fast training: when returning from U1/U2 to U0, quickly relock the clock/bit alignment and avoid a full Polling |
| LGOOD_n / LBAD_n | Gen2 link-layer batch acknowledgement / negative acknowledgement (triggers Replay) |
| LGO_U1/U2/U3, LGO_Ping, and others | Link-operation requests: enter the corresponding low-power state, or probe |
| VLPS / LGO_VLP / VLPEnd | Enter/request/end a vendor-defined low-power state |
| RESET (reset-related) | Link-reset signaling (coordinated with the Warm/Hot Reset flow; usage and coding are in the specification text) |
| Sync Header | Strictly speaking not an ordered set: the 2-bit block-type mark in front of every 132-bit Gen2 block (Data block / Control block) |

## 7. LFPS signaling in detail

LFPS (Low Frequency Periodic Signaling) is the "low-frequency handshake language" of link training and wake: a square-wave burst, nominal frequency about 60 MHz (which is "low frequency" relative to a 5/10 Gbps line rate). It does not require the two sides to lock the high-speed PLL first; a local ring oscillator can produce it. Exact min/max parameters are in specification text §6.x. The engineering orders of magnitude:

| Case | Burst shape (order of magnitude) | Description |
|---|---|---|
| Polling.LFPS | About a 1 µs burst + several µs of silence; 4 groups in a row is one generation | After power-up/connection the two sides send to each other, confirming that the far end exists and its basic capability |
| Compliance entry | A special pattern: the burst-frequency/duration combination differs from Polling | After the tester sends it, the DUT enters Compliance Mode (see trunk [leaf 12](../10-树干-USB核心/12-TestMode与调试模式.md)) |
| Reset LFPS (Warm/Hot Reset) | A longer/more numerous specific burst sequence | Port-reset signaling, distinguishing hot reset from warm reset |
| U1/U2 Wake | A short burst (on the order of 1 group) | Fast wake from a low-power state; back to training in microseconds |
| Checkpoint/Recovery-related LFPS | A specific burst combination | An out-of-band hint in the Recovery/checkpoint flow (detail is in the specification text) |

Design philosophy: a **slow, reliable channel** finishes the negotiation of "whether to have a high-speed conversation," avoiding the chicken-and-egg problem (when the high-speed receiver is not trained yet, it cannot understand any high-speed signaling).

## 8. The full LTSSM diagram

```mermaid
stateDiagram-v2
    state "Rx.Detect" as RxD
    state "Polling.LFPS" as PL
    state "Polling.EQ" as PE
    state "Polling.Active" as PA
    state "Polling.Configuration" as PC
    state "Configuration.LANENUM" as CLN
    state "Configuration.Linkwidth" as CLW
    state "Configuration.Polarity" as CLP
    state "Configuration.Equalization" as CLE
    state "U0" as U0
    state "U1" as U1
    state "U2" as U2
    state "U3" as U3
    state "Recovery.Active" as RA
    state "Recovery.Configuration" as RC
    state "Loopback" as LB
    state "Compliance" as CMP
    state "Hot Reset" as HR

    [*] --> RxD: Power-up / connect
    RxD --> PL: Far-end termination detected
    PL --> PE: Mutual LFPS succeeded
    PE --> PA: TSEQ/TS1 adaptation passed
    PA --> PC: TS1 exchange
    PC --> CLN: TS2 confirmation
    CLN --> CLW: Lane numbers agree
    CLW --> CLP: Width determined
    CLP --> CLE: Polarity inversion determined
    CLE --> U0: Equalization complete, link active
    U0 --> U1: LGO_U1
    U1 --> U0: LFPS wake (FTS)
    U0 --> U2: LGO_U2
    U2 --> U0: LFPS wake
    U0 --> U3: Suspend
    U3 --> RA: Wake LFPS
    U0 --> RA: Error / temperature-drift retrain
    RA --> RC: TS1/TS2 exchange
    RC --> U0: Confirmation complete
    RC --> HR: TS2 carries the HotReset flag
    PA --> LB: TS1 carries the Loopback bit
    PA --> CMP: Compliance-entry LFPS pattern received
```

One sentence of responsibility for each state:

| State | Responsibility |
|---|---|
| Rx.Detect | During silence, detect the far-end Rx termination impedance and decide that a connection exists |
| Polling.LFPS | Low-frequency handshake: is the far end there? |
| Polling.EQ | Exchange TSEQ: initial equalization adaptation |
| Polling.Active | Exchange TS1: capability negotiation (rate/lane/equalization) |
| Polling.Configuration | Exchange TS2: confirm the training parameters |
| Configuration.LANENUM | Multi-lane number placement (lane 0..n seated) |
| Configuration.Linkwidth | Negotiate link width (which lanes take part) |
| Configuration.Polarity | Detect/invert RX polarity (routing can avoid a crossover) |
| Configuration.Equalization | Final confirmation of equalization parameters (Gen2 does Preset and coefficient negotiation here or after) |
| U0 | Normal operation (L0), where packet exchange happens |
| U1 / U2 | Link low-power standby (shallow/deep); a fast return by FTS or LFPS |
| U3 | Suspend; wake goes through LFPS + Recovery |
| Recovery.Active / Recovery.Configuration | Fast retrain (error recovery, wake, re-equalization); TS1/TS2 exchanged again |
| Loopback | Loopback test state (BER) |
| Compliance | Compliance-pattern transmit state (electrical test) |
| Hot Reset | The port-reset path implemented by the HotReset flag in TS2 inside Recovery.Configuration |

## 9. Where Gen1 and Gen2 differ

| Dimension | Gen1 (5G) | Gen2 (10G) |
|---|---|---|
| Line coding | 8b/10b (80% efficiency) | 128b/132b (≈97.7%, 2-bit Sync Header / block) |
| Equalization | Basic adaptation during training | A full EQ flow: Preset and coefficient negotiation, the RX LEQ (Link Equalization) process, Lane Margining verification |
| Link-layer error correction | Protocol-layer per-packet retransmission (Seq+Retry) | Replay stacked on top of that (LGOOD/LBAD batch acknowledgement + whole-segment replay) |
| TSEQ/TS1/TS2 | Made of 8b/10b symbols | Made of 128b/132b blocks; EIEOS intervenes more often |
| SKP | SKP symbol pairs | BM SKP (the symbol count differs in block mode) |
| CTLE/DFE requirement | Lower | Significantly higher (the channel-loss budget is tighter at 10G) |

## 10. Power-state U0–U3 transition table

| State | Entry condition | Exit condition | Exit latency (order of magnitude) |
|---|---|---|---|
| U0 | Training complete / Recovery complete | — | — |
| U1 | Either link partner sends LGO_U1; the link keeps its configuration | A short LFPS burst from the far end + FTS fast retrain | Sub-microsecond–microsecond order of magnitude |
| U2 | LGO_U2; more transceiver circuits are turned off | LFPS wake + retrain | Tens of microseconds |
| U3 | System suspend (coordinated with device-level suspend; see trunk [leaf 10](../10-树干-USB核心/10-电源管理与挂起唤醒.md)) | The host starts a wake LFPS → Recovery | Milliseconds (including retrain) |

In the SuperSpeed Device Capability of the BOS descriptor, the device reports its own U1/U2 exit latency (U1DeviceExitLat / U2DeviceExitLat), so the host can trade off power against responsiveness. Coordination of link low power and device-function suspend (such as a PING probe) is in the specification text. The core payoff of U1/U2 is idle time in the middle of disk use, and the gaps between keyboard and mouse strokes — recovery in a fraction of a second without leaving training, avoiding the tens-of-microseconds cost of a full Polling and the visible "it dropped off the bus" feeling.

## Related nodes

- Upstream: [01-USB3x与SuperSpeed.md](01-USB3x与SuperSpeed.md) (architecture and physical layer)
- Sibling: [02-USB4与雷电整合.md](02-USB4与雷电整合.md) (how a USB3 tunnel is encapsulated by USB4) · [03-各版本对比速查.md](03-各版本对比速查.md) · [05-USB4深入-路由隧道与配置.md](05-USB4深入-路由隧道与配置.md)
- Trunk: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md) (comparison with 2.0 tokens/handshakes) · [../10-树干-USB核心/11-错误处理与可靠性.md](../10-树干-USB核心/11-错误处理与可靠性.md) (the evolution from toggle to Seq+Retry) · [../10-树干-USB核心/12-TestMode与调试模式.md](../10-树干-USB核心/12-TestMode与调试模式.md) (Compliance Mode in detail)
- Neighboring branch: [../70-枝干-调试测试与安全/03-USB-IF合规认证.md](../70-枝干-调试测试与安全/03-USB-IF合规认证.md)
