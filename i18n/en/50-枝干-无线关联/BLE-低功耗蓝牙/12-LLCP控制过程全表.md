---
title: "LLCP Control Procedures (LL Control PDUs and Procedures)"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/12-LLCP控制过程全表.md
---
# LLCP Control Procedures (LL Control PDUs and Procedures)

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [12 LLCP control procedures]
> ⬆️ Parent: [02 Link layer and physical layer](02-链路层与物理层.md)
> 📎 Specification basis: Bluetooth Core 6.0 (2024-08-27) Vol 6 Part B §2.4.2 (PDU definitions), §4.6 (FeatureSet), §5.1–5.5 (control procedures / timeouts / collisions). The local cache is in [../../80-参考资料/README.md](../../80-参考资料/README.md)

---

An LL Control PDU (LLCP) is the "out-of-band management frame" of a BLE connection: a data-channel PDU with LLID=11, payload a 1-byte Opcode plus fixed-length CtrData. It manages everything about the link itself — parameters, the channel map, encryption, PHY, DLE, CIS, power control, ranging. This page is the "appendix" full version of the short LLCP table in section 6 of [02 Link layer and physical layer](02-链路层与物理层.md).

## 1. The full LL Control PDU table (Opcode 0x00–0x4A)

Rows 0x00–0x3C below are taken one by one from Core 6.0 Vol 6 Part B Table 2.22; 0x3D–0x4A were added after Core 6.0 and are taken from the same table in Core 7.0 (bit-level CtrData layout is in the subsections of §2.4.2; this page gives only "direction + one sentence of use"). Direction column: C = initiated by the Central only, P = initiated by the Peripheral only, both = either side may initiate.

