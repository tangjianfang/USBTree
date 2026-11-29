---
title: "USB PD in depth: state machines and the full message tables (PD 3.1 view)"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
---
# USB PD in depth: state machines and the full message tables (PD 3.1 view)

> 🌳 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Sibling links: [02 USB Type-C in detail](02-USBType-C详解.md) ｜ [04 USB PD protocol](04-USBPD协议.md) ｜ [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md) ｜ [06 OTG and role switching: HNP/SRP](06-OTG与角色切换-HNP-SRP.md) ｜ Trunk: ../10-树干-USB核心/ ｜ High-speed evolution: ../40-枝干-高速演进/
> Spec-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

This page is the in-depth companion to [04 USB PD protocol](04-USBPD协议.md). It takes **PD 3.1** (compatible with 2.0/3.0) as the baseline and gives physical-layer detail, the full message-type tables, Header field-by-field encoding, the Source/Sink state machines, the full negotiation/PPS/EPR flows, timing for the four role swaps, the VDM structure, and an implementer's checklist. Message numbers follow the specification message-type tables (one table each for control and data messages).

## 1. Physical-layer quick look: BMC on the CC wire

| Item | Parameter |
| --- | --- |
| Medium | The one **CC wire** that matches the connection orientation (half duplex; only one sender at a time) |
| Modulation | **BMC** (Biphase Mark Coding), rate about **200–300 kbps** (nominal 300 kbps) |
| Line coding | The data portion is **4b5b** coded (every 4 bits map to a 5-bit codeword; the coding table is in the specification text; there are also K-codes such as Sync/RST/EOP), LSB first |
| Frame preamble | **Preamble**: a 64-bit 0101 alternating sequence (not part of 4b5b), so the receiver can lock the clock |
| Check | **CRC-32** (same polynomial family as Ethernet, 0x04C11DB7) |
| End | After **EOP** (a single K-code end symbol) the sender releases CC |
| Predecessor | PD 1.0 once used a BPSK carrier on VBUS; it was abandoned. From PD 2.0 on, CC+BMC is the single method |

## 2. SOP sequences: five "addressee labels"

The start of a message is an **Ordered Set** of 4 K-codes, naming who the message is for:

| Sequence | K-code combination | Use |
| --- | --- | --- |
| **SOP** | Sync-1, Sync-1, Sync-1, Sync-2 | The directly connected port partner: source↔sink |
| **SOP'** | Sync-1, Sync-1, Sync-3, Sync-3 | The cable plug **near the source** (where the E-marker sits); both source and sink may address it |
| **SOP''** | Sync-1, Sync-3, Sync-1, Sync-3 | The **far plug** of the cable (the chip on the other side / the far E-marker) |
| **SOP' Debug** | (K-code combination is in the specification Ordered Set table) | A debug accessory addresses the near plug |
| **SOP'' Debug** | (K-code combination is in the specification Ordered Set table) | A debug accessory addresses the far plug |

The MessageID counter, retry state, and so on are **maintained independently per SOP type**. E-marker communication (Discover Identity querying cable capability) goes through SOP' (see [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md)).

## 3. Message-frame structure and reliable transfer

```
| Preamble(64bit) | SOP(K-code x4) | Header(16bit) | Payload(0–7 32-bit data objects) | CRC-32 | EOP |
```

The three pieces of reliable transfer:

1. **Automatic GoodCRC response**: the receiver immediately returns the control message GoodCRC for every message it receives (**echoing the same MessageID**). This is usually done automatically by PHY/controller hardware;
2. **tReceive timeout**: the receiver must receive the whole frame within **tReceive (about 0.9–1.1 ms)**, or the whole frame is discarded. If the sender does not see GoodCRC inside this window, it **retransmits**;
3. **MessageID dedup of retransmissions**: each port maintains a 3-bit counter **nMessageIDCounter (cycles 0–7)** **per SOP type and per direction**. It increments for every new message. A retransmission reuses the same MessageID. The retry ceiling is **nRetryCount** (the specification default; see the PD Timers table). When the receiver sees a duplicate MessageID it discards the message but **still returns GoodCRC**. Hard Reset, Cable Reset, and BIST messages do **not** get GoodCRC. Retry counting has a separate **nHardResetCount (=2)**.

