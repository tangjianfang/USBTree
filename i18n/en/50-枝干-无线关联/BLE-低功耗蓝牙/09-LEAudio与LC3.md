---
title: "LE Audio and the LC3 Codec"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/09-LEAudio与LC3.md
---
# LE Audio and the LC3 Codec

> 🌳 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)
> Cached-specification index: [../../80-参考资料/README.md](../../80-参考资料/README.md)

---

LE Audio is the whole audio system the SIG built on BLE from the **Isochronous Channels** introduced in Core 5.2: LE connections and advertising carry a "stream" at the same time (rather than classic Bluetooth A2DP borrowing an ACL asynchronous pipe). It is made of a dozen adopted specifications — BAP, ASCS, PACS, BASS, CAP, the telephony family, the volume family — plus the new codec **LC3 (Low Complexity Communication Codec)**. The analogy in the USB world: LE Audio is "isochronous transfer entering audio" — a rare one-to-one correspondence between BLE and USB in transfer-type design.

## 1. The whole system: specification layers

```mermaid
flowchart LR
    subgraph L1["Core 5.2: isochronous channels"]
        CIS["CIS/CIG<br/>Connected Isochronous<br/>Stream/Group (unicast)"]
        BIG["BIG/BIS<br/>Broadcast Isochronous<br/>Group/Stream (broadcast)"]
    end
    subgraph L2["Stream-control layer (services)"]
        ASCS["ASCS<br/>Audio Stream Control Service"]
        PACS["PACS<br/>Published Audio Capabilities"]
        BASS["BASS<br/>Broadcast Audio Scan Service"]
    end
    subgraph L3["Profile assembly layer"]
        BAP["BAP<br/>Basic Audio Profile"]
        CAP["CAP<br/>Common Audio Profile (interoperable subset)"]
    end
    subgraph L4["Application families"]
        TEL["Telephony family: TBS/GTBS + CCP + MICS"]
        VOL["Volume family: VCS + VOCS + AICS"]
        MED["Media family: MCS/MCC + GMCS"]
        SET["Set: CSIP (left and right earbuds as a pair)"]
    end
    L1 --> L2 --> BAP
    BAP --> CAP --> L4
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class TEL,VOL,MED,SET host
    class ASCS,PACS,BASS os
    class CIS,BIG state
    class BAP,CAP note
```

| Abbreviation | Full name | Responsibility |
|---|---|---|
| BAP | Basic Audio Profile | The outline for setting up unicast/broadcast audio streams, and for CSD/QoS constraints |
| ASCS | Audio Stream Control Service | The ASE (Audio Stream Endpoint) state machine and control point |
| PACS | Published Audio Capabilities | Publishes supported codec capabilities, locations, and contexts |
| BASS | Broadcast Audio Scan Service | Broadcast-audio scan (Scan Delegator side); helps join a BIG |
| CAP | Common Audio Profile | Assembles the services above into interoperable general use cases (call / media / volume) |
| CSIP | Coordinated Set Identification Service | Identifies a set of left/right earbuds or multiple devices (grouped by the same RSI) |
| TMAP | Telephony and Media Audio Profile | Declares the "call + media" role combination for a phone / earbuds / speaker |

## 2. Isochronous channels: CIS/CIG and BIG/BIS

| Concept | Notes |
|---|---|
| CIS | Connected Isochronous Stream, an isochronous stream built on one ACL connection (point to point, may be bidirectional) |
| CIG | Connected Isochronous Group, the scheduling container of several CIS; CIS events inside one CIG do not overlap, which keeps multiple streams in sync |
| BIG | Broadcast Isochronous Group, the scheduling container of connectionless broadcast (one to many, unidirectional) |
| BIS | One broadcast stream inside a BIG (for example a left-channel BIS / a right-channel BIS) |
| CSD | Codec Specific Configuration, codec-private configuration (frame length, bytes per frame, channel count, and other LTV lists) |
| QoS | The quality-of-service parameter set (SDU interval, retransmission count, transport latency, presentation delay); see the table below |

### 2.1 Unicast QoS configuration parameters (CIG/CIS level)

