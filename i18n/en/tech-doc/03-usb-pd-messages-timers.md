# Protocol specification: USB PD message header, message types, and timers

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: USB PD R3.3 V1.0 ｜ Code baseline: `USB_PD_R3.3_V1.0_2026_10_16.pdf` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/usb-core/USB-PD-3.3-V1.0.zip` ｜ lang: en

## Overview

USB PD exchanges messages on the Type-C CC wire to negotiate voltage, current, and roles. This document uses the current usb.org edition, **PD R3.3 V1.0** (2026-10-16).

- A message = a 16-bit message header + 0–7 32-bit data objects; an extended message also carries an extended header (PD R3.3 Table 6.2, §6.5.1).
- Power range: SPR up to 100 W; EPR up to 240 W, and the highest voltage in EPR Mode is 48 V (PD R3.3 §2 glossary).
- Reliable transport: the peer returns `GoodCRC` for every message, with the same MessageID as the original message (§6.3.1).
- R3.3 reorganizes the chapters, with the goal of technical equivalence to the previous edition (Reorganization Guide inside the R3.3 package).

## Message Flow

Blue = Source, orange = Sink. The figure is the L1 explicit-contract main line; the `GoodCRC` after each message is omitted.

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Source
        participant S as Source Policy Engine
    end
    box rgba(255,237,213,0.45) Sink
        participant K as Sink Policy Engine
    end
    S->>K: Source_Capabilities (1–7 PDOs)
    K->>S: Request (one PDO selected)
    alt Can be satisfied
        S-->>K: ✅ Accept
        S-->>K: PS_RDY (power transition complete)
    else Cannot be satisfied
        S--xK: ❌ Reject or Wait
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | Source | The first PDO must be a vSafe5V Fixed Supply; the remaining Fixed PDOs are in ascending voltage order | PD R3.3 §6.4.1.1 |
| 2 | Sink | Select a PDO with Request; the time limit for the Source to wait for a response is tSenderResponse | §6.4.2, Table 7.10 |
| 3 | Source | Accept the request; the Sink starts PSTransitionTimer after it finishes sending GoodCRC | §6.3.3, §4.5.1.1 |
| 4 | Source | Send PS_RDY after the new supply is ready; the Sink’s wait ceiling is tPSTransition | §6.3.6, Table 7.10 |
| 5 | Source | Reject, or ask for a retry later | §6.3.4, §6.3.12 |

## Operations

Control message types are in PD R3.3 Table 6.4, and data message types are in Table 6.5. The table below lists the commonly used ones.

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `GoodCRC` (control 00001b) | Both ways | MessageID = ID of the message being acknowledged | — | `Retry` | PD 2.0 |
| `Accept` (control 00011b) | Both ways | — | — | `Not_Supported` | PD 2.0 |
| `Reject` (control 00100b) | Both ways | — | — | `Not_Supported` | PD 2.0 |
| `PS_RDY` (control 00110b) | Source → Sink | — | — | `Hard_Reset` | PD 2.0 |
| `Get_Source_Cap` (control 00111b) | Sink → Source | — | `Source_Capabilities` | `Not_Supported` | PD 2.0 |
| `Soft_Reset` (control 01101b) | Both ways | — | `Accept` | `Hard_Reset` | PD 2.0 |
| `Get_Revision` (control 11000b) | Both ways | — | `Revision` (data 01100b) | `Not_Supported` | PD 3.3 |
| `Source_Capabilities` (data 00001b) | Source → Sink | 1–7 PDOs | `Request` | `Soft_Reset` | PD 2.0 |
| `Request` (data 00010b) | Sink → Source | 1 RDO | `Accept` / `Reject` / `Wait` | `Soft_Reset` | PD 2.0 |
| `EPR_Request` (data 01001b) | Sink → Source | RDO + a copy of the PDO | `Accept` / `Reject` | `Soft_Reset` | PD 3.1 |
| `Vendor_Defined` (data 01111b) | Both ways | VDM header + VDOs | Depends on the command | `Not_Supported` | PD 2.0 |

`GotoMin` is deprecated; the receiver must reply `Not_Supported` (§6.3.2). `Ping` is deprecated; the receiver may reply `Not_Supported` or ignore it (§6.3.5).

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| Message header | `Extended` | bit 15 | Yes | 0 = control or data message, 1 = extended message (Table 6.2) |
| Message header | `Number of Data Objects` | bit 14..12 | Yes | 0 means a control message (Table 6.2, §6.2.2) |
| Message header | `MessageID` | bit 11..9 | Yes | A rolling counter maintained by the sender (Table 6.2) |
| Message header | `Port Power Role` | bit 8 | SOP | 0 = Sink, 1 = Source; the receiver does not check it (Table 6.2) |
| Message header | `Specification Revision` | bit 7..6 | Yes | 01b = Rev 2.0, 10b = Rev 3.x; 00b is interpreted as 2.0 (Table 6.2) |
| Message header | `Message Type` | bit 4..0 | Yes | Values are in Table 6.4 / 6.5 |
| Counter | `nCapsCount` = 50, `nHardResetCount` = 2, `nMessageIDCount` = 7 | Integer | Yes | Table 7.12 |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `Retry` | GoodCRC was not received within tReceive (0.9–1.1 ms) after sending (Table 7.10) | Retransmit the same MessageID under the protocol-layer rules |
| `Not_Supported` | A reserved or unsupported message type was received (Table 6.4 / 6.5) | Drop the request; do not resend it |
| `Soft_Reset` | A protocol error; reset the protocol layer and MessageID (§6.3.13) | Renegotiate after `Accept` |
| `Hard_Reset` | Soft reset failed, or the supply is abnormal; VBUS returns to the USB default (§7.1.3, glossary) | Attach again and start from Source_Capabilities |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| PD 2.0 | Message-header Specification Revision = 01b | No |
| PD 3.1 | Introduces EPR: power ceiling 240 W, EPR Mode up to 48 V (inferred: R2.0 V1.3 has no EPR_Request; the 3.1 original text is not cached) | No |
| PD 3.2 | R3.2 V1.2 (2026-08-19) is the last edition of the 3.2 series, supplied as Previous Rev inside the R3.3 package | No |
| PD 3.3 | R3.3 V1.0 (2026-10-16) reorganizes the chapters, with the goal of staying technically equivalent to the previous edition; `Get_Revision` is defined in both 3.2 V1.2 and 3.3 | No |

Different revisions negotiate, through the message-header Specification Revision, down to a version both sides support (Table 6.2, §6.1.3).

## Examples

Timers from PD R3.3 Table 7.10 used on the negotiation main line:

```text
tTypeCSendSourceCap  100 / 150 / 200 ms   (min / nom / max)
tSenderResponse       27 /  -  /  50 ms
tPSTransition (SPR)  450 / 500 / 550 ms
tPSTransition (EPR)  830 / 925 / 1020 ms
tFirstSourceCap        - /  -  / 250 ms
tPPSRequest            - /  -  /  10 s
```

A failing call: the Sink sends reserved data message type 01101b, and the peer replies `Not_Supported` (Table 6.5).

```text
Header: Extended=0 NumDO=1 MessageType=01101b  ->  Not_Supported
```

## Items to be confirmed

- [ ] The edition that first introduced `Get_Revision` and `Revision`: not confirmed. Both the cached 3.2 V1.2 and 3.3 V1.0 contain them.
- [ ] The exact conditions for entering Hard Reset after a `PS_RDY` timeout are in the §8 policy-engine state machines. This document does not expand on them.
