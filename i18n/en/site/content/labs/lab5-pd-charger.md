---
title: Lab5 · USB PD Sink
description: "Two routes to a PD Sink: a CH224 decoy chip that takes power with no code, or an FUSB302 TCPC plus a hand-written PE_SNK state machine; a firmware↔production-test telemetry contract and the timing constants are attached."
level: 3
---

:::caution[Implementation depth: skeleton + contract]
Directory [labs/lab5-pd-charger](labtree:labs/lab5-pd-charger) · usb-labs @ `c990292`. `pe_sink.c` implements only the basic negotiation of a Fixed PDO; **Hard Reset recovery, PPS/APDO, EPR, and Chunking are not done**. For production, refer to Linux `drivers/usb/typec/tcpm/` (including the production-grade `fusb302.c`).
:::

## What it demonstrates

Make a device **negotiate a 9 V (or another step) power contract** from a Type-C supply, and spit the state out to the production-test tool as telemetry lines in a fixed format.

| Route | Part | Amount of code | Suited to |
|---|---|---|---|
| A | WCH CH224K/M/Q decoy chip | GPIO/resistor step select, or I²C status read | A product that only needs to take power (a soldering iron, a light strip, a small fan) |
| B | onsemi FUSB302 TCPC + MCU | An I²C driver + a hand-written policy engine | A product that must understand the protocol, or that needs to change voltage dynamically |

## Architecture (route B)

```mermaid
flowchart TB
  dpm["Application / DPM<br/>pe_sink_request_voltage(mv, ma)"] --> pe
  subgraph pe["pe_sink.c · PE_SNK state machine"]
    direction LR
    s1["Startup"] --> s2["Wait_for_Capabilities<br/>tTypeCSinkWaitCap 260 ms"]
    s2 --> s3["Evaluate_Capability<br/>pick the closest Fixed PDO"]
    s3 --> s4["Select_Capability<br/>send RDO, wait for Accept ≤30 ms"]
    s4 --> s5["Transition_Sink<br/>wait for PS_RDY ≤550 ms"]
    s5 --> s6["Ready<br/>explicit contract"]
    s4 -. timeout .-> hr["Hard_Reset (resets the state machine only)"]
  end
  pe --> tcpm["fusb302.c · TCPM interface<br/>I²C · CC measurement · FIFO send/receive"]
  tcpm --> hw["FUSB302<br/>BMC PHY · GoodCRC · automatic retry"]
  pe --> tel["telemetry.c<br/>cc_state / contract_v / contract_i / vbus_v"]
  tel -- "CDC/debug serial · key=value" --> ut["usbtest pd backend"]
```

## Key code paths

| File | What it does | Matching concept |
|---|---|---|
| [pe_sink.c · states and timers](labsrc:labs/lab5-pd-charger/firmware/src/pe_sink.c#L25-L84) | State names aligned with the specification `PE_SNK_*`; the tSinkWaitCap / tSenderResponse / tPSTransition constants and their specification windows | [PD in depth: state machines and the full message table](page:30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md) |
| [pe_sink.c · step selection and RDO](labsrc:labs/lab5-pd-charger/firmware/src/pe_sink.c#L118-L167) | Walk Source_Capabilities looking only at Fixed PDOs (B31:30=00), and pick the one closest to the requested voltage; the RDO has no voltage, only an ObjPos pointing at a PDO | [USB PD protocol](page:30-枝干-接口与供电/04-USBPD协议.md) · [full PD message table](page:30-枝干-接口与供电/08-USBPD消息全表.md) |
| [pe_sink.c · receive and advance](labsrc:labs/lab5-pd-charger/firmware/src/pe_sink.c#L180-L335) | `pe_sink_on_rx()` advances the state by message type; `pe_sink_run()` handles timeouts | — |
| [fusb302.c](labsrc:labs/lab5-pd-charger/firmware/src/fusb302.c#L96-L330) | Init, CC1/CC2 measurement and Rp-level judgment, TX FIFO send, RX FIFO receive | [Type-C state machine and CC timing](page:30-枝干-接口与供电/09-TypeC规范级-状态机与CC时序.md) |
| [ch224_example.c](labsrc:labs/lab5-pd-charger/firmware/src/ch224_example.c#L55-L120) | CH224K selects the step by the CFG pin level, CH224M/Q read status over I²C, and the PG pin decides success | [Type-C in detail](page:30-枝干-接口与供电/02-USBType-C详解.md) |
| [telemetry_contract.h](labsrc:labs/lab5-pd-charger/firmware/src/telemetry_contract.h) | Telemetry contract v1: four key names “add only, never change”, collected by the production test inside a 2 s window | — |

## Build and run

The source is not bound to a particular MCU: the platform layer only has to provide I²C read/write and a millisecond tick. The telemetry part can be self-checked on the host:

```bash
cd labs/lab5-pd-charger/firmware/src
cc -DHOST_TELEMETRY_SELFTEST telemetry.c -o tel && ./tel
# cc_state=Attached.SNK
# contract_v=9.00 …
```

Protocol comparison: [capture/PD negotiation frame sequence.md](labsrc:labs/lab5-pd-charger/capture/PD协商帧序列.md). `run_pd_negotiation.py` in [usbsim](page:labs/usbsim) can also show one complete negotiation round in pure software.

## Production-test plan

[host/autotest.yaml](labsrc:labs/lab5-pd-charger/host/autotest.yaml): CC attach → a 5 V contract → after sending `req 9`, a 9 V contract → VBUS measured at 9 V ± 0.25 V.
