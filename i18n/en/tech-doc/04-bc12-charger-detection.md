# Protocol specification: USB BC 1.2 charging-port detection

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: BC 1.2 (including the 2012-03-15 errata) ｜ Code baseline: `BC1.2 plus errata 2012-3-15.pdf` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/usb-core/BC-1.2.zip` ｜ lang: en

## Overview

BC 1.2 lets a portable device (PD) use only the analog signals on D+/D− to distinguish three kinds of downstream port before enumeration: **SDP, CDP, and DCP**.

- SDP: a standard downstream port, supplying power under the USB 2.0 rules.
- CDP: a host or hub port that can be enumerated; when D+ falls between VDAT_REF and VLGC it drives VDM_SRC on D− (BC 1.2 §1.4.4).
- DCP: cannot be enumerated; D+ and D− are shorted, resistance ≤ RDCP_DAT = 200 Ω (§1.4.7, Table 5-3).
- Detection order: DCD (optional) → Primary Detection → Secondary Detection (§3.3.2).

## Message Flow

Blue = portable device, gray = charging port. A “message” is a voltage or current on D+/D−.

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Portable Device
        participant P as PD
    end
    box rgba(243,244,246,0.45) Port
        participant C as Downstream Port
    end
    P->>C: DCD: turn on IDP_SRC, wait for D+ low for TDCD_DBNC
    P->>C: Primary: apply VDP_SRC on D+, turn on IDM_SINK
    opt D− < VDAT_REF
        C-->>P: SDP, detection ends
    end
    P->>C: Secondary (when D− > VDAT_REF): apply VDM_SRC on D−
    alt D+ > VDAT_REF
        C-->>P: DCP (D+/D− shorted)
    else D+ < VDAT_REF
        C-->>P: CDP
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | PD | Start TDCD_TIMEOUT after VBUS is valid; if contact is not detected before timeout, still enter Primary | BC 1.2 §3.3.2 |
| 2 | PD | Primary: turn on VDP_SRC and IDM_SINK, compare D− with VDAT_REF | §3.2.4 |
| 3 | Port | D− of an SDP has only a pulldown, so D− stays below VDAT_REF | §3.2.4.3 |
| 4 | PD | Once judged to be DCP or CDP, Secondary is mandatory if the device is not yet ready to enumerate | §3.3.2, §3.2.5 |
| 5 | Port | D+ above VDAT_REF is judged DCP | §3.2.5.1 |
| 6 | Port | D+ below VDAT_REF is judged CDP; the PD turns off VDM_SRC, and D+/D− stay low until connection | §3.2.5.2, §3.3.2 |

Optional: during Primary, also compare D− with VLGC, so a PS/2 port is not misjudged as a charging port (§3.2.4.1).

## Operations

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `Data Contact Detect` | PD → port | IDP_SRC = 7–13 µA injected into D+ | D+ stays at VLGC_LOW for TDCD_DBNC | `DCD_TIMEOUT` | BC 1.2 |
| `Primary Detection` | PD → port | VDP_SRC = 0.5–0.7 V applied to D+ | D− voltage | `PS2_FALSE_POSITIVE` | BC 1.2 |
| `Secondary Detection` | PD → port | VDM_SRC = 0.5–0.7 V applied to D− | D+ voltage | `PS2_FALSE_POSITIVE` | BC 1.2 |
| `DCP connect` | PD → port | Turn on VDP_SRC, or pull D+ up through RDP_UP | Keep D+ > VDAT_REF | `DCD_TIMEOUT` | BC 1.2 |

A PD on a DCP must turn on VDP_SRC or pull D+ up within TSVLD_CON_PWD (≤1 s) after attach (§3.3.2, Table 5-5).

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| Voltage | VDAT_REF 0.25–0.4 V; VDP_SRC and VDM_SRC 0.5–0.7 V; VLGC 0.8–2.0 V | Analog | Yes | Table 5-1 |
| Current | ICDP 1.5–5.0 A; IDCP 0.5–5.0 A | Port rating | Yes | Table 5-2 |
| Current | IDEV_CHG ≤ 1.5 A: the current a PD may draw from a charging port | Ceiling | Yes | Table 5-2, §4.6 |
| Current | IDP_SRC 7–13 µA; IDM_SINK and IDP_SINK 25–175 µA | Analog | Yes | Table 5-2 |
| Resistance | RDCP_DAT ≤ 200 Ω; RDM_DWN and RDP_DWN 14.25–24.8 kΩ | Analog | Yes | Table 5-3 |
| Time | TDCD_DBNC ≥ 10 ms; TDCD_TIMEOUT 300–900 ms | Timer | Yes | Table 5-5 |
| Time | TVDPSRC_ON and TVDMSRC_ON ≥ 40 ms; TVDMSRC_EN and TVDMSRC_DIS ≤ 20 ms | Timer | Yes | Table 5-5 |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `DCD_TIMEOUT` | TDCD_TIMEOUT expired and D+ contact was still not detected (named in this document) | The specification requires going straight into Primary Detection (§3.3.2) |
| `PS2_FALSE_POSITIVE` | A PS/2 port pulls D+/D− up, so comparing only against VDAT_REF misjudges it as a charging port (named in this document) | Also compare against VLGC, and judge only when VDAT_REF < D− < VLGC (§3.2.4.1) |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| BC 1.2 | Published 2010-12-07; the 2012-03-15 errata were incorporated, and this is the current usb.org edition | No |

ICFG_MAX: 500 mA when attached to an SDP, 900 mA when attached to a SuperSpeed port (Table 5-2 note 2).

## Examples

Primary Detection decision (Table 5-1 thresholds):

```text
VDP_SRC(0.5~0.7 V) -> D+ ;  measure D-
D- > VDAT_REF(0.25~0.4 V) and D- < VLGC(0.8~2.0 V)  -> DCP or CDP
D- < VDAT_REF                                       -> SDP
```

A failing call: the PD compares only against VDAT_REF and, plugged into a PS/2 port, is misjudged as a charging port.

```text
D- pulled high by PS/2 port -> D- > VDAT_REF -> wrong "DCP/CDP" (PS2_FALSE_POSITIVE)
```

## Items to be confirmed

- [ ] ACA and ACA-Dock detection (§3.2.6, RID_A/B/C) are not expanded.
- [ ] The error codes `DCD_TIMEOUT` and `PS2_FALSE_POSITIVE` are names coined in this document for structure. The BC 1.2 text has no error codes.
