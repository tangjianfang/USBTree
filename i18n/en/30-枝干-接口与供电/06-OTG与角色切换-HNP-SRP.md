---
title: "USB OTG and role switching: SRP / HNP / ADP"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/06-OTG与角色切换-HNP-SRP.md
---
# USB OTG and role switching: SRP / HNP / ADP

> 🌳 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Sibling links: [01 Connector form evolution](01-接口形态演进.md) ｜ [02 USB Type-C in detail](02-USBType-C详解.md) ｜ [03 BC 1.2 and proprietary fast charge](03-BC1.2与专有快充.md) ｜ [04 USB PD protocol](04-USBPD协议.md) ｜ [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md) ｜ Trunk: ../10-树干-USB核心/ ｜ High-speed evolution: ../40-枝干-高速演进/
> Spec-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

USB OTG (On-The-Go) is a supplement to USB 2.0. It was the first specification that lets one device switch dynamically between **host** and **peripheral**: when a USB drive is plugged in, the phone is the host; when it is connected to a PC, the phone is the peripheral. For that, OTG defines three mechanisms — **SRP** (Session Request Protocol: the B-device requests a powered session), **HNP** (Host Negotiation Protocol: swap the host role without replugging), and, in OTG 3.x, **ADP** (Attach Detection Protocol: detect an attach while VBUS is off). In the Type-C + PD era most of them were replaced by DRP/PR_Swap/DR_Swap, but they are still the mainstream solution in embedded cases with no PD controller.

## 1. OTG version evolution: 1.x → 2.0 → 3.0

| Version | Base specification | Key content |
| --- | --- | --- |
| OTG 1.0 (December 2001) | USB 2.0 | First definition of A/B devices, SRP, HNP, and the Mini-AB receptacle |
| OTG 1.2 / 1.3 (about 2005/2006) | USB 2.0 | Refined timing and error handling (the exact revision points are in the specification text) |
| OTG 2.0 (2012) | USB 2.0 (including L1 LPM) | Switched to the Micro-AB receptacle; brought in the **Embedded Host** concept and the **TPL** (Targeted Peripheral List); the SRP/HNP timing in this article follows that revision |
| OTG 3.x | USB 3.x | Aimed at SuperSpeed devices; introduced **ADP** (attach detection while VBUS is fully off); bcdOTG feature bits extended |

> Embedded Host: a host with no replaceable cable, using a fixed/standard A receptacle. It declares support only for target peripherals on the TPL, and does not have to implement the full A/B dual-role logic. Years and revision detail of each version follow the usb.org document page.

## 2. A-device and B-device: the plug decides the role

| Attribute | A-device | B-device |
| --- | --- | --- |
| Default role | **Host** | **Peripheral** |
| VBUS | **Power supplier** (applies VBUS when the session starts) | Power consumer (may request a session through SRP) |
| Plug/receptacle | Micro-A plug ↔ **Micro-AB** receptacle | Micro-B plug ↔ Micro-B receptacle |
| ID pin | Grounded inside the plug → identified as A | Floating inside the plug → identified as B |
| Typical form | A phone, the small-host end of an OTG adapter | A USB drive, a keyboard, another phone |

Key points:

- The role decision happens at the **moment of connection** (by looking at the ID pin). During the session, **HNP** can swap the host role, but **VBUS is always supplied by the A-device** — OTG 2.0 swaps only the data role, not the power role;
- The VBUS supply floor of an OTG A-device is only **8 mA** (a standard host is 100/500 mA). This was set on purpose so a battery device can save power and stay small. When the B-device needs high current, it negotiates from the descriptor after enumeration;
- When two OTG devices connect (for example two phones), the Micro-AB receptacles at the two ends have their initial A/B decided by the plug type at each end of the cable. **The cable itself** (Micro-A to Micro-B) freezes the role assignment.

## 3. The Micro-AB receptacle and the ID pin