| Parameter | Typical values | Meaning |
|---|---|---|
| SDU_Interval | 7,500 / 10,000 μs | The period at which the upper layer delivers one frame of audio (aligned with the LC3 frame length) |
| Max_SDU | 26–120+ bytes | Upper bound of one SDU (set by bitrate × frame length) |
| RTN (Retransmission Number) | 1–5 | Retransmissions inside each CIS event |
| Max_Transport_Latency | 10–100 ms | Maximum transport latency allowed on the controller side |
| Presentation_Delay | From several tens of ms | Buffering delay at the receiver from "all received" to "played" (constraints in BAP) |
| CIG_Sync_Delay / CIS_Sync_Delay | Computed by the controller | Synchronization reference points, so multiple channels play aligned |

### 2.2 Outline of CIS setup

```mermaid
sequenceDiagram
    autonumber
    participant H1 as Host A
    participant C1 as Controller A
    participant C2 as Controller B
    participant H2 as Host B
    H1->>C1: HCI LE Create CIS (CIG_ID, CIS handles, parameters)
    Note over C1,C2: The lower layer exchanges LL control frames on the existing ACL connection
    C1->>C2: LL_CIS_REQ (parameters, negotiation)
    C2->>H2: HCI LE CIS Requested event
    H2->>C2: HCI LE Accept CIS Request
    C2->>C1: LL_CIS_RSP
    C1->>C2: LL_CIS_IND (fix the timing anchor)
    C1->>H1: HCI LE CIS Established
    C2->>H2: HCI LE CIS Established
    Note over H1,H2: After that, audio enters and leaves the controller as HCI ISO Data packets (or a direct ISO Data Path)
```

The point: a CIS is not a new link-layer "connection". It is a **timed subevent sequence** hung on an ACL connection. The data path may go through HCI (HCI ISO Data packets) or bypass the host stack on a vendor ISO Data Path (PCM/I2S straight to the codec). In an HCI-over-USB implementation, ISO data uses its own HCI ISO Data packet type (see [05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)).

The matching parameters on the BIG side are in **BIGInfo** (advertised in the periodic-advertising extended header): BIG_Offset, ISO_Interval, NSE (number of subevents), BN (burst number per event), IRC/PTO (retransmission policy), SeedAccessAddress, and others — a receiver needs no connection at all and can unpack the BIS from them. Field definitions are in the Periodic Advertising / BIG part of the Core Spec.

## 3. The stream-control trio: PACS / ASCS / BASS

### 3.1 PACS: publishing capabilities

PACS publishes capabilities on GATT characteristics. The core is a **PAC record** (one record = one codec-configuration capability):

| Field | Length / type | Notes |
|---|---|---|
| Codec_ID | 5 bytes | Coding Format (LC3 = 0x06) + Company ID (2) + Vendor Codec ID (2) |
| Codec Specific Capabilities | LTV list | Supported sample-rate bitmap, frame duration (7.5/10 ms bitmap), channel count, min/max bytes per frame, max frames per SDU |
| Metadata | LTV list | Stream context (conversation / media / game / …), program information, and so on |
| Codec Specific Configuration | LTV list | The recommended default CSD |

There are also Sink/Source Locations (audio-location bitmap: front left bit0, front right bit1, …) and Available/Supported Audio Contexts characteristics. Full field definitions are in the PACS specification.

### 3.2 ASCS: the ASE state machine (the core)

Each direction of each stream occupies one ASE. The client drives state transitions by operations written to the ASE Control Point characteristic:

```mermaid
stateDiagram-v2
    state "Idle" as I
    state "Codec Configured" as CC
    state "QoS Configured" as QC
    state "Enabling" as EN
    state "Streaming" as ST
    state "Disabling" as DI
    state "Releasing" as RL
    [*] --> I
    I --> CC: Config Codec (0x01)
    CC --> QC: Config QoS (0x02)
    QC --> EN: Enable (0x03)
    EN --> ST: CIS established + Receiver Start Ready (0x05, Source ASE only)
    ST --> DI: Disable (0x04)
    DI --> QC: CIS terminated
    ST --> RL: Release (0x08)
    EN --> RL: Release (0x08)
    RL --> CC: CIS terminated, configuration kept
```