| Opcode | Name | Direction | One sentence of use |
|---|---|---|---|
| 0x00 | LL_CONNECTION_UPDATE_IND | C→P | Immediately update connInterval/Latency/SupervisionTimeout (with an Instant; see §3.1) |
| 0x01 | LL_CHANNEL_MAP_IND | C→P | Immediately update the data channel map (AFH removes bad channels; with an Instant) |
| 0x02 | LL_TERMINATE_IND | both | Drop the link, carrying a reason code (a drop may be initiated at any time; highest priority) |
| 0x03 | LL_ENC_REQ | C→P | First step of starting encryption: carries Rand+EDIV (the Host-side key index) plus SKD_C and IV_C |
| 0x04 | LL_ENC_RSP | P→C | Returns SKD_P and IV_P; the two sides assemble the session-key seed |
| 0x05 | LL_START_ENC_REQ | P→C (no CtrData) | The Peripheral has computed the session key, sends this packet in the clear, and prepares to receive ciphertext |
| 0x06 | LL_START_ENC_RSP | both (no CtrData) | The last two steps of the ciphertext three-way handshake, once each way; encryption takes effect when it completes |
| 0x07 | LL_UNKNOWN_RSP | both | Reply when the peer does not recognize the Opcode; UnknownType = the Opcode received |
| 0x08 | LL_FEATURE_REQ | C→P | The Central-side FeatureSet bitmap (see §5, the feature bitmap) |
| 0x09 | LL_FEATURE_RSP | P→C | The Peripheral-side FeatureSet bitmap |
| 0x0A | LL_PAUSE_ENC_REQ | C→P (no CtrData) | Pause encryption (first stage of changing the LTK without dropping the link) |
| 0x0B | LL_PAUSE_ENC_RSP | P→C (no CtrData) | Confirm the pause; the Start-encryption flow then runs again automatically |
| 0x0C | LL_VERSION_IND | both | Version exchange: Version/Company_Identifier/Subversion (values in Assigned Numbers) |
| 0x0D | LL_REJECT_IND | both | Reject a request (the old form, 1-byte ErrorCode) |
| 0x0E | LL_PERIPHERAL_FEATURE_REQ | P→C | Feature exchange initiated by the Peripheral (a 4.2+ feature bit) |
| 0x0F | LL_CONNECTION_PARAM_REQ | both | 4.1+ parameter negotiation: Interval_Min/Max, Latency, Timeout, preferred periodicity, anchor-offset table |
| 0x10 | LL_CONNECTION_PARAM_RSP | both | Reply to the negotiation window (does not contain the final parameters; the Central issues those with 0x00) |
| 0x11 | LL_REJECT_EXT_IND | both | Extended reject: RejectOpcode + ErrorCode (can reject one Opcode precisely) |
| 0x12 | LL_PING_REQ | both | Empty-packet keepalive: verify the MIC check path on the encrypted link (corresponds to HCI LE Ping) |
| 0x13 | LL_PING_RSP | both | PING reply (no CtrData) |
| 0x14 | LL_LENGTH_REQ | both | DLE negotiation: MaxTx/RxOctets + MaxTx/RxTime (see §3.4) |
| 0x15 | LL_LENGTH_RSP | both | DLE negotiation reply, carrying the values this side actually adopts |
| 0x16 | LL_PHY_REQ | both | PHY preference declaration: TX_PHYS/RX_PHYS bitmap (1M/2M/Coded) |
| 0x17 | LL_PHY_RSP | P→C | The Peripheral's PHY-preference reply when the Central initiated |
| 0x18 | LL_PHY_UPDATE_IND | C→P | The decided result PHY_C_TO_P / PHY_P_TO_C + Instant; takes effect at the Instant |
| 0x19 | LL_MIN_USED_CHANNELS_IND | P→C | The Peripheral declares that at least N channels must be available (a regulatory/implementation constraint) |
| 0x1A | LL_CTE_REQ | both | Ask the peer to return a packet with a CTE (for direction finding; see [13 Direction finding and channel sounding](13-测向与信道探测.md)) |
| 0x1B | LL_CTE_RSP | both | The reply packet carrying a Constant Tone Extension |
| 0x1C | LL_PERIODIC_SYNC_IND | C→P | PAST: push periodic-advertising sync information (SyncInfo) straight to the connected peer |
| 0x1D | LL_CLOCK_ACCURACY_REQ | both | Query the peer's sleep-clock accuracy SCA (corresponds to HCI LE Request Peer SCA) |
| 0x1E | LL_CLOCK_ACCURACY_RSP | both | Report this side's SCA; the anchor window can be tightened or relaxed from it |
| 0x1F | LL_CIS_REQ |
> 🔍 Adversarial spot-check (evolve #44): the CIS group 0x1F/0x20/0x21/0x22 and the 6.0 additions 0x23–0x26 (POWER_CONTROL/SUBRATE) are confirmed against the Core 6.0 extracted text.
 C→P | Establish a CIS: CIG/CIS IDs, ISO interval, BN/FT/NSE, PHY, time window |
| 0x20 | LL_CIS_RSP | P→C | Accept (return the tightened time window) or then reject with 0x11 |
| 0x21 | LL_CIS_IND | C→P | Final ruling on the CIS anchor time + CIG/CIS_Sync_Delay; the stream is created on receipt |
| 0x22 | LL_CIS_TERMINATE_IND | both | Tear down one CIS (CIS_ID + Instance_ID + reason) |
| 0x23 | LL_POWER_CONTROL_REQ | both | 5.2+ power control: ask the peer to adjust transmit power toward a target RSSI |
| 0x24 | LL_POWER_CONTROL_RSP | both | Report the RSSI/Gain/power step after the adjustment |
| 0x25 | LL_POWER_CHANGE_IND | both | Actively announce a change in this side's transmit power (Apptype/Phy/Tx Power) |
| 0x26 | LL_SUBRATE_REQ | both | 5.3+ connection subrating: thin out transmit and receive by a multiple (save power) |
| 0x27 | LL_SUBRATE_IND | C→P | The subrating decision |
| 0x28 | LL_CHANNEL_REPORTING_IND | both | 6.0: enable or disable the peer's channel-classification reports, and the trigger parameters |
| 0x29 | LL_CHANNEL_STATUS_IND | both | 6.0: report measured channel-quality status (works with AFH) |
| 0x2A | LL_PERIODIC_SYNC_WR_IND | C→P | PAST write variant (the writer is not the receiver; pick one of this and 0x1C) |
| 0x2B | LL_FEATURE_EXT_REQ | both | Ask to read the peer's extended FeatureSet from page 1 upward (used when bit63 is set) |
| 0x2C | LL_FEATURE_EXT_RSP | both | Return the extended FeatureSet of the requested page |
| 0x2D | LL_CS_SEC_RSP | both | CS security-start reply (CS role-exchange confirmation; see [13 Direction finding and channel sounding](13-测向与信道探测.md)) |
| 0x2E | LL_CS_CAPABILITIES_REQ | both | Exchange CS capabilities (supported modes / sequence length / antenna count, and so on) |
| 0x2F | LL_CS_CAPABILITIES_RSP | both | CS capability reply |
| 0x30 | LL_CS_CONFIG_REQ | both | Write one CS configuration (mode combination, channel selection, sequence type, and so on) |
| 0x31 | LL_CS_CONFIG_RSP | both | CS configuration confirmation |
| 0x32 | LL_CS_REQ | both | Start one CS procedure (including start and end parameters) |
| 0x33 | LL_CS_RSP | both | Confirmation that the CS procedure starts |
| 0x34 | LL_CS_IND | C→P | Carries the CS-procedure anchor Instant; execution starts at the Instant |
| 0x35 | LL_CS_TERMINATE_REQ | both | Request termination of the CS procedure |
| 0x36 | LL_CS_FAE_REQ | both | Ask the peer to report the FFO excitation-error table (frequency-calibration data) |
| 0x37 | LL_CS_FAE_RSP | both | FAE-table reply |
| 0x38 | LL_CS_CHANNEL_MAP_IND | both | Update the CS-specific channel map (72 CS channels, independent of the data channel map) |
| 0x39 | LL_CS_SEC_REQ | both | CS security-start request (a role challenge against relay attacks) |
| 0x3A | LL_CS_TERMINATE_RSP | both | CS termination confirmation |
| 0x3B | LL_FRAME_SPACE_REQ | both | 6.0: negotiate a shorter or longer inter-frame space (replacing the default 150 µs; see [14 RF physical-layer parameters](14-RF物理层参数全表.md)) |
| 0x3C | LL_FRAME_SPACE_RSP | both | Inter-frame-space negotiation reply |
| 0x3D | LL_OTA_UTP_IND | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x3E | LL_CONNECTION_RATE_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x3F | LL_CONNECTION_RATE_IND | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x40 | LL_ENC_ECDH_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x41 | LL_ENC_ECDH_RSP | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x42 | LL_HDT_CONFIG_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x43 | LL_HDT_CONFIG_RSP | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x44 | LL_HDT_LQF_REPORTING_IND | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x45 | LL_CIG_CONFIG_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x46 | LL_CIG_CONFIG_RSP | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x47 | LL_CIG_CONFIG_REMOVE_IND | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x48 | LL_CIS_PERIPHERAL_UPDATE_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x49 | LL_CIS_UPDATE_REQ | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0x4A | LL_CIS_UPDATE_RSP | see the specification | Defined in the Core 7.0 table (absent from 6.0) |
| 0xF0–0xFB | Reserved | — | Left for specification development (specification development purposes) |
| the rest | Reserved | — | An unsupported Opcode must be answered with LL_UNKNOWN_RSP |

> Note: PDF layout of the large tables in Vol 6 Part B is occasionally misaligned. The Opcode↔name mapping above was checked section by section. Individual CtrData byte-level layouts are not expanded in this page; the bit level is in Core 6.0 Vol 6 Part B §2.4.2.

## 2. Rules common to procedures

```mermaid
flowchart TB
    A["Host issues an HCI command"] --> B["LL starts a procedure<br/>start the T_PRT timer"]
    B --> C["REQ PDU"]
    C --> D["RSP PDU"]
    D --> E(["Instant required?"])
    E -->|"yes"| F["Wait until connEventCount<br/>== Instant, then take effect"]
    E -->|"no"| G["Take effect immediately"]
    F --> H["Procedure complete<br/>stop T_PRT"]
    G --> H
    D -->|"rejected"| I["LL_REJECT_EXT_IND<br/>report the error code to the Host"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class A,B,C,D,F,G,H,I state
    class E decision
```

- **One at a time**: each device may initiate only one LL control procedure per connection at a time (except ACL Termination); it may, however, initiate its own procedure while "responding to the peer's procedure".
- **Response timeout**: when a procedure starts, the **T_PRT (Procedure Response Timeout) timer** starts, and every queued LLCP resets it; **40 seconds is treated as link loss**, the Connection state is left, and the Host is notified (§5.2). Note that Connection Update and Channel Map Update **have no** timeout rule (the Instant covers them).
- **Instant (the moment it takes effect)**: connEventCount is compared mod 65536; when the Central picks an Instant it should reserve at least 6 connection events (so the peer can still hear it after subrating/latency).
- **If you do not recognize it, say so**: an unsupported or illegal LLCP is answered with LL_UNKNOWN_RSP; an out-of-range parameter may be clamped to the nearest legal value and the procedure continued, or rejected with LL_REJECT_IND / LL_REJECT_EXT_IND.

## 3. Timing of the main procedures

### 3.1 Connection-parameter update (Connection Update / parameter-request negotiation)

The newer specification (4.1+) prefers "negotiation": either side sends LL_CONNECTION_PARAM_REQ (an Interval_Min/Max window, Latency, Timeout, preferred periodicity, and 6 anchor offsets Offset0–5), and the peer's LL_CONNECTION_PARAM_RSP narrows the window; in the end the **Central still sends LL_CONNECTION_UPDATE_IND** (WinSize, WinOffset, Interval, Latency, Timeout, Instant) and that decides it. If the Peripheral does not support the negotiation feature, it can only report to the Host over L2CAP CoC signaling, and the Central's Host triggers 0x00.

When it takes effect: starting from the connection event before the Instant, both sides must "show up on time"; at the Instant, connInterval switches from OLD to NEW, and the supervision timer is reset at the Instant. If peripheral latency grows, the anchor is also moved inside the same Instant (WinSize/WinOffset describe the window of the first new anchor).

### 3.2 The full encryption-setup flow (Encryption Start; the LTK starts in SMP)

Prerequisite: pairing/bonding has already produced an LTK on the Host side (the flow is in [06 SMP security and pairing](06-SMP安全与配对.md)). After the LL receives LE_Enable_Encryption from the Host:

```mermaid
sequenceDiagram
    autonumber
    participant C as Central LL
    participant P as Peripheral LL
    Note over C: The LL generates random SKD_C (64 bit) / IV_C (32 bit)<br/>and stops sending ordinary data packets
    C->>P: LL_ENC_REQ (Rand, EDIV, SKD_C, IV_C)
    Note over P: The Host recalls the LTK (look up the key store by Rand+EDIV)<br/>and generates SKD_P (64 bit) / IV_P (32 bit)
    P->>C: LL_ENC_RSP (SKD_P, IV_P)
    Note over C,P: Both sides assemble SKD=SKD_P||SKD_C, IV=IV_P||IV_C<br/>session key SK = e(LTK, SKD) (AES-128)
    P->>C: LL_START_ENC_REQ (sent in the clear; switch to receiving ciphertext)
    C->>P: LL_START_ENC_RSP (sent as ciphertext)
    P->>C: LL_START_ENC_RSP (sent as ciphertext)
    Note over C,P: The three-way handshake is done, the link is encrypted, and both sides notify the Host
```

Failure branches: the peer does not support encryption → LL_REJECT_IND (0x1A Unsupported Remote Feature); the Host has no LTK → reject code PIN or Key Missing (0x06). Any "unexpected" data PDU received during the handshake drops the link immediately, reason code Connection Terminated Due to MIC Failure (0x3D) — a hard rule against replay and injection.

**Changing the key without dropping the link (Encryption Pause)**: when switching to a new LTK, the Central first sends LL_PAUSE_ENC_REQ/RSP to freeze encryption (plaintext data is forbidden during that time), then automatically reruns the Start flow above. The authenticatedPayloadTO timer of LE Ping (default 30 s) keeps running during the pause.

### 3.3 PHY update (PHY Update)

Central initiates: LL_PHY_REQ → LL_PHY_RSP → the Central decides and sends LL_PHY_UPDATE_IND (PHY_C_TO_P, PHY_P_TO_C, Instant). Peripheral initiates: LL_PHY_REQ → the Central sends LL_PHY_UPDATE_IND directly (the RSP is skipped). Decision rule: take the intersection of the two preference bitmaps; if there is no intersection, that direction does not change. At the Instant both directions switch to the new PHY. If no new PHY was chosen (neither side changed) there is no Instant, and the procedure completes immediately. A CIS PHY is independent of the ACL and is not affected by this procedure.

### 3.4 DLE (Data Length Update)

Either side sends LL_LENGTH_REQ (this side's connMaxTx/RxOctets + connMaxTx/RxTime), and the peer returns LL_LENGTH_RSP and may raise the offer while it is at it. As soon as the REQ arrives (or the peer's RSP is recognized), the peer-capability parameters are updated, and the new parameters apply only to new packets **not yet queued**. The default payload is 27 B (connInitialMaxTxOctets=27); the DLE ceiling is 251 B. When the peer does not support LE Coded, MaxRxTime/MaxTxTime ≤ 2128 µs. DLE has no Instant; it is used as soon as negotiation finishes.

### 3.5 CIS creation (CIS Creation, the entrance to LE Audio)

Only the Central may initiate: LL_CIS_REQ (CIG_ID/CIS_ID, CIS_Offset_Min/Max window, ISO_Interval, BN/FT/NSE/MPT, Framing, PHY) → the Peripheral accepts and returns LL_CIS_RSP (the tightened time window, which must fall entirely inside the REQ window and be aligned to ISO_Interval) → the Central sends LL_CIS_IND (the final anchor time + CIG_Sync_Delay/CIS_Sync_Delay). On receipt of LL_CIS_IND both sides stop T_PRT and create the stream with cisEventCounter=0; it counts as "established" only when the first CIS PDU from the peer is received. The reject path is always LL_REJECT_EXT_IND (for example 0x1A, 0x30 Parameter Out of Mandatory Range). The application picture is in [09 LE Audio and LC3](09-LEAudio与LC3.md).

### 3.6 Other high-frequency procedures, in brief

| Procedure | Sequence | Notes |
|---|---|---|
| Feature exchange | FEATURE_REQ→RSP | Do it as early as possible after the link is up; bit63 set means there is an extended page (FEATURE_EXT_REQ/RSP) |
| Version exchange | VERSION_IND→VERSION_IND | Each side sends once; there is no explicit request |
| PING | PING_REQ→RSP | Verify that the encrypted link is alive; works with authenticatedPayloadTO (default 30 s) |
| SCA query | CLOCK_ACCURACY_REQ→RSP | The reply must not be worse than the accuracy currently in use; should not be more than once per second |
| Channel-map update | CHANNEL_MAP_IND (with an Instant) | The old map is used before the Instant; the new map and a CSA remap start at the Instant |
| Power control | POWER_CONTROL_REQ→RSP | Together with LL_POWER_CHANGE_IND announcements; see the power classes in [14 RF physical-layer parameters](14-RF物理层参数全表.md) |
| Subrating | SUBRATE_REQ→IND | 5.3+; "send and receive once every N events" by a multiple |
| Inter-frame space | FRAME_SPACE_REQ→RSP | Added in 6.0; changes the default 150 µs inter-frame space to shorter or longer |
| CTE request | CTE_REQ→CTE_RSP | Reject with REJECT_EXT_IND (0x20/0x1E/0x2A); see [13 Direction finding and channel sounding](13-测向与信道探测.md) |

## 4. Procedure collisions and Instant-related link drops

Cases where two procedures are "incompatible" (§5.3): both carry an Instant; both are a CS Configuration procedure; both are a CS Procedure Repeat Termination; one is a Frame Space Update colliding with another Frame Space Update / CIS creation. Handling rules:

- Device A is already in procedure X and receives the first packet of an incompatible procedure Y from the peer:
  - If A has already sent a PDU of X to the peer → drop the link immediately (reason code below);
  - A is the Central → reject Y with REJECT_EXT_IND/REJECT_IND and continue X;
  - A is the Peripheral → abandon X, obey the Central's Y, and only handle the reject notification that follows.
- Error codes: the same procedure colliding with itself (or ConnUpdate colliding with ConnParamReq) uses **0x23 LMP Error Transaction Collision / LL Procedure Collision**; the rest use **0x2A Different Transaction Collision**.

## 5. FeatureSet feature bitmap (LL_FEATURE_REQ/RSP CtrData)

Core 6.0 Vol 6 Part B Table 4.10 (this table is an extract of bit number → feature name; the "Send to Peer" constraint is omitted; bit-level semantics are in the specification):

| Bit | Feature | Bit | Feature |
|---|---|---|---|
| 0 | LE Encryption | 25 | Periodic Advertising Sync Transfer - Recipient |
| 1 | Connection Parameters Request procedure | 26 | Sleep Clock Accuracy Updates |
| 2 | Extended Reject Indication | 27 | Remote Public Key Validation |
| 3 | Peripheral-initiated Features Exchange | 28 | CIS - Central |
| 4 | LE Ping | 29 | CIS - Peripheral |
| 5 | LE Data Packet Length Extension | 30 | Isochronous Broadcaster |
| 6 | LL Privacy | 31 | Synchronized Receiver |
| 7 | Extended Scanning Filter Policies | 32 | CIS (Host Support) |
| 8 | LE 2M PHY | 33 | LE Power Control Request |
| 9 | Stable Modulation Index - Transmitter | 34 | LE Power Control Request (must be the same value as bit33) |
| 10 | Stable Modulation Index - Receiver | 35 | LE Path Loss Monitoring |
| 11 | LE Coded PHY | 36 | Periodic Advertising ADI support |
| 12 | LE Extended Advertising | 37 | Connection Subrating (Host Controlled) |
| 13 | LE Periodic Advertising | 38 | Connection Subrating (Host Support) |
| 14 | Channel Selection Algorithm #2 | 39 | Channel Classification |
| 15 | LE Power Class 1 | 40/41 | Advertising Coding Selection / (Host Support) |
| 16 | Minimum Number of Used Channels procedure | 42 | Decision-Based Advertising Filtering |
| 17 | Connection CTE Request | 43 | PAwR - Advertiser |
| 18 | Connection CTE Response | 44 | PAwR - Scanner |
| 19 | Connectionless CTE Transmitter | 45 | Unsegmented Framed Mode |
| 20 | Connectionless CTE Receiver | 46 | Channel Sounding |
| 21 | Antenna Switching During CTE Transmission (AoD) | 47 | Channel Sounding (Host Support) |
| 22 | Antenna Switching During CTE Reception (AoA) | 48 | Channel Sounding Tone Quality Indication |
| 23 | Receiving Constant Tone Extensions | 56–62 | Reserved (for specification development) |
| 24 | Periodic Advertising Sync Transfer - Sender | 63 | LL Extended Feature Set (must be set by anyone who supports 64+ feature bits) |
| — | — | 64/65 | Monitoring Advertisers / Frame Space Update |

FeatureSet[0] of LL_FEATURE_RSP has "intersection of both sides" semantics (features both sides must support). FeatureSet[1–7] is the sender's own capability — watch that difference when debugging a sniffer capture.

## Related nodes

- [02 Link layer and physical layer](02-链路层与物理层.md) — the data PDU header and packet format where LLCP lives (this page expands section 6 of that page)
- [03 Advertising and connections](03-广播与连接.md) — CONNECT_IND and connection setup
- [06 SMP security and pairing](06-SMP安全与配对.md) — where LTK/Rand/EDIV come from
- [09 LE Audio and LC3](09-LEAudio与LC3.md) — what a CIS/CIG carries after it is established
- [13 Direction finding and channel sounding](13-测向与信道探测.md) — the full application of CTE_REQ/RSP and the CS family of LLCP
- [14 RF physical-layer parameters](14-RF物理层参数全表.md) — the RF constraints behind power control and PHY switching
