---
title: "Type-C at spec level: connection state machines and CC timing (Release 2.5)"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/09-TypeC规范级-状态机与CC时序.md
---
# Type-C at spec level: connection state machines and CC timing (Release 2.5)

> 🌳 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Sibling links: [02 USB Type-C in detail](02-USBType-C详解.md) ｜ [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md) ｜ [08 USB PD full message tables](08-USBPD消息全表.md) ｜ Trunk: ../10-树干-USB核心/ ｜ High-speed evolution: ../40-枝干-高速演进/
> Spec-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

This article is extracted from the locally cached **USB Type-C Spec R2.5 (2026-03)** text: connection-state-machine states and transition conditions, CC resistor/voltage windows, and **every value** of the debounce and power timing, with the specification table numbers noted (Table 4-x / Figure 4-x / §4.x). From R2.4 on, the voltage-parameter section (§4.11.3) was rebuilt as "design method + numerical examples." Every number in this article comes from that revision.

## 1. CC-pin electrical-state decisions (Table 4-16 / 4-17)

| End | CC pin state | Far-end termination | Decision condition |
| --- | --- | --- | --- |
| Source | SRC.Open | Open / Rp | CC voltage above the vRd upper limit |
| Source | SRC.Rd | Rd | CC voltage inside the vRd interval |
| Source | SRC.Ra | Ra | CC voltage below the vRd lower limit |
| Sink | SNK.Rp | Rp | CC voltage above the vRd-Connected lower limit |
| Sink | SNK.Open | Open / Ra / Rd | CC voltage below the vRd-Connected lower limit |

## 2. CC1/CC2 combinations from the Source's point of view (Table 4-10)

| CC1 | CC2 | Decision | Position |
| --- | --- | --- | --- |
| Open | Open | Nothing connected | N/A |
| Rd | Open | Sink connected (including orientation) | Upright |
| Open | Rd | Sink connected (including orientation) | Flipped |
| Open | Ra | Active cable (no Sink) | N/A |
| Ra | Open | Or liquid-corrosion mitigation mode (§A; see section 10) | N/A |
| Rd | Ra | Active cable + Sink/VPA/VPD | N/A |
| Ra | Rd | Same as above | N/A |
| Rd | Rd | Debug Accessory mode (§B; see section 10) | N/A |
| Ra | Ra | Liquid-corrosion mitigation mode (§A; that is, the former "Audio Accessory mode") | N/A |

## 3. Full Rp / Rd / Ra termination-resistor table (Table 4-27–4-31)

**Table 4-27 Source CC termination (Rp)** — the Rp tier is the "USB Type-C current advertisement":

| Advertised tier | Current source (1.7–5.5 V) | Pull-up resistor to 4.75–5.5 V | Pull-up resistor to 3.3 V ±5% |
| --- | --- | --- | --- |
| Default USB Power | 80 µA ±20% | 56 kΩ ±20% (note 1: 56 kΩ ±5% inside the cable plug) | 36 kΩ ±20% |
| 1.5 A @ 5 V | 180 µA ±8% | 22 kΩ ±5% | 12 kΩ ±5% |
| 3.0 A @ 5 V | 330 µA ±8% | 10 kΩ ±5% | 4.7 kΩ ±5% |

**Table 4-28 Sink CC termination (Rd)**:

| Rd implementation | Nominal value | Can it resolve the current tier? | Maximum pin voltage |
| --- | --- | --- | --- |
| ±20% voltage clamp | 1.1 V | No | 1.32 V |
| ±20% resistor to ground | 5.1 kΩ | No | 2.18 V |
| ±10% resistor to ground | 5.1 kΩ | Yes | 2.04 V |

**The other terminations**:

| Parameter | Value | Source |
| --- | --- | --- |
| Ra (active-cable VCONN load) | **800 Ω–1.2 kΩ** | Table 4-29 |
| zOPEN (unconnected decision) | Impedance to ground ≥ **126 kΩ** (valid only below vCC-Clamp) | Table 4-30 |
| zSBUTermination (SBU open state) | ≥ **950 kΩ** | Table 4-31 |
| vCC-Clamp (CC clamp voltage) | ≥ **2.9 V** | Table 4-40 |