Note: the above is the main path. Update Metadata (0x07) may update in place during Enabling/Streaming. The full rules for failure rollback and autonomous transitions (such as link loss) are in the ASCS specification.

| ASE state | Meaning |
|---|---|
| Idle | Not configured |
| Codec Configured | CSD has been chosen; QoS is not set |
| QoS Configured | QoS parameters are set; waiting for Enable |
| Enabling | CIS setup has been requested; waiting for the data path to be ready |
| Streaming | The audio stream is being transported |
| Disabling | Pausing (QoS kept); returns to QoS Configured after the CIS terminates |
| Releasing | Releasing; returns to Codec Configured after the CIS terminates |

### 3.3 BASS: broadcast scan and "scanning on behalf"

BASS sits on the receiving device (earbuds, in the Scan Delegator role) and lets a phone or similar (Broadcast Assistant role) scan for broadcast sources on its behalf: after the assistant scans a BASE, the BASS Add Source operation writes the broadcast-source information (broadcast SID, address, PA interval, BIG encryption information) to the Delegator, and the Delegator itself completes PA/BIG synchronization. BIG encryption is also optional (Broadcast Code, 128 bits); writing it into BASS decrypts. **Scan Offloader** is the third role, delegated by the assistant to perform the scan.

## 4. The telephony family and the volume family

| Service / profile | Abbreviation | Role |
|---|---|---|
| Generic Telephone Bearer Service | GTBS | Generic telephony bearer: incoming/outgoing call lists, incoming / outgoing / active call state |
| Telephone Bearer Service | TBS | Vendor-extended telephony bearer (one instance per bearer when there are multiple SIMs / lines) |
| Call Control Profile/Service | CCP/CCS | Call control (answer / hold / merge, and so on, by operations on GTBS/TBS characteristics) |
| Microphone Control Service | MICS | Mute control (local microphone Mute state) |
| Volume Control Service | VCS | Master volume + Mute |
| Volume Offset Control Service | VOCS | Relative volume offset of each audio input |
| Audio Input Control Service | AICS | Input description / gain mode / mute state |

CAP assembles these into use cases: a unicast call = ASCS + TBS/GTBS + MICS + VCS; media = ASCS + MCS/MCC (Media Control, including Now Playing and search) + VCS; left and right ears = CSIP (grouped by RSI) + BAP multi-stream. All of it goes over GATT (see [04 ATT and GATT](04-ATT与GATT.md)). There are no private AT commands — that is the largest architectural difference from classic HFP.

## 5. The LC3 codec

LC3 is the codec the SIG specified for LE Audio (the specification *Low Complexity Communication Codec*). It is the **only mandatory** Coding Format in BAP (0x06).

| Parameter | Values |
|---|---|
| Frame duration | 7.5 ms or 10 ms (one of the two, configured per stream) |
| Sample rate | 8 / 16 / 24 / 32 / 44.1 / 48 kHz |
| Bitrate | 16–320 kbps, variable per frame (frame length configured as an integer number of bytes) |
| Channels | A mono stream; stereo = two streams / two ASEs (channel sync and independent retransmission) |
| Algorithm skeleton | DC removal + LTPF long-term postfilter + MDCT + spectral quantization + arithmetic coding; no dependence between frames, so a lost frame does not spread |

**Frame-structure concept**: one frame = a fixed-duration sample block → encoded as `Octets_per_Frame` bytes; `Octets_per_Frame = bitrate × frame duration ÷ 8`. For example 80 kbps × 10 ms = 100 bytes/frame, packed into one SDU inside 10 ms. The sender encodes each frame independently; a bad frame at the receiver loses at most one frame of audio.

**Compared with SBC** (SBC is the mandatory codec of classic A2DP; see [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md)):

| Dimension | LC3 | SBC |
|---|---|---|
| Affiliation | Specified by the SIG for LE Audio | Mandatory for A2DP (BR/EDR) |
| Frame duration | Two fixed steps, 7.5/10 ms | Varies with parameters (sub-band / block configuration), on the order of several ms |
| Algorithm | MDCT + arithmetic coding | Sub-band coding (4/8 sub-bands) + bit allocation + block scaling |
| Quality at the same bitrate | Clearly better than SBC; the SIG states that the bitrate for the same quality is about half of SBC | The baseline |
| Bitrate range | 16–320 kbps, continuously adjustable | Typical ceiling of the A2DP high-quality tier ≈328 kbps (44.1 kHz Joint Stereo) |
| Bearer | LE ISO (CIS/BIS) | BR/EDR ACL (L2CAP; see the A2DP page) |
| System latency | Algorithmic delay on the order of one frame, and end-to-end delay is explicitly constrained by QoS parameters | Algorithmic delay is low, but system delay is dominated by the A2DP buffering policy and cannot be negotiated explicitly |

