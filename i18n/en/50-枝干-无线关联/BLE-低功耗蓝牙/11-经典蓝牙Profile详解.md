---
title: "Classic Bluetooth Profiles in Detail"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md
---
# Classic Bluetooth Profiles in Detail

> 🌳 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)
> Cached-specification index: [../../80-参考资料/README.md](../../80-参考资料/README.md)

---

[08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md) gives the overall comparison of the two stacks. This page goes into **how each profile actually runs** on the BR/EDR (Basic Rate / Enhanced Data Rate) side: how SDP finds a service, how RFCOMM emulates a serial port, how A2DP negotiates a codec, how HFP runs AT commands. The overview diagram sets up the skeleton first, then each piece is taken apart.

## 1. Stack overview

```mermaid
flowchart TB
    subgraph App["Application-layer profiles"]
        SPP["SPP"] 
        OPPF["OPP / FTP / PBAP"]
        A2DPP["A2DP"]
        AVRCP["AVRCP"]
        HFP["HFP"]
        HID["HID"]
        PAN["PAN"]
    end
    subgraph Mid["Middleware"]
        OBEX["OBEX"]
        AVDTP["AVDTP"]
        AVCTP["AVCTP"]
        HIDP["HIDP"]
        BNEP["BNEP"]
        RFC["RFCOMM"]
        SDP["SDP"]
    end
    subgraph L2C["L2CAP (PSM multiplexing)"]
        PSM["0x0003 RFCOMM · 0x0001 SDP<br/>0x0019 AVDTP · 0x0017 AVCTP<br/>0x001B AVRCP browsing · 0x000F BNEP<br/>0x0011/0x0013 HID"]
    end
    SPP --> RFC
    OPPF --> OBEX --> RFC
    A2DPP --> AVDTP
    AVRCP --> AVCTP
    HFP --> RFC
    HID --> HIDP
    PAN --> BNEP
    OBEX -.->|"also over L2CAP"| PSM
    RFC --> PSM
    SDP --> PSM
    AVDTP --> PSM
    AVCTP --> PSM
    HIDP --> PSM
    BNEP --> PSM
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class SPP,OPPF,A2DPP,AVRCP,HFP,HID,PAN host
    class OBEX,AVDTP,AVCTP,HIDP,BNEP,RFC,SDP state
    class PSM note
```

## 2. SDP: Service Discovery Protocol

SDP (Service Discovery Protocol) lets a device answer two questions **before a service connection is established**: "what services do you have? which channel/PSM does the service run on?" It is itself a client-server model: the side that holds the service is the Server, and L2CAP PSM **0x0001** is reserved for it.

### 2.1 Service records and attributes

Each service is one **service record (Service Record)**: a 32-bit ServiceRecordHandle plus an attribute table (attribute ID → Data Element). The key attributes:

| Attribute ID | Name | Example (an SPP record) |
|---|---|---|
| 0x0000 | ServiceRecordHandle | 0x00010001 |
| 0x0001 | ServiceClassIDList | SerialPort (UUID) |
| 0x0004 | ProtocolDescriptorList | L2CAP/RFCOMM + **Server Channel=5** |
| 0x0009 | BluetoothProfileDescriptorList | SPP version 1.2 |
| 0x0100 | ServiceName | "My Serial Port" |

A data element is a self-describing TLV: type (UUID / unsigned integer / string / sequence …) + size index + value. A UUID search uses the full 128-bit UUID or a 16/32-bit alias. Browsing expands by the BrowseGroupList hierarchy.

### 2.2 Outline of an SDP PDU

PDU header: PDU ID (1) + Transaction ID (2) + Parameter Length (2) + parameters (a response may carry a Continuation State for more).

| PDU ID | Name | Use |
|---|---|---|
| 0x01 | SDP_ErrorResponse | Error report |
| 0x02 / 0x03 | ServiceSearchRequest / Response | Find services by a UUID pattern; return record handles |
| 0x04 / 0x05 | ServiceAttributeRequest / Response | Fetch specified attributes by handle |
| 0x06 / 0x07 | ServiceSearchAttributeRequest / Response | "Search + fetch attributes" in one step (the most used) |

## 3. RFCOMM: serial-port emulation

RFCOMM is a cut-down of ETSI TS 07.10 (the GSM serial-port multiplexing standard). It runs on L2CAP PSM **0x0003** and offers up to 60 virtual serial ports upward (Server Channel 0–30, both directions).

### 3.1 Frame structure and DLCI

