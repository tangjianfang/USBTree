# Protocol specification: BLE link-layer control procedures (LLCP) and inter-frame spacing

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: Bluetooth Core 7.0 ｜ Code baseline: `Core_v7.0.pdf (Version Date 2026-11-02)` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/bluetooth/Bluetooth-Core-7.0.pdf`, `usb-specs/bluetooth/Assigned_Numbers.pdf` ｜ lang: en

## Overview

After a BLE connection is established, the link layers at both ends use **LL Control PDUs** to negotiate features, version, parameters, encryption, and inter-frame spacing. This document follows Core 7.0 Vol 6 Part B.

- An LL Control PDU = 1 byte of `Opcode` + a variable-length `CtrData` (Vol 6 Part B §2.4.2).
- Core 7.0 defines Opcodes `0x00`–`0x4A`; `0xF0`–`0xFB` are left for specification-development use (Table 2.22).
- On receiving an unsupported or reserved Opcode, the device must reply `LL_UNKNOWN_RSP`, with `UnknownType` = the Opcode received (§2.4.2).
- Every procedure is bound by a **TPRT = 40 s** timeout; Connection Update and Channel Map Update are exceptions (§5.2).
- The default inter-frame spacing is **150 µs**; the Frame Space Update procedure can adjust it per connection and per PHY, except for `T_IFS_150` (§4.1.1).

## Message Flow

Blue = Central, gray = Peripheral.

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Central
        participant C as Central LL
    end
    box rgba(243,244,246,0.45) Peripheral
        participant P as Peripheral LL
    end
    C->>P: LL_VERSION_IND (Version 0x12 = Core 7.0)
    P-->>C: LL_VERSION_IND
    C->>P: LL_FEATURE_REQ
    P-->>C: LL_FEATURE_RSP
    C->>P: LL_FRAME_SPACE_REQ
    alt Peer supports it
        P-->>C: ✅ LL_FRAME_SPACE_RSP
    else Peer does not support that Opcode
        P--xC: ❌ LL_UNKNOWN_RSP (UnknownType = 0x3B)
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | Central | The Version field is filled with the LL version the controller supports; values are in Assigned Numbers | Vol 6 Part B §2.4.2.13 |
| 2 | Peripheral | Reply with its own version, Company_Identifier, and Subversion | §2.4.2.13 |
| 3 | Central | Request the peer feature set | §2.4.2.9 |
| 4 | Peripheral | Return the feature set | Table 2.22 (0x09) |
| 5 | Central | Start Frame Space Update, naming the spacing types and PHYs to change | §5.1.30 |
| 6 | Peripheral | Accept and reply | Table 2.22 (0x3C) |
| 7 | Peripheral | If unsupported, reply LL_UNKNOWN_RSP; the recipient must not start the same procedure again after that | §2.4.2 note, §4.6 |

## Operations

The table below selects commonly used Opcodes; the full `0x00`–`0x4A` range is in Core 7.0 Table 2.22.

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `LL_TERMINATE_IND` (0x02) | Both ways | `ErrorCode` | — | — | Core 4.0 |
| `LL_UNKNOWN_RSP` (0x07) | Both ways | `UnknownType` = the Opcode received | — | — | Core 4.0 |
| `LL_FEATURE_REQ` (0x08) | Central → Peripheral | Feature set | `LL_FEATURE_RSP` (0x09) | `LL_UNKNOWN_RSP` | Core 4.0 |
| `LL_VERSION_IND` (0x0C) | Both ways | Version / Company_Identifier / Subversion | `LL_VERSION_IND` | `TPRT_TIMEOUT` | Core 4.0 |
| `LL_REJECT_EXT_IND` (0x11) | Both ways | `RejectOpcode` + `ErrorCode` | — | — | Core 4.1 |
| `LL_LENGTH_REQ` (0x14) | Both ways | Maximum transmit and receive length and time | `LL_LENGTH_RSP` (0x15) | `LL_UNKNOWN_RSP` | Core 4.2 |
| `LL_PHY_REQ` (0x16) | Both ways | Desired PHY | `LL_PHY_RSP` (0x17) / `LL_PHY_UPDATE_IND` (0x18) | `LL_REJECT_EXT_IND` | Core 5.0 |
| `LL_FRAME_SPACE_REQ` (0x3B) | Both ways | Spacing_Types + PHYS | `LL_FRAME_SPACE_RSP` (0x3C) | `LL_UNKNOWN_RSP` | Core 6.0 |
| `LL_CIS_UPDATE_REQ` (0x49) | See the specification | See the matching subsection of §2.4.2 | `LL_CIS_UPDATE_RSP` (0x4A) | `LL_UNKNOWN_RSP` | Core 7.0 |

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| LL Control PDU | `Opcode` | 1 octet | Yes | Table 2.22 |
| LL Control PDU | `CtrData` | Depends on the Opcode | Depends on the Opcode | The subsections of §2.4.2 |
| Inter-frame spacing | `T_IFS_ACL_CP`, `T_IFS_ACL_PC`, `T_IFS_CIS` | µs | Yes | Default 150 µs, negotiable (§4.1.1) |
| Inter-frame spacing | `T_IFS_150` | µs | Yes | Fixed at 150 µs, not negotiable (§4.1.1) |
| Adjustable parameters | `T_IFS_ACL_CP`, `T_IFS_ACL_PC`, `T_MCES`, `T_IFS_CIS`, `T_MSS_CIS` | µs | No | Frame Space Update can change them (§5.1.30) |
| LL version number | 5.0 = `0x09` … 6.0 = `0x0E`, 6.1 = `0x0F`, 6.2 = `0x10`, 6.3 = `0x11`, 7.0 = `0x12` | 1 octet | Yes | Assigned Numbers |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `LL_UNKNOWN_RSP` | The peer does not support the Opcode, or treats it as reserved (§2.4.2) | Do not start the same procedure again on this connection (§4.6) |
| `LL_REJECT_EXT_IND` | The peer rejects under the procedure rules; `ErrorCode` is in Vol 1 Part F (§2.4.2.18) | Handle it by the error code, for example `0x1A` Unsupported Remote Feature |
| `TPRT_TIMEOUT` | The procedure had no response for 40 s, and the ACL is treated as lost; error code `0x22` LL Response Timeout (§5.2, Vol 1 Part F) | Enter Standby and reconnect if needed |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| Core 4.0 | The LE link layer and the first LL Control PDUs | No |
| Core 4.1 | Adds `LL_REJECT_EXT_IND` and others (inferred: inferred from Opcode order and version numbers; the 4.x original text is not cached) | No |
| Core 4.2 | Adds data-length extension `LL_LENGTH_REQ/RSP` (inferred, same reason) | No |
| Core 5.0 | Adds PHY update `LL_PHY_*` (inferred, same reason) | No |
| Core 6.0 | The cached 6.0 table stops at 0x3C and includes `LL_FRAME_SPACE_REQ/RSP` | No |
| Core 7.0 | Published 2026-11; the table extends to 0x4A (0x3D–0x4A are absent from 6.0) | No |

0x3D–0x4A may have been introduced in batches between 6.1 and 6.3; the original text of those editions is not cached, and the exact assignment is not confirmed.

## Examples

LL Control PDU payload when the Peripheral does not recognize `LL_FRAME_SPACE_REQ`:

```text
Opcode=0x07 (LL_UNKNOWN_RSP)  CtrData: UnknownType=0x3B
```

A failing call: after a procedure is started, the peer never returns another LL Control PDU, and the connection is lost after 40 s.

```text
LL_LENGTH_REQ -> (no response) ... TPRT reaches 40 s -> Standby, reason 0x22 LL Response Timeout
```

## Items to be confirmed

- [ ] The original text of Core 4.0–5.x and 6.1–6.3 was not in this download. In the “Since” column, 4.1/4.2/5.0 are inferred, and the edition that introduced each entry from 0x3D onward is not confirmed.
- [ ] `TPRT_TIMEOUT` is a name coined in this document for structure; the specification describes it as “procedure response timeout”.