## 6. Where the latency comes from

End-to-end LE Audio latency is the sum of the segments, and **every segment can be explicitly constrained by a QoS parameter**:

| Segment | What it is made of | Who controls it |
|---|---|---|
| Capture / encode buffer | Accumulate one SDU interval (7.5/10 ms) + LC3 encode processing | SDU_Interval, the terminal's processing ability |
| Controller queue + retransmission | CIS event scheduling + RTN retransmission opportunities | RTN, Max_Transport_Latency |
| Air transmission | Subevents inside the CIS event interval | CIS/CIG scheduling (the controller) |
| Receive buffer / presentation | Buffering from "all received" to playback | **Presentation_Delay (declared by the receiver, confirmed by the sender)** |
| Decode / output | LC3 decode + DAC | The terminal's processing ability |

Compared with A2DP: the bulk of the latency is a deep buffer at the sender (tens to hundreds of ms), and it is entirely up to the implementation. LE Audio turns latency into a negotiated parameter — that is the mechanism that lets GMAP gaming scenarios push latency down.

## 7. Auracast broadcast audio

Auracast is the branded public-broadcast use case based on BIG/BIS: one transmitter (a phone / laptop / airport television) and an unlimited number of receivers (headphones, hearing aids, speakers). The join sequence:

```mermaid
sequenceDiagram
    autonumber
    participant TX as Broadcast source
    participant RX as Receiver (headphones/hearing aid)
    TX->>RX: ADV_EXT_IND (contains SyncInfo → points at periodic advertising)
    TX->>RX: AUX_ADV_IND (broadcast announcement + PA parameters + optional RPA)
    Note over TX,RX: The receiver starts PA Sync
    TX->>RX: AUX_SYNC_IND (periodic advertising: BASE list + BIGInfo)
    Note over RX: Parse BASE (Broadcast Audio Endpoint):<br/>presentation delay, subgroups, BIS index, LC3 CSD
    RX->>TX: BIG Create Sync (timing from BIGInfo)
    TX->>RX: BIS subevents (AUX stream data;<br/>encryption requires a Broadcast Code)
    Note over RX: Decode and play (channels aligned by BIS index/location)
```

- **BASE** sits in the periodic advertising data: presentation delay (3 bytes) + a subgroup list (each group contains the BIS count, Codec_ID, CSD, and each BIS index and configuration).
- Joining a public broadcast is usually done by a **Broadcast Assistant** (a phone), which scans and helps the headphones complete PA/BIG sync through BASS. Scanning a code or pressing a button on the headphones can also finish it alone (BASE contains a recommended configuration).
- Encrypted broadcast = a BIG-level 128-bit Broadcast Code, distributed by QR code or password.

## 8. GMAP and HEA

**GMAP (Gaming Audio Profile)**: a specification family for games. On top of BAP it defines low-latency configurations and parallel multi-stream "game audio + voice chat" (roles such as Game Gateway / Game Terminal). It trades a smaller SDU and a shorter presentation delay for real-time behavior, which is the extreme of "LE Audio is naturally low latency".

**HEA (Hearing Access)**: the hearing-aid system (HAP Hearing Aid Profile + the HAS service). It makes a hearing aid a first-class LE Audio citizen: synchronized binaural streams, ambient-sound modes, program switching, and receiving public-venue broadcasts directly through Auracast — a traditional hearing aid needed an external relay; after HEA it connects natively.

## 9. Coexisting with classic A2DP: a dual-mode headphone architecture