| Field | Notes |
|---|---|
| Address | EA(1) + CR(1) + **DLCI (6 bits)**; DLCI = 2 × ServerChannel + direction bit, identifying one data-link connection (DLC, Data Link Connection) |
| Control | UIH (0xEF, checksummed, not retransmitted, the mainstream data frame), SABM (link-setup request 0x2F/0x3F), UA (response 0x63/0x73), DISC |
| Length | 1–2 bytes; the EA bit says whether another length byte follows |
| Data | Payload (limited by MFS) |
| Credits | Credit-based Flow Control, an RFCOMM-specific extension: each UIH frame header carries 1 byte of credit count, and the two sides grant credits to each other |
| FCS | Frame check (UIH covers only Address+Control) |

**MX frames (Multiplex Control, the DLCI=0 control link, Control=0xE3 and similar)**: PN (DLC parameter negotiation: frame size, priority, whether credit flow control is used), MSC (Modem Status: the virtual modem lines DTR/DSR/RTS/CTS), RPN (remote port settings: baud rate / parity — semantics only; the actual link rate is decided by Bluetooth), Test, NSC (unsupported command).

## 4. SPP: Serial Port Profile

SPP defines a "Bluetooth serial cable": two roles, **Device A (initiator) / Device B (acceptor)**, semantically a symmetric emulation of DTE/DCE (no master/slave difference in the application; link master/slave is decided by who sets up the connection).

```mermaid
sequenceDiagram
    autonumber
    participant A as Device A (client)
    participant B as Device B (server)
    A->>B: Inquiry / connect directly to a known device
    A->>B: L2CAP connection to PSM 0x0001 →<br/>SDP ServiceSearchAttribute
    B-->>A: Service record (RFCOMM Server Channel=5)
    A->>B: L2CAP connection to PSM 0x0003 → RFCOMM link setup
    A->>B: PN (parameter negotiation) → SABM DLCI=11 → UA
    A->>B: MSC (virtual modem lines ready)
    Note over A,B: Serial data flows both ways (UIH + Credits)
```

Note the pattern: the port-emulation layer presents "a COM port" to the local application at each end, and the mapped behavior (baud rate and so on) is only compatibility semantics. Industrial adapters, POS terminals, and microcontroller pass-through modules still use SPP as the most general channel (except iOS — Apple does not open classic SPP, which is why many peripherals "work on Android and not on iPhone").

## 5. A2DP: advanced audio distribution

A2DP (Advanced Audio Distribution Profile) defines a **mono/stereo high-quality audio** stream in one direction: **Source (the phone) → Sink (the headphones)**. The transport protocol AVDTP (Audio/Video Distribution Transport Protocol, L2CAP PSM **0x0019**) has two role faces:

```mermaid
flowchart TB
    subgraph SRC["Source (phone)"]
        APP1["Audio application"] --> SEP1["SEP<br/>(Stream End Point)"]
        SEP1 --> SIG1["AVDTP signaling plane<br/>(negotiate / start and stop the stream)"]
        SEP1 --> MED1["AVDTP transport plane<br/>RTP-style media packets"]
    end
    subgraph SNK["Sink (headphones)"]
        MED2["Media packets → decode"] --> SPK["Speaker"]
        SIG2["SEP + signaling plane"] --> MED2
    end
    SIG1 <-->|"signaling (L2CAP channel 1)"| SIG2
    MED1 -->|"transport (L2CAP channel 2)"| MED2
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class APP1,SEP1,SIG1,MED1 hw
    class MED2,SPK,SIG2 state
```

### 5.1 SEP and stream setup

Each codec instance is registered as one SEP (with a TSEP class of Source/Sink). Signaling commands (the signal channel, command/response pairs):

| Command | Role |
|---|---|
| DISCOVER | List every SEP on the peer |
| GET_CAPABILITIES / GET_ALL_CAPABILITIES | Fetch the codec capabilities a SEP supports (Service Capabilities: media codec, content protection SCMS-T, delay reporting, and so on) |
| SET_CONFIGURATION | Choose a codec + fill in the **Codec Specific Information Elements** (such as the SBC bitpool) → the SEP enters Configured |
| OPEN | Establish the transport channel (a second L2CAP) |
| START / SUSPEND / CLOSE | Stream control |
| RECONFIGURE | Change codec parameters in the middle of a stream (for example lower the bitpool) |
| DELAY_REPORT | The Sink reports link delay (AVDTP 1.3+, for video lip sync) |

### 5.2 Codec negotiation