A Micro-AB receptacle accepts both a Micro-A plug and a Micro-B plug, distinguished by pin 5, **ID**:

| Parameter | Value (per the specification; implementation is in the electrical table) | Description |
| --- | --- | --- |
| Micro-A plug | ID grounded through **RA_ID (on the order of ≤10 Ω)** | Declares "I am the A-device" |
| Micro-B plug | ID **floating** | Declares "I am the B-device" |
| Internal receptacle pull-up | R_IDP (about 100 kΩ, pulled up to the 3.3 V order of magnitude) | Reads high when no plug is present |
| Decision threshold | VIDL ≈ 0.8 V: **below is A, above is B** | Decide after debounce |

```mermaid
flowchart LR
    ID["ID pin level"] -->|"below VIDL, about 0.8 V"| A["Identified as A-device: default host + VBUS on"]
    ID -->|"above VIDL, floating"| B["Identified as B-device: default peripheral + wait for VBUS"]
    ID -->|"no plug, stays high"| N["No connection: an A/AB receptacle may start ADP probing"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class ID,A,B,N state
```

## 4. SRP: the B-device requests a powered session

After the session ends (A turns VBUS off), B must **request a session** if it wants to work. SRP is two independent pulses. A may respond when it detects **either** pulse:

| Stage | Action | Parameter |
| --- | --- | --- |
| ① Data-line pulse (Data Line Pulsing) | B turns on its own data-line pull-up: a full-speed device pulls **D+**, a low-speed device pulls **D−**, for **5–10 ms** | The pulse-width interval is specified (compliance test E22 measures this interval) |
| ② VBUS pulse (VBUS Pulsing) | B charges VBUS with a weak current source, **at least to about 2.1 V** (the A-side detection threshold; the specification records it as a parameter of the VA_SRP_DET class), but it is not allowed to charge above a valid VBUS (to avoid being mistaken for an existing supply) | Weak charging; it cannot pull a heavy load |
| Preconditions | Before B starts, it must confirm the session has really ended: **VBUS is below the session-end threshold** (an implementation value in the interval of about 0.8–2 V) and the data lines have stayed in SE0 for a while (the specification b_se0_srp condition) | Exact timer names and values are in the specification text |
| Core timers (evolve #26, extracted from the OTG 2.0 v1.1a timer table) | TA_AIDL_BDIS=200 ms (A-Idle→B-Detach; on timeout A may end the session); TA_BDIS_ACON≤100 ms (A becomes the controller after detecting SE0); TB_ASE0_BRST≥155 ms; TA_WAIT_BCON≥1.1 s; TA_BCON_SDB_WIN typical 1.75 s | Values in ms; source OTG 2.0 §5.3.1/§5.2.1 |
| Failure handling | If A does not respond, B gives up and must **wait until VBUS has fully discharged** below the session-end threshold before it may retry | Prevents residual voltage from making A decide wrongly |

```mermaid
sequenceDiagram
    autonumber
    participant B as B-device (peripheral by default)
    participant A as A-device (host/power supplier by default)
    Note over A,B: Session-ended state: VBUS is off and discharged, data lines in SE0
    B->>B: Wait until VBUS is below the session-end threshold and SE0 is satisfied
    B->>A: ① Data-line pulse: D+ pull-up for 5–10 ms (a low-speed device uses D-)
    B->>A: ② VBUS pulse: weak charge to ≥ about 2.1 V
    A->>A: Either pulse detected; decide to accept the session
    A->>B: ③ Apply VBUS (a_wait_vrise, minimum 8 mA supply capability)
    B->>B: VBUS reaches a valid value → enter b_peripheral
    A->>B: ④ USB reset + enumeration (A=host, B=peripheral)
```

Implementation note: the A side commonly uses comparators to monitor the D+ level and the VBUS level separately. The B side's VBUS-pulse capability is limited by its own capacitance — **a large capacitor on VBUS will not charge to the threshold, and a capacitor that is too small will not hold the pulse**. A PHY (devices of the ISP1362 or TUSB1210 class) usually has a dedicated current source and detection circuit built in.

## 5. HNP: a host-role swap without replugging

HNP lets "the B peripheral temporarily become the host" (for example, a phone reads a USB drive and is then read by a PC in the other direction). **VBUS stays up** the whole time. Preconditions:

1. B's **OTG descriptor** declares HNP support (see section 6);
2. When A (the host) enumerates B, it sends `SET_FEATURE(a_hnp_support)` to say "A supports HNP";
3. When A is willing to yield, it sends `SET_FEATURE(b_hnp_enable)` to **authorize** B to start the swap;
4. A suspends the bus (suspend; **VBUS must be kept**).

### 5.1 OTG-related Feature Selectors (USB 2.0 Chapter 9)

| Value | Name | Direction | Meaning |
| --- | --- | --- | --- |
| 3 | `b_hnp_enable` | A→B | Authorize B to become host after suspend |
| 4 | `a_hnp_support` | A→B | Tell B: this A-device supports HNP |
| 5 | `a_alt_hnp_support` | A→B | Tell B: A supports HNP on **another port** (the hint when B is connected through a hub) |

### 5.2 Full-speed HNP timing in full (pull-up ownership switched per the specification)

At full speed (FS), the physical mark of the peripheral identity is "**who has the pull-up resistor connected on D+**" (the host side is a pull-down). HNP is essentially two handovers of that pull-up. A high-speed (HS) device already falls back to FS signaling after suspend, so the flow is the same. See specification §6.6 for detail.

```mermaid
sequenceDiagram
    autonumber
    participant A as A-device (current host)
    participant B as B-device (current peripheral, b_hnp_enable already received)
    A->>B: SET_FEATURE(a_hnp_support)<br/>→ SET_FEATURE(b_hnp_enable)
    A->>A: Suspend the bus (VBUS kept)
    B->>B: Wants to become host: turn off its own D+ pull-up
    Note over A,B: Bus SE0 (A's pull-down is still present), VBUS is up → this is an HNP request, not an unplug
    A->>A: SE0 persisting in the suspended state → accept the swap:<br/>turn on its own D+ pull-up (A becomes the peripheral, presenting J)
    B->>B: Detect D+ high (J) → A<br/>has taken the peripheral place; B switches to host (pull-up changed to pull-down)
    B->>A: After USB reset (SE0 ≥ 10 ms), enumerate A
    Note over A,B: B=host, A=peripheral; VBUS is still supplied by A
    B->>B: Finished → B suspends the bus
    A->>A: Wants to return as host: turn off its own D+ pull-up → bus SE0
    B->>B: Detect SE0 in the suspended state (VBUS up) →<br/>turn on its own D+ pull-up (back to peripheral, J state)
    A->>A: Detect D+ high → resume as host: send reset / restart SOF
```

| Step | Decision condition | Specification hint |
| --- | --- | --- |
| B turns the pull-up off → SE0 | SE0 on the A side lasts longer than the ordinary device-disconnect threshold (on the order of about 2.5 µs) **and VBUS is up** | SE0 alone is confused with an unplug; VBUS is what distinguishes them |
| A turns the D+ pull-up on | A must finish the role switch within the specified time, or B times out and gives up (the related timeout parameters are in the specification text) | Each timeout timer is in the specification HNP timing table |
| B sends reset | B is already the host, and runs a standard reset + enumeration on the new peripheral A | Reset duration is the same as USB 2.0 (≥10 ms) |

## 6. The OTG descriptor and the bcdOTG feature bits

The OTG descriptor exists only on **the B-device acting as a peripheral**. A reads it during enumeration with a standard `GET_DESCRIPTOR` (type 9):

| Offset | Field | Size | Value |
| --- | --- | --- | --- |
| 0 | bLength | 1 | **5** |
| 1 | bDescriptorType | 1 | **9** (OTG) |
| 2 | bcdOTG | 2 | High byte = version number (02h for the 2.0 supplement, 03h for 3.x); low byte is the feature bits |

Feature bits in the low byte of bcdOTG (the ADP bit is meaningful only from OTG 3.x on):

| Bit | Feature | Meaning |
| --- | --- | --- |
| bit0 | SRP support | The B-device can send SRP / the A-device can detect SRP |
| bit1 | HNP support | Both sides can perform an HNP role swap |
| bit2 | ADP support | Defined from OTG 3.0 on; supports attach detection with VBUS off |

## 7. ADP: attach detection while VBUS is off (OTG 3.0)

SRP depends on B being able to charge VBUS. In a case where VBUS is fully off and both sides are asleep (for example a SuperSpeed device under OTG 3.x), detection has to run in **reverse**:

- **The A/DRP side probes actively**: it periodically discharges VBUS to 0, then stops discharging and watches. If a device on the far side has a **VBUS pull-up/current source** attached, VBUS is pulled high past the probe threshold (the specification ADP parameter, typically sub-volt; see the specification text), and that is decided as "something is attached";
- If there is no device on the far side, VBUS stays at 0, and sleep polling continues;
- Only under ADP does it become time to turn VBUS on and run a normal session. What it replaces is the "VBUS pulse" segment of SRP. The cost is that the A side must wake periodically.

| Comparison | SRP (OTG 2.0) | ADP (OTG 3.x) |
| --- | --- | --- |
| Initiator | B-device | A/DRP device (the probing side) |
| Physical means | B pulls a data line + charges VBUS | After discharging, the probing side watches whether the far side pulls VBUS up |
| VBUS state | VBUS already off; B charges weakly | VBUS fully off; the probing side observes for an instant |

## 8. OTG state-machine outline (selected core states)

The following is a simplified excerpt of the OTG 2.0 state machine (the full states, transition conditions, and variables such as a_bus_req/b_bus_req follow the state-machine chapter of the specification):

```mermaid
stateDiagram-v2
    [*] --> a_idle: ID grounded, identified as A
    a_idle --> a_wait_vrise: a_bus_req (for example, in response to SRP)
    a_wait_vrise --> a_wait_bcon: VBUS reaches a valid value
    a_wait_vrise --> a_wait_vfall: Rise failed / timed out
    a_wait_bcon --> a_host: B connection detected
    a_wait_bcon --> a_wait_vfall: Timeout, no connection
    a_host --> a_suspend: Host suspends the bus
    a_suspend --> a_peripheral: HNP: B takes over as host
    a_suspend --> a_host: B requests resume / role switch-back
    a_host --> a_vbus_err: VBUS abnormal
    a_vbus_err --> a_wait_vfall: Error path
    a_peripheral --> a_suspend: Suspended again, managed by the B host
    a_wait_vfall --> a_idle: VBUS discharge finished
```

```mermaid
stateDiagram-v2
    [*] --> b_idle: ID floating, identified as B
    b_idle --> b_srp_init: b_bus_req and the SE0 condition is met
    b_srp_init --> b_wait_acon: Both pulses have been sent
    b_wait_acon --> b_peripheral: VBUS valid (session accepted)
    b_wait_acon --> b_idle: Timeout (must wait for discharge before retry)
    b_idle --> b_peripheral: VBUS detected directly (passive power consumer)
    b_peripheral --> b_host: HNP: take over as host after authorization
    b_host --> b_peripheral: Role switch-back
```

## 9. Mapping in the Type-C era: where the OTG concepts went

| OTG 2.0 concept | OTG mechanism | Type-C + PD counterpart | Notes |
| --- | --- | --- | --- |
| A-device (default host + power) | ID grounded | DFP + Source (Rp pull-up) | The CC resistor can declare the role; no ID pin is needed |
| B-device requests power | Two SRP pulses | Attach detection + PD Request | Under Type-C, insertion is detected by Rp/Rd; SRP disappears |
| Host-role yield | HNP (suspend + SE0 + pull-up handover) | PD **DR_Swap** (data role swap) | Neither needs a replug |
| — (OTG has no such capability) | — | PD **PR_Swap** (power role swap) | In the OTG era VBUS always belonged to A; only PD can swap it |
| A/B negotiate a preference | Application-layer convention | DRP toggling (tDRP, about 50–100 ms) + **Try.SRC/Try.SNK** | The modern solution to "who is in charge" |
| Detect an attach | ADP / SRP | CC-wire connection detection (a native Type-C specification capability) | Type-C always has CC detection, so the problem is naturally simpler |

What OTG is still worth:

1. **An embedded host with no PD controller**: an MCU USB OTG peripheral (such as STM32 OTG_FS/HS) + a Micro-AB/adapter receptacle implements a "phone reads a USB drive" host with no extra chip;
2. The old micro-USB ecosystem where **BC 1.2/proprietary fast charge coexist** (see [03 BC 1.2 and proprietary fast charge](03-BC1.2与专有快充.md));
3. A **conceptual base** for understanding PD role swaps (PR_Swap/DR_Swap/FR_Swap) — the state-machine idea is the same lineage.

## 10. Common problems when debugging OTG

| Symptom | Root cause | Check/action |
| --- | --- | --- |
| B sent SRP, and A does not power up | The A-side comparator threshold does not match B's pulse: VBUS does not charge to about 2.1 V (the load capacitance on the B side is too large), or the data pulse is shorter than 5 ms | Scope both pulses; check the PHY detection registers |
| VBUS rises slowly / undervoltage | A promises only 8 mA; cable drop + capacitive load means a valid VBUS (about 4.4 V) is not reached | Add soft-start current limiting; check timeouts of the a_wait_vrise class |
| A/B identification is reversed | Missing ID pull-up, wrong VIDL threshold configuration, poor plug contact | Measure the ID voltage; add debounce |
| B can never become host | The A protocol stack did not read the OTG descriptor and did not send `b_hnp_enable`; or it turned VBUS off as a side effect of suspend (HNP requires VBUS to be kept) | Capture the SET_FEATURE requests; check the suspend policy |
| SE0 in the suspended state is judged as an unplug | The decision looked only at SE0 and did not combine it with VBUS being present | An HNP request = SE0 persisting + VBUS valid; both are required |
| Both sides request the role at once | The arbitration and fallback timing required by the specification was not implemented | Implement the state machine strictly, and watch the switch-back direction |
| SRP cannot be sent again after disconnect | VBUS discharge is incomplete; the residue is above the session-end threshold | Check the discharge resistor and timing of the a_wait_vfall class |

## Related nodes

- [01 Connector form evolution](01-接口形态演进.md): how the Mini/Micro-AB receptacle form evolved
- [02 USB Type-C in detail](02-USBType-C详解.md): Rp/Rd and DRP toggling, the modern replacement for the ID pin
- [03 BC 1.2 and proprietary fast charge](03-BC1.2与专有快充.md): the power-negotiation scheme of the same era as OTG
- [04 USB PD protocol](04-USBPD协议.md) and [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md): how PR_Swap/DR_Swap replaced SRP/HNP
- ../10-树干-USB核心/08-枚举流程与标准请求.md: the SET_FEATURE/GET_DESCRIPTOR mechanism
- ../10-树干-USB核心/10-电源管理与挂起唤醒.md: the bus-state basis of suspend and resume
- ../10-树干-USB核心/09-集线器与连接管理.md: connection detection and disconnect decision (SE0 threshold)
- ../40-枝干-高速演进/01-USB3x与SuperSpeed.md: the high-speed specification that OTG 3.x depends on