```mermaid
flowchart TB
    %% size: large — the whole dual-mode coexistence picture
    subgraph PHONE["Phone (dual-mode)"]
        BR["BR/EDR controller"]
        LE["LE controller"]
        A2DP["A2DP Source<br/>AVRCP CT"]
        HFP["HFP AG"]
        LA["LE Audio: ASCS/BAP<br/>Source + TBS + VCS"]
    end
    subgraph HS["Dual-mode headphones"]
        BR2["BR/EDR controller"]
        LE2["LE controller"]
        SNK["A2DP Sink<br/>AVRCP TG"]
        HF2["HFP HF"]
        LSNK["BAP Sink: ASE<br/>(PACS/ASCS) + VCS + MICS"]
        SEL["Policy layer: pick a path by peer capability"]
    end
    A2DP -->|"ACL + AVDTP (SBC/aptX/LDAC)"| SNK
    HFP -->|"eSCO (CVSD/mSBC)"| HF2
    LA -->|"ACL + CIS (LC3 over ISO)"| LSNK
    SEL --- A2DP
    SEL --- LA
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class BR,LE,A2DP,HFP,LA host
    class BR2,LE2,SNK,HF2,LSNK,SEL device
```

Coexistence policy: dual-mode headphones have both BR/EDR and LE radios, and pick a path by peer capability and signal quality — an old phone takes A2DP+HFP, a new phone can take LE Audio (TMAP interoperability is better, power is lower, and Auracast receive comes along). During the migration it is common to "keep both stacks", and interoperability is guaranteed by each profile on its own.

## 10. Implementation status and chip support

- Chips: the Nordic nRF53/nRF54 families (the nRF Connect SDK includes an LE Audio stack and LC3), Qualcomm S5/S7 audio platforms, Silicon Labs, ST (STM32WBA), Telink, and others all have public LE Audio support (take each vendor's published material as the source).
- Operating systems: Android has included LC3 and the LE Audio stack since 13, and it has matured gradually; Windows 11 already provides LE Audio support; on the Apple side, LE Audio entered from the hearing-aid scenario (since iOS 18), while the media ecosystem is still dominated by Apple's own schemes — take each platform's current documentation as the source.
- Specification versions: BAP/ASCS/PACS and others are the 1.0/1.0.1 series and are still being revised; before writing a driver, check the SIG's current adopted-version list.

## 11. Debugging: an ASE state that is stuck

Look at the ASE Control Point return code first: 0x00 success, 0x01 insufficient resources, 0x02 invalid ASE index, 0x03 the operation is not allowed in the current state (the other codes are in ASCS).

| Symptom | What to check |
|---|---|
| Stuck in Codec Configured | Config QoS was not sent, or was rejected; the capability claimed by PACS does not match the CSD (sample rate, frame length, or bytes per frame out of range) |
| No movement after Enable (stuck in Enabling) | CIS setup failed: capture LL_CIS_REQ/RSP/IND and see whether the ACL is alive and whether parameters are out of range; whether the ISO Data Path was set up (the direction of HCI LE Setup ISO Data Path being reversed is a high-frequency error) |
| Streaming but silent | Presentation_Delay too small and rejected; the SDU content frame length does not match the negotiated CSD; a Source ASE sent data before Receiver Start Ready |
| Random dropouts | RTN is not enough for the RF environment; SDU_Interval does not match the frame length (a 7.5 ms frame with a 10 ms interval) |
| Broadcast is not received | BIG Sync was started before PA Sync was established (the order must be PA → BIG → BIS); an encrypted BIG has no Broadcast Code written |

Tools: Android btsnoop (Wireshark dissects ATT/ASCS operations), Ellisys/nRF Sniffer air captures of LL_CIS and BIG packets; check QoS against the LE CIS Established event parameters in the HCI log.

## Related nodes

- [03 Advertising and connections](03-广播与连接.md) — periodic advertising / extended advertising is the carrier of BASE and BIGInfo
- [04 ATT and GATT](04-ATT与GATT.md) — PACS/ASCS/BASS are all GATT services
- [05 GAP and connection management](05-GAP与连接管理.md) — the ACL-connection prerequisite of unicast audio
- [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md) — the overall comparison with the A2DP system
- [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md) — A2DP/AVDTP and SBC detail
- [05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md) — what an HCI ISO Data packet looks like on USB
- [00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md) — where wireless meets the USB knowledge tree