| Codec | Status | Notes |
|---|---|---|
| SBC | **Mandatory** | Sub-band coding; 44.1 kHz Joint Stereo high-quality tier ≈328 kbps; a larger bitpool is higher quality |
| MPEG-1,2 Audio / MPEG-2,4 AAC | Optional at the SIG | AAC is common in the Apple ecosystem |
| aptX / aptX HD / aptX Adaptive | Vendor extension (Qualcomm, Vendor Specific + Company ID) | Low latency and adaptive bitrate (public material: Adaptive is dynamic from tens to hundreds of kbps) |
| LDAC | Vendor extension (Sony) | Three tiers ≈330/660/990 kbps; the Hi-Res certification route |
| LHDC | Vendor extension (the SAVITECH alliance and others) | The high-bitrate, low-latency route |

Negotiation rule: the Source takes the intersection of both sides' GET_CAPABILITIES, picks one codec both support, and writes it into SET_CONFIGURATION. Vendor codecs go through Vendor Specific A2DP Codec (the media-payload format is defined by the vendor). Audio stream media packets carry a simple RTP-style header (version / sequence number / timestamp).

## 6. AVRCP: the media control plane

> 📎 The specification text is cached (evolve #15): [AVRCP-1.6.3.pdf](../../80-参考资料/bluetooth/AVRCP-1.6.3.pdf) (absolute volume / browsing / playlists; AVC commands over AVCTP PSM 0x0017).

AVRCP (Audio/Video Remote Control Profile) runs on AVCTP (PSM **0x0017**), in parallel with A2DP: A2DP is the "data plane", AVRCP is the "control plane".

| Version | Key capabilities |
|---|---|
| 1.0 | Basic pass-through commands (Pass-Through: play/pause/fast-forward, from AV/C) |
| 1.3 | Metadata (track title / artist / album / playback time) + an event-notification mechanism (Register Notification) |
| 1.4 | **Browsing channel (Browsing, a separate L2CAP, PSM 0x001B)**, multiple-player selection, **absolute volume (Absolute Volume)** |
| 1.5/1.6 | Multi-player / browse-directory details filled in (UID Counter, Cover Art references, and so on); 1.6 is the mainstream implementation version today |

- **Absolute volume**: the phone-side CT sends `SetAbsoluteVolume` (0–127), and the headphone-side TG pushes back a `VOLUME_CHANGED` notification — the classic pain of "the headphone knob and the phone volume bar each doing their own thing" is solved.
- **Working with A2DP**: pause/play is translated by AVRCP into A2DP SUSPEND/START; playback progress is driven by AVRCP notifications. The roles pair up: A2DP Source ↔ AVRCP Controller (CT), A2DP Sink ↔ AVRCP Target (TG).

## 7. HFP: hands-free

> 📎 The specification text is cached (evolve #14): [HFP-1.10.pdf](../../80-参考资料/bluetooth/HFP-1.10.pdf) (the current latest edition; the full AT-command table and eSCO parameters are in chapters 4–5 of the original).

> 📎 The specification text is cached (evolve #14): [HFP-1.10.pdf](../../80-参考资料/bluetooth/HFP-1.10.pdf) (the current latest edition; the full AT-command table and eSCO parameters are in chapters 4–5 of the original).

**Common AT commands** (evolve #23, extracted from the HFP-1.10 original; values and behavior can be traced):

| AT command | Direction | Use |
|---|---|---|
| AT+BRSF=<feat> | HF→AG | First step of the handshake: report the HF supported-feature bitmap; the AG replies +BRSF:<AG feat> (and from that it is known whether codec negotiation is supported) |
| AT+BAC=<codec...> | HF→AG | Declare available codecs (mSBC and others); triggers Codec Negotiation |
| AT+CIND=? / AT+CIND? | HF→AG | Query indicator definitions / current state (call, callsetup, service…) |
| AT+CMER | HF→AG | Subscribe to indicator-change reports |
| AT+CHLD=? / AT+CHLD=<n> | HF→AG | Three-way-call capability query and hold/hang-up operations (n=0–4) |
| AT+BIEV=<ind>,<val> | HF→AG | HF Indicator status report (battery 2, voice-recognition text 4, and others) |
| AT+BVRA=<0/1> | Both ways | Voice-recognition switch (the AG side invokes a voice assistant) |
| AT+NREC=<0/1> | HF→AG | Echo-cancellation / noise-reduction switch |
| AT+CCLK? / AT+CNUM | HF→AG | Read network time / the local number |
**eSCO voice-parameter quick reference** (evolve #56, extracted from HFP-1.10 Tables 6.11–6.14):

| Scenario | Group | Packet type | Voice_Setting | Max_Latency | Retransmission_Effort |
|---|---|---|---|---|---|
| SCO/CVSD baseline | — | HV1 | CVSD | 4 ms | 0x00/0xFF |
| eSCO CVSD | S1–S4 | EV3 / 2-EV3 | CVSD | 7 / 7 / 10 / 12 ms | 0x01 / 0x01 / 0x01 / 0x02 |
| **mSBC wideband voice (T1/T2 mandatory)** | T1 | EV3 | Transparent Data | no-retransmission semantics | — |
| | T2 | 2-EV3 | Transparent Data | — | — |

Mandatory mSBC parameter set: Mono / 16 kHz / Loudness / 8 sub-bands / block length 15 / **Bitpool 26**, with an H2 sync header in front of the frame; wideband voice **can only go over eSCO**.


HFP (Hands-Free Profile) handles **bidirectional voice**: the **AG (Audio Gateway — usually the phone)** and the **HF (Hands-Free — a car kit / headphones)**. Voice does not go over ACL. It goes over an **eSCO (Extended Synchronous Connection-Oriented)** synchronous link, which reserves slots, has limited retransmission, and is naturally resistant to jitter.

```mermaid
flowchart LR
    subgraph AG["AG (phone)"]
        AT1["AT commands (RFCOMM, SLC)"]
        COD1["Voice codec CVSD/mSBC"]
    end
    subgraph HF["HF (headphones)"]
        AT2["AT parsing"]
        COD2["Decode → microphone/earpiece"]
    end
    AT1 <-->|"RFCOMM: service-level connection SLC"| AT2
    COD1 <-->|"eSCO synchronous voice link"| COD2
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class AT1,COD1 host
    class AT2,COD2 device
```

- **Setting up the SLC (Service Level Connection)**: after the RFCOMM link is up, AT+BRSF (exchange both sides' feature bitmaps) → AT+CIND (call-indicator state) → AT+CMER (subscribe to events) → (AT+CHLD=? for three-way calling) → SLC ready.
- **Setting up the audio link**: the AG or the HF initiates (AT+BCC / HCI Setup eSCO), then **codec negotiation**: the AG announces available codecs (the +BCS flow of the AT+BIA era), and the HF confirms with AT+BCS — CVSD (narrowband 8 kHz/64 kbps) or **mSBC wideband speech (Wide Band Speech, 16 kHz, introduced in HFP 1.6)**; later versions add super-wideband (SWB, 32 kHz, see HFP 1.9). Take the specification of the version in use.
- **Common AT commands**: ATD/ATA (dial/answer), AT+CHLD (call hold/switch), AT+CLCC (list current calls), AT+BTRH (hold state), AT+NREC (echo-cancellation switch), AT+BIA (indicator subscription), AT+BIEV (HF Indicator events, such as battery).

## 8. Classic HID

Human-interface devices on BR/EDR use the **HID Profile**: two L2CAP channels — PSM **0x0011 control** (HID Control: protocol/mode management) and PSM **0x0013 interrupt** (HID Interrupt: report data goes here, mostly low-latency and one-way). The upper-layer HIDP reuses the USB HID Report Descriptor system — so the cost of turning USB keyboard/mouse firmware into Bluetooth HID is low (the same origin as [07 HOGP](07-HOGP-HIDoverGATT.md) and USB HID).

| Transaction | Channel | Use |
|---|---|---|
| GET_REPORT / SET_REPORT | Control | Read/write a report (LED state and similar) |
| GET_PROTOCOL / SET_PROTOCOL | Control | Switch between Boot protocol and Report protocol |
| SET_IDLE / SET_PASSTHROUGH | Control | Rate and pass-through control |
| DATA report | Interrupt | Continuous keyboard/mouse data reports |

**Differences from BLE HOGP**:

| Dimension | Classic HID | HOGP (HID over GATT) |
|---|---|---|
| Transport | BR/EDR ACL, dedicated channels PSM 0x11/0x13 | LE ACL + GATT HID Service (0x1812) |
| Pairing | SSP (see page 06 + GAP below) | SMP (LE pairing/bonding) |
| Descriptor | HID Report Descriptor (passed straight by HIDP) | Report Map characteristic (the same descriptor format) |
| Power | High (BR/EDR beacon/sniff is still heavy) | Low (the LE sleep mechanism); the first choice for a battery keyboard or mouse |
| Reconnect | Host-side virtual-cable logic + page | GAP directory reconnect + the LL automatic-connection mechanism |
| BIOS-level compatibility | Old platforms can support the Boot protocol natively | Needs platform firmware support (new platforms generally support it) |

**Virtual cable**: HID uses a "trust in exchange for persistence" mechanism — after the pairing bond, both ends save the link key, logically the same as plugging in a cable that is not there. Either end may initiate a reconnect (the HID host pages actively, or the device requests a reconnect after waking), and power-cycling needs no user action. SPP borrows the same idea to describe a "wireless serial cable".

## 9. OPP / OBEX / FTP: object exchange

OBEX (Object Exchange, from IrDA) runs on RFCOMM (it can also connect straight to L2CAP) and provides session-style object transfer: CONNECT / PUT / GET / SETPATH / DISCONNECT. The object type is declared by a MIME header.

| Profile | Use | Roles |
|---|---|---|
| OPP (Object Push Profile) | Push a card (vCard), a calendar (vCalendar), or a picture to the peer | Push Client → Push Server (the server only receives; it does not browse) |
| FTP (File Transfer Profile) | File-system browsing: list a directory (SETPATH), get and put files | Client ↔ Server (full folder semantics) |
| PBAP (Phone Book Access) | A car head unit pulls the phone's contacts (a vCard 2.1/3.0 stream); the typical in-car scenario | PSE (Phone Book Server) ↔ PCE |

OPP is the original "send a file over Bluetooth". PBAP and MAP (message access) have kept the OBEX family alive in the car.

## 10. PAN / NAP

PAN (Personal Area Networking Profile) carries Ethernet II frames over Bluetooth on BNEP (Bluetooth Network Encapsulation Protocol, L2CAP PSM **0x000F**): a PANU is an end-user node; a GN provides small-group ad-hoc forwarding; **NAP (Network Access Point)** is the most common use — a phone turns on "Bluetooth tethering" and bridges one device's IP traffic to the cellular network (a wireless mirror of USB NCM/ECM; see the USB networking-class documents). Because rate and concurrency are limited, it has mostly been replaced by a Wi-Fi hotspot.

## 11. GAP (the classic edition): discovery, connection, and pairing, reviewed

| Mechanism | Notes |
|---|---|
| Inquiry | The initiator sends ID packets across the band; a discoverable device replies with an FHS packet (clock offset, class of device); access codes GIAC 0x9E8B33 (general) / LIAC (limited) |
| Inquiry Scan | The discoverable side listens periodically; discoverable modes are Non-discoverable / Limited / General |
| Page / Page Scan | Connect to a known address: the paging side chases using the hop information in the FHS, and after the Page Scan side answers they enter master/slave negotiation |
| Connection modes | Active / Sniff (save power by lowering the rate) / Hold / Park — outside voice, power saving is almost entirely Sniff |
| Pairability | Pairable / Non-pairable, independent of discoverability |
| SSP (Secure Simple Pairing) | ECDH P-256 key exchange + four association models: Numeric Comparison / Just Works / Passkey Entry / OOB; pairing detail and the link-key system are in [06 SMP security and pairing](06-SMP安全与配对.md) (that page focuses on LE; SSP and LE SC both use ECDH but run independently) |

## 12. Dual-mode profile combinations in practice

**Headphones / speakers (the required set of three)**: A2DP (media stream) + AVRCP (playback control / absolute volume) + HFP (calls). The three connect independently: an incoming call switches to the HFP eSCO voice link, and hanging up returns to A2DP; the microphone exists only on the HFP path — the experience gap of "music is high quality, a call is narrow voice" is exactly the trace of switching between the A2DP (SBC/aptX) link and the HFP (CVSD/mSBC) link. New platforms add LE Audio (BAP/TMAP) and it becomes a "set of four".

**Keyboards and mice (pick one)**: classic HID or HOGP is usually **implemented as only one of the two** — having both doubles the pairing state and the reconnect-arbitration complexity, and a battery product has no power budget for two stacks. The selection logic: BIOS-level plug and play / compatibility with old hosts → classic HID; long battery life / a new ecosystem (iPad, Android tablets) → HOGP. Some gaming peripherals do a dual-mode switch (a physical switch, one or the other) rather than being online at the same time.

## Related nodes

- [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md) — overall comparison of the two stacks (the upstream guide to this page)
- [06 SMP security and pairing](06-SMP安全与配对.md) — LE pairing detail; read classic SSP against it
- [07 HOGP — HID over GATT](07-HOGP-HIDoverGATT.md) — the LE counterpart of classic HID
- [09 LE Audio and LC3](09-LEAudio与LC3.md) — where A2DP/HFP evolve into LE Audio
- [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md) — the L2CAP/controller foundation underneath
- [05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md) — how the classic stack reaches a host controller over USB