## 4. Header, field by field, 16 bits

| Bits | Field | Value/description |
| --- | --- | --- |
| 15 | Extended | 1 = extended message (a structured extended header follows the Header; see section 8) |
| 14:12 | Number of Data Objects | Count of following 32-bit objects, 0–7 (a control message = 0) |
| 11:9 | MessageID | Cycles 0–7; paired with GoodCRC for confirm/dedup |
| 8 | Port Power Role | SOP message: 0=Sink, 1=Source (the meaning in SOP'/SOP'' is in the specification) |
| 7:6 | Specification Revision | 00=Rev1.0, 01=Rev2.0, 10=Rev3.x (the two sides take the common version) |
| 5 | Port Data Role | 0=UFP, 1=DFP (in an SOP'/SOP'' message this is the cable-plug identifier) |
| 4:0 | Message Type | Numbers are in the two tables below |

**Decode example**: a PD 3.0 source sends Source_Capabilities (5 PDOs, MessageID=0):
`5<<12 | SRC | Rev3 | DFP | 0x01` = `0x5000 + 0x0100 + 0x0080 + 0x0020 + 0x0001` = **0x51A1** (low byte first on the wire).

## 5. Full control-message type table (Message Type, no data objects)

| Number | Message | Introduced | Use |
| --- | --- | --- | --- |
| 0x01 | **GoodCRC** | 1.0 | PHY-level confirm; echoes MessageID |
| 0x02 | GotoMin | 1.0 | Ask the far end to drop to the minimum current (deprecated in PD 3.2) |
| 0x03 | **Accept** | 1.0 | Accept a request/swap |
| 0x04 | **Reject** | 1.0 | Reject (the contract is kept) |
| 0x05 | Ping | 1.0 | Host keepalive probe (removed from PD 3.0 on) |
| 0x06 | **PS_RDY** | 1.0 | Power switch complete (voltage/current in place) |
| 0x07 | **Get_Source_Cap** | 1.0 | The Sink asks for the PDO list |
| 0x08 | **Get_Sink_Cap** | 1.0 | Ask for the far end's Sink capabilities |
| 0x09 | **DR_Swap** | 2.0 | Data role swap (DFP↔UFP) |
| 0x0A | **PR_Swap** | 2.0 | Power role swap (Source↔Sink) |
| 0x0B | **VCONN_Swap** | 2.0 | Swap of the VCONN supplier |
| 0x0C | Wait | 1.0 | "Wait a moment"; the far end may retry after a timeout |
| 0x0D | **Soft_Reset** | 1.0 | Reset protocol-layer state (MessageID/timers); do not touch power |
| 0x10 | **Not_Supported** | 3.0 | The specified response to an unsupported message (before 3.0 the only reply was Reject) |
| 0x11 | Get_Source_Cap_Extended | 3.0 | Ask for extended source capabilities (triggers an extended-message response) |
| 0x12 | Get_Status | 3.0 | Ask for a Status extended response (see section 7) |
| 0x13 | FR_Swap | 3.0 | Fast power role swap |
| 0x14 | Get_PPS_Status | 3.0 | Ask for PPS status |
| 0x15 | Get_Country_Codes | 3.0 | Ask for country/region codes |
| 0x16+ | (PD 3.1/3.2 continues to add messages, such as Get_Sink_Cap_Extended and Get_Revision) | — | Numbers follow the specification control-message type table |

## 6. Full data-message type table (Message Type, with data objects)

| Number | Message | Introduced | Use |
| --- | --- | --- | --- |
| 0x01 | **Source_Capabilities** | 1.0 | Source-capability advertisement: at most 7 PDOs (see [04 USB PD protocol](04-USBPD协议.md) for detail) |
| 0x02 | **Request** | 1.0 | Sink request: the RDO names the selected object position and the operating/maximum current (units of 10 mA) |
| 0x03 | BIST | 1.0 | Compliance test mode (BIST Carrier Mode and others do not enter the CRC counting rules; see the specification) |
| 0x04 | **Sink_Capabilities** | 1.0 | Sink capability report (including the voltage tiers it can accept) |
| 0x05 | Battery_Status | 1.0 | Battery-status report |
| 0x06 | Alert | 3.0 | Asynchronous event alert (such as an external supply being inserted; see the specification) |
| 0x07 | Get_Country_Info | 3.0 | Ask for country/region-related information |
| 0x08 | Enter_USB | 3.0 | Request entry into a data mode of a specified USB version/rate (one of the USB4 negotiation entries) |
| 0x09–0x0D | (Messages dedicated to EPR mode; see section 11; numbers follow the specification) | 3.1 | EPR_Request / EPR_Mode and others |
| 0x0E | Reserved | — | — |
| 0x0F | **Vendor_Defined (VDM)** | 1.0 | Vendor extension: Alt Mode, Discover Identity, cable query, and others (see section 13) |

## 7. Extended messages and chunking

When Header bit 15 = 1, a 2-byte **structured extended header** follows immediately:

| Bits | Field | Description |
| --- | --- | --- |
| 15 | Chunked | 1 = chunked transfer |
| 14:11 | Chunk Number | Chunk number, starting at 0 |
| 10 | Request Chunk | Request retransmission of a specified chunk |
| 9:0 | Data Size | Total extended-data bytes (specification ceiling 260 bytes; see the specification) |

- An ordinary message has at most 7 objects of 32 bits = 28 bytes. Subtract the 2-byte extended header, and **each chunk has about 26 bytes of effective data**. Beyond that it is chunked, and the receiver assembles by chunk number;
- The main extended messages (numbers follow the specification extended-message type table): Source_Cap_Extended, Status, Get_Battery_Cap / Battery_Status / Battery_Cap, Get_Manufacturer_Info / Manufacturer_Info, **Security_Request / Security_Response**, FW_Update_Request / Response, PPS_Status, Country_Codes, Sink_Cap_Extended;
- Get_Source_Cap_Extended, Get_Status, Get_Country_Codes, and others are control messages that **trigger** an extended response (numbers are in the table in section 5).

## 8. Source / Sink power state machines (simplified)

```mermaid
stateDiagram-v2
    state "Source PE (simplified)" as src {
        [*] --> SRC_Disabled
        SRC_Disabled --> SRC_WaitCap: CC detects a Sink (Attached.SRC)
        SRC_WaitCap --> SRC_SentCap: tTypeCSendSourceCap (100–200 ms) expires
        SRC_SentCap --> SRC_WaitRequest: Source_Cap has been sent
        SRC_WaitRequest --> SRC_SentCap: Request not received before timeout (retransmit within nCapsCount=50)
        SRC_WaitRequest --> SRC_Accept: Request received
        SRC_Accept --> SRC_PSRDY: Adjust the supply (tPSTransition 450–550 ms)
        SRC_PSRDY --> SRC_Ready: Explicit Contract established
        SRC_Ready --> SRC_Accept: A new Request renegotiates
        SRC_Ready --> SRC_Disabled: Disconnect / Hard Reset
    }
```

```mermaid
stateDiagram-v2
    state "Sink PE (simplified)" as snk {
        [*] --> SNK_WaitCap: Wait for Source_Cap
        SNK_WaitCap --> SNK_Evaluate: Source_Cap received
        SNK_Evaluate --> SNK_SendRequest: Select the best PDO (within tSenderResponse 27–50 ms)
        SNK_SendRequest --> SNK_WaitPSRDY: Accept received
        SNK_WaitPSRDY --> SNK_Ready: PS_RDY received
        SNK_WaitPSRDY --> SNK_WaitCap: Reject/Wait timeout / reset
        SNK_Ready --> SNK_Evaluate: A new Source_Cap may renegotiate
        SNK_Ready --> SNK_WaitCap: Disconnect / Hard Reset
    }
```

In the real specification both are larger PE_SRC/PE_SNK state sets (including Hard Reset, PR_Swap, BIST, and EPR sub-machines). This figure is the negotiation trunk.

## 9. The full negotiation flow and the Explicit Contract

```mermaid
sequenceDiagram
    autonumber
    participant S as Source
    participant K as Sink
    Note over S,K: Type-C attach is complete; CC has switched from Rp/Rd into PD
    S->>K: Source_Capabilities (at most 7 PDOs)
    K-->>S: GoodCRC
    Note over K: Evaluate the Power Rule and its own need,<br/>and select a fixed PDO or an APDO
    K->>S: Request (RDO: object position + operating/maximum current + capability bits)
    S-->>K: GoodCRC
    S->>K: Accept
    S->>S: Adjust VBUS to the requested voltage (tPSTransition ≤550 ms)
    S->>K: PS_RDY
    Note over S,K: Explicit Contract established
```

- **Explicit Contract**: the voltage/current agreement after PS_RDY. Before the contract, the Sink may draw only the Type-C default (5 V, the current tier Rp declares);
- **Power Rule**: when two DRPs connect to each other, **the side that can supply more power becomes the Source**. This is the arbitration rule decided jointly by CC negotiation and PD capability, and it also explains the direction when a power bank is plugged into a phone;
- The Sink may resend Request at any time to change voltage and current (the new contract covers the old one). When the Source's tiers change, it actively resends Source_Cap;
- Soft_Reset resets only the protocol layer (the contract is kept). Hard Reset is electrical: VBUS returns to vSafe0V and then to 5 V, and **the contract is void**.

## 10. The PPS operating loop

| Element | Description |
| --- | --- |
| Carrier | APDO (PPS): continuously adjustable from 3.3 V, **20 mV voltage steps**, 50 mA current steps, with an upper limit of 5.9/11/16/21 V depending on the tier |
| Request | Every time, an ordinary Request is sent (the RDO points at the PPS APDO). Voltage/current can be trimmed in real time (constant-voltage/constant-current closed loop; commonly used for direct charge) |
| Keep-alive | The Sink must resend Request within **tPPSRequest maximum 10 s**. On the Source side **tPPSTimeout** is minimum 12.0 s, typical 13.5 s, maximum 15.0 s; if no new Request arrives before timeout, PPS is exited. Source: PD R3.3 Table 7.10; see the [timing-parameter table](../90-附录/03-时序参数全表.md) §4 |
| Fallback | If the Source does not receive a new Request before timeout, or it receives an abnormal request, it **exits PPS and falls back to an SPR fixed-tier contract**. Get_PPS_Status can query the status |

```mermaid
flowchart TB
    REQ["Sink sends Request<br/>RDO points at the PPS APDO"]
    ACC["After Accept, PS_RDY<br/>update voltage by the step"]
    Q1(["Another Request<br/>before tPPSTimeout?"])
    KEEP["Keep the PPS contract"]
    BACK["Exit PPS<br/>fall back to an SPR fixed PDO"]
    REQ --> ACC --> Q1
    Q1 -->|"new Request received"| KEEP
    KEEP --> Q1
    Q1 -->|"timeout or abnormal request"| BACK
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
    class REQ,ACC,KEEP state
    class Q1 decision
    class BACK error
```

The step sizes are the 20 mV and 50 mA in the table above. The keep-alive limits are taken from PD R3.3 Table 7.10: tPPSRequest for the Sink to resend Request has a maximum of 10 s; on the Source side tPPSTimeout is minimum 12.0 s, typical 13.5 s, maximum 15.0 s. Do not use tSenderResponse in place of these two timers.

## 11. EPR mode (PD 3.1)

| Power tier | Voltage/current | Power |
| --- | --- | --- |
| SPR ceiling | 20 V/5 A | 100 W |
| EPR fixed tiers | 28/36/48 V, 5 A | 140/180/**240 W** |
| EPR AVS | Continuously adjustable range (see the specification EPR AVS definition) | Up to 240 W |

- **Entry preconditions**: both sides are EPR capable (capability declared in message capability bits), **the cable is EPR capable** (a 5 A e-marker, confirmed by an SOP' query), and the current contract is **≥100 W**;
- **Entry flow**: the Sink (or the Source) sends an **EPR_Mode** message (Entry action) → both sides enter EPR → the Source publishes 28/36/48 V EPR PDOs (EDOs) through **EPR_Source_Cap** (a chunked extended message) → the Sink requests with **EPR_Request** → Accept/PS_RDY establishes the EPR contract (message numbers are in the specification data-message type table);
- **Maintenance**: EPR mode requires periodic KeepAlive-class messages (timers and windows are in the specification);
- **Exit**: exit on EPR_Mode Exit, on an ordinary Request, on timeout, on disconnect, or on Hard Reset, and **fall back to SPR** (voltage drops back to ≤20 V). An ordinary Source_Capabilities does not contain EPR PDOs.

## 12. Comparison of the four role swaps

| Swap | Initiator | Message flow | What changes | Key point |
| --- | --- | --- | --- | --- |
| **PR_Swap** | Source or Sink | PR_Swap→Accept→(power switch)→PS_RDY | Power roles swap; VBUS transfers | Both sides must be able to supply power. After completion the new Source resends Source_Cap and rebuilds the contract |
| **DR_Swap** | DFP or UFP | DR_Swap→Accept | Data roles swap, DFP↔UFP | Power is not touched. The current DFP flips as soon as it is received |
| **VCONN_Swap** | Current VCONN source | VCONN_Swap→Accept→PS_RDY | Who powers the cable E-marker swaps | Both sides must be able to supply VCONN |
| **FR_Swap** | Sink only | FR_Swap→Accept→(Get_Sink_Cap check)→fast switch | Fast power-role swap | The goal is to hold the supply interruption to **the 150 µs order of magnitude** (the exact figure is in the specification). Used for docks/displays with a backup battery |

```mermaid
sequenceDiagram
    autonumber
    participant Old as Current Source
    participant New as Current Sink (becomes Source after accepting)
    New->>Old: PR_Swap
    Old->>New: Accept
    Old->>Old: Turn off / discharge VBUS (specification tPSSourceOff window)
    Old->>New: PS_RDY (supply removed)
    New->>New: Turn VBUS on and let it settle (specification tPSSourceOn window)
    New->>Old: PS_RDY (new source ready)
    New->>Old: Source_Capabilities (resent as the new source)
    Old->>New: Request → Accept → PS_RDY (new contract)
```

Compared with OTG: HNP swaps only the data role and does not move VBUS (see [06 OTG and role switching: HNP/SRP](06-OTG与角色切换-HNP-SRP.md)). Only PD's PR_Swap really finishes "swap who supplies power."

## 13. VDM structure (Vendor Defined Message)

The first 32-bit object of a VDM is the **VDM Header** (structured SVDM):

| Bits | Field | Description |
| --- | --- | --- |
| 31:16 | SVID | Standard or Vendor ID (16 bits) |
| 15 | VDM Type | 0=structured SVDM, 1=unstructured UVDM |
| 14:13 | SVDM Version | Structured version (PD 3.0 uses 10=2.0) |
| 12:11 | VDO Version | VDO version |
| 10:8 | Object Position | Mode index 1–7 |
| 7 | Reserved | — |
| 6 | ACK | 1=response |
| 5 | IRQ | 1=there is a following message |
| 4:3 | Command Type | 1=REQ (initiate), 2=ACK, 3=NAK |
| 2:0 | Command | See the table below |

| Command value | Command | Use |
| --- | --- | --- |
| 1 | Discover Identity | Query identity: SOP' can read cable type / current rating (3A/5A) / EPR capability |
| 2 | Discover SVIDs | Enumerate the SVID list the far end supports |
| 3 | Discover Modes | Enumerate the Modes under one SVID |
| 4 / 5 | Enter Mode / Exit Mode | Enter/exit a mode |
| 6 | Attention | In-mode event hint |

The following objects are **VDOs** (Vendor Data Objects). Their content differs with the command and the product type (Docks/Peripherals/AMA/Cable). Definitions are in the specification and in each SVID document. The Alt Mode entry flow (DP over Type-C and others) is in [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md).

## 14. PD 3.x security messages

PD 3.0 introduced the **Security_Request / Security_Response** extended-message pair. Together with the USB PD Authentication specification, it completes **challenge-response identity authentication** (certificate exchange and signature check), so a host/charger can verify the far end (especially cable electronic markers and accessories). PD 3.1 also added matching security requirements and messages for EPR (detail follows the specification and the security-specification documents). Security capability bits are negotiated in capability messages. Sensitive operations on an unauthenticated link (such as EPR) are tightened by the specification.

## 15. Implementer's checklist

**Layered architecture**: application (DPM, Device Policy Manager) → **PE** (Policy Engine, one per port, split into PE_SRC/PE_SNK sub-state-machines) → **TCPM/TCPC** (policy manager and interface controller, commonly connected over I²C) → PHY (BMC/4b5b/CRC; automatic GoodCRC response is best done in hardware — tReceive ≤1.1 ms is hard for software to guarantee on a slow MCU).

| Timer/counter | Value | Use |
| --- | --- | --- |
| tReceive | 0.9–1.1 ms | Receive-frame / GoodCRC wait window |
| tSenderResponse | 27–50 ms | Response deadline after a request-class message is received (PD R3.3 Table 7.10; the old 24–30 ms figure has been corrected) |
| tTypeCSendSourceCap | 100–200 ms | Interval at which the Source resends Source_Cap |
| nCapsCount | 50 | Maximum Source_Cap retransmit count |
| tNoResponseTimer | 4.5–5.5 s | Overall no-response timeout (then fall back / report an error) |
| tPSTransition | 450–550 ms | Power-state transition window |
| tSrcRecover | 660–1000 ms | Source recovery time window |
| nHardResetCount | 2 | Hard Reset retry ceiling |
| tFirstSourceCap | about 100–250 ms (see the specification) | Window for the first Source_Cap after attach |

PE implementation points:

1. The MessageID counter cycles 0–7 **independently per SOP type and per direction**. A duplicate ID drops the packet and still returns GoodCRC;
2. When a Request is received, check that the RDO object position and current do not exceed the PDO ceiling. A violation returns Reject (3.0+ may return Not_Supported);
3. The state machine must handle the boundary of Wait ("the far end says wait a moment") and timeout retry. After Hard Reset, start negotiation again from vSafe0V;
4. An SOP' query of cable capability is a prerequisite step in EPR/high-current cases. Do not skip it;
5. Every value follows the specification PD Timers / message-type tables. This table is a quick reference, not a substitute.

## Related nodes

- [04 USB PD protocol](04-USBPD协议.md): PDO/RDO encoding and the power-tier quick reference (the introductory article for this one)
- [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md): the application layer of VDM/Alt Mode and the SOP' cable query
- [02 USB Type-C in detail](02-USBType-C详解.md): CC detection, Rp/Rd, VCONN, and tDRP
- [06 OTG and role switching: HNP/SRP](06-OTG与角色切换-HNP-SRP.md): OTG HNP/SRP, the predecessor of role swap
- ../10-树干-USB核心/05-包格式与事务.md: USB 2.0 packet structure compared with the PD frame in this article
- ../10-树干-USB核心/11-错误处理与可靠性.md: the same-family design of CRC/retransmission
- ../40-枝干-高速演进/01-USB3x与SuperSpeed.md and 02-USB4与雷电整合.md: the USB4 negotiation that Enter_USB serves
- ../70-枝干-调试测试与安全/: PD protocol analyzers and compliance testing