## 4. CC voltage windows and thresholds (Table 4-35–4-39)

**Table 4-35 Sink CC voltage (Rd ±20%, clamp ±20%)**: vRd-connected **0.249–2.181 V**; disconnect-detection threshold ≤0.248 V.

**Table 4-36 Sink CC voltage and current-tier resolution (Rd ±10%)** — vRd-USB is the old name vRd-Def (the Default tier):

| Window/threshold | Minimum (V) | Maximum (V) |
| --- | --- | --- |
| vRd-USB | 0.277 | 0.612 |
| vRd-1.5 | 0.746 | 1.164 |
| vRd-3.0 | 1.369 | 2.042 |
| vRd-connected | 0.277 | 2.042 |
| Threshold between the USB and 1.5 tiers | 0.613 | 0.745 |
| Threshold between the 1.5 and 3.0 tiers | 1.165 | 1.368 |
| Disconnect threshold | — | 0.276 |

**Table 4-37 Source CC voltage (current-source Rp)**: connect thresholds vCCCur-Rd-USB 0.261–1.32 V, -1.5 0.676–1.32 V, -3.0 0.88–2.181 V; Ra window vCCCur-Ra 0–0.115/0.233/0.428 V (USB/1.5/3.0); Rd↔Ra decision thresholds 0.116–0.260 / 0.234–0.675 / 0.429–0.879 V. Disconnect threshold = the corresponding connect threshold + vOffset (the example takes 0.25 V).

**Table 4-38/4-39 pull-up resistor Rp (@5 V / @3.3 V)**: same structure. For example, at @5 V, vCCRes-Rd-USB is 0.272–1.32 V, vCCRes-Ra-USB is 0–0.143 V, and the decision threshold is 0.144–0.271 V. At @3.3 V the vCCRes-Rd-3.0 upper limit drops to 2.003 V. The full column values are in specification §4.11.3.2.4/4.11.3.2.5.

## 5. Full debounce and timeout timer table

**Table 4-34 CC timing parameters**:

| Parameter | Minimum | Maximum | Meaning |
| --- | --- | --- | --- |
| tCCDebounce | 100 ms | 200 ms | Debounce window for deciding "connected" |
> 🔍 Adversarial spot-check (evolve #19): tCCDebounce 100–200 ms matches the Type-C R2.5 text Table 4-34 (note: the R2.5 original-table column layout was misaligned in the OCR extract; this table takes the value that is stable across revisions).

| tPDDebounce | 10 ms | 20 ms | Debounce window for deciding "disconnected" (masks PD BMC communication on CC) |
| tTryCCDebounce | 10 ms | 20 ms | Reconnect decision during a Try flow |
| tErrorRecovery | 25 ms | — | How long a self-powered port stays in ErrorRecovery (min) |
| tErrorRecovery (when the source has supplied VCONN) | 240 ms | — | Same as above, a special lower limit |
| tRpValueChange (CC is not BMC Idle) | 10 ms | 20 ms | The Sink decides that the Rp tier changed (when BMC Idle cannot be confirmed) |
| tRpValueChange (BMC Idle can be confirmed) | 0 ms | 5 ms | Same as above (fast path) |
| tSRCDisconnect | 0 ms | 20 ms | The Source detects SRC.Open (as soon as it can) |
| tNoToggleConnect | 0 ms | 5 ms | Connect-detect deadline when neither side is toggling |
| tOnePortToggleConnect | 0 ms | 80 ms | One side toggling (=dcSRC.DRP max+tDRP max+2×tNoToggleConnect) |
| tTwoPortToggleConnect | 0 ms | 510 ms | Both sides toggling (=5×tDRP max+2×tNoToggleConnect) |
| tVPDCTDD | 30 µs | 5 ms | A CTVPD detects that the Charge-Through source disconnected |
| tVPDDisable | 25 ms | — | A CTVPD stays in CTDisabled.VPD (min) |

**Table 4-33 DRP timing parameters**:

| Parameter | Minimum | Maximum | Meaning |
| --- | --- | --- | --- |
| tDRP | 50 ms | 100 ms | One Source→Sink→Source advertisement period |
| dcSRC.DRP | 30% | 70% | Fraction of the period spent advertising Source |
| tDRPTransition | 0 ms | 1 ms | Maximum time for a role switch |
| tDRPTry | 75 ms | 150 ms | Try.SRC/Try.SNK wait |
| tDRPTryWait | 400 ms | 800 ms | TryWait wait |
| tTryTimeout | 550 ms | 1100 ms | Timeout for Try.SRC failing over to TryWait.SNK |
| tVPDDetach | 10 ms | 20 ms | A DRP detects that a CTVPD was removed |

**Table 4-32 VBUS/VCONN timing parameters**:

| Parameter | Minimum | Maximum | Meaning |
| --- | --- | --- | --- |
| tVBUSON | 0 ms | 275 ms | From entering Attached.SRC until VBUS reaches the vSafe5V lower limit |
| tVBUSOFF | 0 ms | 650 ms | After the Sink is removed, the Source removes VBUS down to vSafe0V |
| tVsafe0V | 0 ms | 650 ms | In AttachWait.SRC, discharge the residual charge to vSafe0V |
| tBulkDischarge (VBUS≤21 V) | 0 ms | 275 ms | After leaving Attached.SRC, discharge VBULK until 5 V can be supplied again |
| tBulkDischarge (VBUS>21 V) | 0 ms | 700 ms | Same as above |
| tVCONNON | note 1 | 2 ms | Supply VCONN after entering Attached.SRC (note 1: it may precede VBUS) |
| tVCONNON-PA | 0 ms | 100 ms | Supply VCONN after entering Powered.Accessory |
| tVCONNOFF | 0 ms | 35 ms | Stop supplying VCONN after disconnect or after being required to |
| tSinkAdj | tRpValueChange(min) | 60 ms | The Sink adjusts current to the newly advertised tier |

**Table 4-3 VBUS Sink characteristics**: tSinkDisconnect ≤40 ms (Attached.SNK→Unattached.SNK); the vSinkDisconnect window is **0.8 V (min)–3.67 V (max, 5 V contract)**; for a PPS contract ≤5 V it is PPS_APDO_Min_Voltage×0.95; vSinkDisconnectPD=90% vSinkPD_min (contract >5 V); VBUS capacitance ≤10 µF.

## 6. Source state machine (Figure 4-12 + §4.5.2.2)

The full loop: Unattached.SRC → AttachWait.SRC → Attached.SRC → UnattachedWait.SRC → Unattached.SRC.

```mermaid
stateDiagram-v2
    [*] --> Unattached_SRC
    state "Unattached.SRC" as Unattached_SRC
    state "AttachWait.SRC" as AttachWait_SRC
    state "Attached.SRC" as Attached_SRC
    state "UnattachedWait.SRC" as UW_SRC
    state "UnorientedDebugAccessory.SRC" as UDA
    state "OrientedDebugAccessory.SRC" as ODA
    state "ErrorRecovery" as ER
    Unattached_SRC --> AttachWait_SRC: Single-pin SRC.Rd or both pins SRC.Ra, ≤tNo/tOne/tTwoPortToggleConnect
    AttachWait_SRC --> Attached_SRC: VBUS=vSafe0V and single-pin SRC.Rd held for tCCDebounce and VBULK ready
    AttachWait_SRC --> UDA: vSafe0V and both pins SRC.Rd for tCCDebounce
    UDA --> ODA: Orientation is required and has been detected (§B.2.6.1.2)
    Attached_SRC --> UW_SRC: Monitoring CC detects SRC.Open (tSRCDisconnect)\n(while supplying VCONN, or after VCONN was handed off)
    Attached_SRC --> Unattached_SRC: SRC.Open (tSRCDisconnect)\n(VCONN not supplied and not handed off)
    UW_SRC --> Unattached_SRC: VCONN discharged to vVCONNDischarge
    ER --> Unattached_SRC: tErrorRecovery expires
```

A quick look at the state requirements (§4.5.2.2.7–4.5.2.2.11):

| State | Entry requirements | Key exit conditions |
| --- | --- | --- |
| Unattached.SRC | Do not drive VBUS/VCONN; CC1/CC2 each have an independent Rp (Table 4-27) | Single-pin Rd or both-pin Ra → AttachWait.SRC; a DRP is also switched by tDRP |
| AttachWait.SRC | Do not drive VBUS/VCONN; load VBUS so it reaches vSafe0V within tVsafe0V | Single-pin Rd for tCCDebounce + VBUS=vSafe0V + VBULK ready → Attached.SRC; both-pin Rd → debug accessory; both-pin SRC.Open → Unattached.SRC |
| Attached.SRC | Orientation is decided only at entry; monitor the CC where Rd is and supply Rp; **supply VBUS within tVBUSON**, and the current must be ≥ the Rp advertisement; do not send PD before VBUS reaches vSafe5V; VCONN, if supplied, must be within tVCONNON | SRC.Open (tSRCDisconnect) → UnattachedWait.SRC (VCONN already supplied / already handed off) or Unattached.SRC; remove VBUS within ≤tVBUSOFF |
| UnattachedWait.SRC | Wait for its own VCONN to discharge | VCONN<vVCONNDischarge → Unattached.SRC |
| Try.SRC | Rp on both pins; do not drive VBUS/VCONN | Single-pin Rd for tTryCCDebounce → Attached.SRC; no Rd for tDRPTry and VBUS=vSafe0V, or tTryTimeout → TryWait.SNK |
| TryWait.SNK | Rd on both pins | VBUS detected within (or after) tCCDebounce → Attached.SNK; both pins SNK.Open for tPDDebounce → Unattached.SNK |

## 7. Sink state machine (Figure 4-13 / 4-14 + §4.5.2.2)

```mermaid
stateDiagram-v2
    [*] --> Unattached_SNK
    state "Unattached.SNK (including dead battery)" as Unattached_SNK
    state "AttachWait.SNK" as AttachWait_SNK
    state "Attached.SNK" as Attached_SNK
    state "DebugAccessory.SNK" as DSNK
    state "Unattached.Accessory" as UA
    state "AttachWait.Accessory" as AWA
    state "Powered.Accessory" as PA
    state "Unsupported.Accessory" as USA
    state "Try.SNK" as TSNK
    Unattached_SNK --> AttachWait_SNK: SNK.Rp on either pin, ≤tNo/tOne/tTwoPortToggleConnect
    AttachWait_SNK --> Attached_SNK: Single-pin SNK.Rp for tCCDebounce and VBUS detected
    AttachWait_SNK --> DSNK: Both pins SNK.Rp for tCCDebounce and VBUS detected
    AttachWait_SNK --> Unattached_SNK: Both pins SNK.Open held for tPDDebounce
    Attached_SNK --> Unattached_SNK: VBUS<vSinkDisconnect, ≤tSinkDisconnect(40ms)
    DSNK --> Unattached_SNK: VBUS gone
    TSNK --> Attached_SNK: Single-pin Rp for tTryCCDebounce and VBUS\notherwise tDRPTryWait→Unsupported.Accessory
    UA --> AWA: One pin SRC.Ra and the other pin SRC.Rd
    AWA --> PA: Rd+Ra both present for tCCDebounce (VPA)
    AWA --> Unattached_SNK: SRC.Open on either pin for tCCDebounce
    PA --> Unattached_SNK: Monitoring CC detects SRC.Open
```

| State | Entry requirements | Key exit conditions |
| --- | --- | --- |
| Unattached.SNK | Do not drive VBUS/VCONN; CC1/CC2 each have an independent Rd (Table 4-28); a dead-battery device powers up in this state | SNK.Rp on either pin → AttachWait.SNK; a USB 2.0-only device that does not support accessories/PD may go straight to Attached.SNK because of VBUS |
| AttachWait.SNK | Rd on both pins; a SuperSpeed device should delay enable until it is connected in Attached.SNK (to avoid a legacy mis-connect as USB 2.0) | Single-pin Rp for tCCDebounce + VBUS → Attached.SNK; both pins Open for tPDDebounce → Unattached.SNK; both pins Rp + VBUS → DebugAccessory.SNK; a DRP with a strong Source preference → Try.SRC |
| Attached.SNK | Orientation is decided at entry; keep Rd only on the CC where Rp is; do not supply VCONN by default | VBUS<vSinkDisconnect and not in PR_Swap/hard reset → Unattached.SNK (≤tSinkDisconnect); it may also watch CC<vRd-USB for tPDDebounce to decide open; on PR_Swap, receiving PS_RDY → go directly to Attached.SRC |
| Powered.Accessory | Source VCONN on the unused CC (within tVCONNON-PA); act as PD Source/DFP; do not drive VBUS | SRC.Open → Unattached.SNK; not a VPA/VPD → Try.SNK; Alt Mode timeout (tAMETimeout) → Unsupported.Accessory |

## 8. DRP and the Try mechanism (Figure 4-15–4-17)

- **Simple DRP (Figure 4-15)**: Unattached.SRC/SNK flip on the tDRP period (dcSRC.DRP duty cycle 30–70%). Each side runs its own AttachWait→Attached loop. When PR_Swap completes, Attached.SRC→Attached.SNK (PS_RDY received) or Attached.SNK→Attached.SRC (after Accept), and the data role and the VCONN supplier stay unchanged.
- **Try.SRC (Figure 4-16, strong Source preference)**: when AttachWait.SNK would have entered Attached.SNK, it enters Try.SRC instead (Rp on both pins). Single-pin Rd detected within tTryCCDebounce → Attached.SRC; otherwise tDRPTry/tTryTimeout → TryWait.SNK (Rd on both pins, wait for VBUS → Attached.SNK).

```mermaid
flowchart TB
    AW["AttachWait.SNK<br/>would have entered Attached.SNK"]
    TRY["Try.SRC<br/>both CC pins switched to Rp"]
    Q1(["Within the debounce window<br/>is only one pin Rd?"])
    SRC["Attached.SRC"]
    WAIT["TryWait.SNK<br/>both pins back to Rd, wait for VBUS"]
    SNK["Attached.SNK"]
    AW -->|"strong Source preference"| TRY --> Q1
    Q1 -->|"yes"| SRC
    Q1 -->|"no, waited until timeout"| WAIT
    WAIT -->|"VBUS seen"| SNK
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class AW,TRY,WAIT,SRC,SNK state
    class Q1 decision
```

The figure above expands only Figure 4-16. The debounce timer's name is tTryCCDebounce, and the timeouts are tDRPTry / tTryTimeout. The values are in the timer table above; milliseconds are not written again here. Try.SNK is the mirror; see the next item.
- **Try.SNK (Figure 4-17, strong Sink preference)**: AttachWait.SRC enters Try.SNK instead (Rd on both pins). It waits tDRPTry first, then monitors. Single-pin Rp for tTryCCDebounce + VBUS → Attached.SNK; otherwise no Rp within tDRPTryWait → TryWait.SRC.
- The result of two DRPs connecting is not determined (either side may enter AttachWait.SRC/SNK). Try.SRC/Try.SNK may be used only once on the initial connection, and a port enables only one of them at a time (§4.5.1.4.1). Recommended configurations are in specification Table 4-12.

## 9. VBUS/VCONN power timing

| Event | Requirement | Source |
| --- | --- | --- |
| Source enables VBUS | Within **tVBUSON (≤275 ms)** after entering Attached.SRC, reach the vSafe5V lower limit; do not start PD before vSafe5V is reached | §4.5.2.2.9.1 + Table 4-32 |
| Supply VCONN | Within **tVCONNON (≤2 ms)** after entering Attached.SRC, supply at least the minimum valid VCONN voltage (Table 4-5); it may precede VBUS (Table 4-32 note 1) | Table 4-32 |
| VCONN_Swap | **Make before break**, so the cable never loses power; the side taking over supplies within tVCONNON, and the side leaving stops within tVCONNOFF (≤35 ms) | §4.5.2.2.9.1 |
| Remove VBUS | Within **tVBUSOFF (≤650 ms)** after leaving Attached.SRC, reach vSafe0V; a VPD-only case may remove VBUS while still in Attached.SRC | §4.5.2.2.9.2 |
| Sink-side disconnect | Within **tSinkDisconnect (≤40 ms)** after VBUS<vSinkDisconnect, return to Unattached.SNK | Table 4-3 |
| Residual-voltage discharge | In AttachWait.SRC, a load brings VBUS to vSafe0V within tVsafe0V (≤650 ms) | §4.5.2.2.8.1 |

## 10. Audio-accessory and Debug-accessory detection

- **Audio Accessory mode is deprecated**: the R2.5 (2026-03) release note states explicitly "deprecating the Audio Adapter Accessory Mode and replacing it with the Liquid Corrosion Mitigation Mode" (§A). The Ra/Ra combination (the historical detection signature of an audio accessory) now maps to **liquid-corrosion mitigation mode**. In Table 4-11 the Source behavior of that mode still keeps "Reconfigure for analog audio" — that is, the analog-audio path was folded into the corrosion-mitigation state machine. In older revisions (≤R2.4) states such as AudioAccessory.SRC have been removed from the state diagrams.
- **Debug Accessory mode (§B)**: the signature is **Rd/Rd**. Source side: AttachWait.SRC detects both pins SRC.Rd for tCCDebounce → UnorientedDebugAccessory.SRC (supply VBUS, Rp on both pins, do not supply VCONN) → when orientation is needed, detect it through §B.2.6.1.2 → OrientedDebugAccessory.SRC (only then may PD be started). SRC.Open on either pin exits. Sink side: both pins SNK.Rp for tCCDebounce + VBUS → DebugAccessory.SNK (Rd on both pins); exit when VBUS disappears. The specification notes that this mode is for debug only and must not be used for commercial-product interoperation.
- **VCONN-powered accessories (VPA/VPD)**: the signature is **Rd+Ra** (one pin SRC.Rd, the other pin SRC.Ra) → Powered.Accessory. VCONN is supplied within tVCONNON-PA (≤100 ms). When only VCONN is supplied, an Alt Mode must be negotiated; if no mode is entered before tAMETimeout, the source end removes VCONN (§E).

## 11. Legacy and non-compliant adapters

Legacy cables/adapters from Type-C to Standard-A/B/Micro-B advertise current with Rp inside the plug (Table 4-27 note 1 requires 56 kΩ ±5% inside the plug, to tolerate cable IR drop). A legacy host supplies only VBUS and has no CC logic. If a Sink enables SuperSpeed as soon as it detects VBUS in AttachWait.SNK, it mis-connects as USB 2.0 on a legacy host, so the specification recommends delaying the connection until Attached.SNK (§4.5.2.2.4.1). Non-compliant chargers on the market may falsely mark the Rp tier or wire CC straight through to VBUS. The Sink should decide from the measured Table 4-36 threshold windows and fall back to drawing the Default tier (§4.5.3 interoperability behavior).

## Related nodes

- [02 USB Type-C in detail](02-USBType-C详解.md): the introductory narrative of CC/Rp/Rd/VCONN
- [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md): the PD protocol-layer state machines (PE_SRC/PE_SNK) and the negotiation flow
- [08 USB PD full message tables](08-USBPD消息全表.md): PD message numbers and data-object bit fields
- [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md): the E-marker that VCONN powers, and Alt Mode (where Powered.Accessory goes)
- ../10-树干-USB核心/09-集线器与连接管理.md: upper-layer handling of connect/disconnect events
- ../70-枝干-调试测试与安全/: Type-C compliance testing (CTS) verification of the timers in this article
- ../80-参考资料/README.md: the USB-TypeC-Spec-2.5-2026.zip cache (the source of every number in this article)

## Appendix: the R2.5 liquid-corrosion mitigation mechanism (Liquid Corrosion Mitigation, Appendix A)

The main reason R2.5 removed Audio Accessory mode is **electrolytic corrosion**: a headset or liquid residue applies a DC bias on the CC pins and, over time, forms electrical corrosion (Appendix A.1 explains it with an electrolytic-corrosion example figure). Essentials of the mitigation mechanism:

- **How it is entered**: defined as alternative accessory behavior in the Appendix A state set of the Source/Sink state machines (the former AudioAccessory place);
- **Three liquid-detection methods** (A.3): Liquid Measurement (direct measurement), **Pulsed Measurement** (drive a current pulse and measure the response), and **Impedance Measurement**;
- **Detection pins** (A.4): reuse the CC pins in the connector (and VCONN/SBU, depending on the implementation) for liquid probing;
- Engineering meaning: when a new design is implemented to R2.5, the dual-Ra detection branch no longer enters audio mode — compatibility with old adapters has to be handled at the product layer.
