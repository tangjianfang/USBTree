---
id: 03-ltssm
module: hs-usb3
title: Episode 3. LTSSM from Polling to U0
cover: LTSSM
sources:
  - 40-枝干-高速演进/01-USB3x与SuperSpeed.md
  - 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
  - 90-附录/03-时序参数全表.md
---
# Episode 3. LTSSM from Polling to U0

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB 3.x and the LTSSM. This is episode three, the last one.
- The LGOOD and credits from last time only run in U0.
- This time: how the link gets into U0, and where it lands when it cannot.

### You will learn

- Twelve link states fall into four groups: operational, training, test, and error or disabled.
- Only U0 can carry packets. U1, U2, and U3 are deeper and deeper power saving.
- The Polling.LFPS timeout is 360 milliseconds.
- The Polling.Idle timeout is 2 milliseconds.
- These timers may run up to 50 percent longer than the table, never shorter.
- eSS.Inactive needs software to step in. eSS.Disabled can turn SuperSpeed off,
- leaving only USB 2.0.

### Chapter: Twelve states in four groups

```diagram
caption: 训练成功才到 U0。失败可以落到检测、禁用或错误
caption_en: Training reaches U0. Failure can fall back to detect, disabled, or inactive.
mermaid: |
  flowchart TB
  Det["Rx.Detect"]:::hw
  Pol["Polling"]:::state
  U0["U0"]:::host
  Bad["eSS.Inactive"]:::os
  Off["eSS.Disabled"]:::note
  Det --> Pol --> U0
  Pol --> Bad
  Pol --> Off
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- Section 7.5: the link training and status state machine has twelve link states.
- The four operational ones are U0, U1, U2, and U3.
- In U0 the link is enabled. It may be moving packets, or it may be idle.
- U1 moves no packets, and the link connection can be shut off to save power.
- U2 saves more than U1, and takes longer to exit.
- U3 is link suspend, the deepest power saving.
- The four training states are Rx.Detect, Polling, Recovery,
- and Hot Reset.
- The two test states are Loopback and Compliance.
- That leaves two. eSS.Inactive is an error state that needs software.
- eSS.Disabled shuts off the SuperSpeed connection, and the link can work on USB 2.0 instead.
- Version 3.0 called it SS.Inactive. Version 3.2 renamed it eSS.Inactive.
- Both names mean the same error state.

### Chapter: From finding the partner to finishing training

- After power-up, the starting point is Rx.Detect. Here the port checks for a SuperSpeed partner.
- Table 7-12: a downstream port's quiet timeout is 12 to 120 milliseconds, then it detects again.
  朗读：Table 7 dash 12: a downstream port's quiet timeout is 12 to 120 milliseconds, then it detects again.
- For an upstream port, that quiet timeout is just 12 milliseconds.
- Once a partner is found, the link enters Polling. Both sides train, align, and get ready.
- The Polling.LFPS timeout is 360 milliseconds.
- On timeout the link can go to Compliance, back to Rx.Detect,
- into eSS.Disabled, or into eSS.Inactive.
- SuperSpeedPlus also has a shorter step:
- the timeout from Polling.LFPS to Polling.RxEQ is 60 microseconds.
- Polling.Active and Polling.Configuration take
- 12 milliseconds on a single lane, and 24 on dual lanes.
- Polling.Idle is 2 milliseconds.
- Only a trained link reaches U0. Failure never parks "half trained"; it goes to those states.
- If an analyzer shows LFPS for over 300 milliseconds with no training, that is this 360,
- not a USB 2.0 reset.

### Chapter: Two short timers inside U0

- Once in U0, link commands and header packets follow last episode's rules.
- Table 7-12: tU0LTimeout is 10 microseconds, and on timeout the link stays in U0.
  朗读：Table 7 dash 12: t U 0 L Timeout is 10 microseconds, and on timeout the link stays in U 0.
- It is 10 microseconds, like last episode's PENDING_HP_TIMER,
- but it is a different entry in this link-layer table.
- tU0RecoveryTimeout is 1 millisecond. If something goes wrong in U0,
  朗读：t U 0 Recovery Timeout is 1 millisecond. If something goes wrong in U 0,
- the link goes to Recovery and retrains.
- Recovery is also used on exit from U1 or U2, or when the partner changes its operating mode.
- Recovery.Active times out after 12 milliseconds,
- Recovery.Configuration after 6.
- Recovery.Idle after 2.
- From there the link goes to eSS.Inactive or Rx.Detect.
- Hot Reset lets a downstream port reset its upstream port. Its active timeout is 12 milliseconds,
- and its exit timeout is 2 milliseconds.
- All of those milliseconds are in Table 7-12. The script adds none from outside it.
  朗读：All of those milliseconds are in Table 7 dash 12. The script adds none from outside it.

### Chapter: Power saving, errors, and how long a timer may run

- Section 7.5: except the U2 inactivity timer, link timer tolerance is 0 to plus 50 percent.
- A timer may run longer than the table, by up to half. It may not run shorter.
- So a 360 millisecond timer may reach 540. Seeing 370 is not a device violation.
- The U2 inactivity timer has its own tolerance, in section 10.4.1. The 50 percent rule skips it.
- If waking from U1 gets no LFPS response, the link enters eSS.Inactive after 2 milliseconds.
- U2 is also 2 milliseconds.
- The ping timeout in U1 is 300 milliseconds, and it leads to Rx.Detect.
- In U3, the timeout waiting for an LFPS response is 10 milliseconds, and the link stays in U3.
- The wake retry delay, and the receiver detect delay in U2 and U3, are 100 milliseconds.
- From eSS.Inactive.Quiet to disconnect detect is 12 milliseconds.
- Software must step in. The device cannot just chirp again to leave this state.
- A downstream port can be directed into eSS.Disabled from any state by the layer above.
- A self-powered upstream port also enters it when VBUS is not valid.
- Then USB 2.0 on D+ and D− can still work on its own. The parallel buses from episode one
- show their result right here.

### Recap

- U0 moves packets. U1, U2, and U3 save power step by step. Training is detect, Polling,
- Recovery, and Hot Reset.
- Polling.LFPS is 360 milliseconds. Polling.Idle is 2 milliseconds.
- Training takes 12 milliseconds on one lane, 24 on two.
- The U0 to Recovery timeout is 1 millisecond. The link command timer is 10 microseconds.
- Timers may run 50 percent longer, never shorter. The U2 inactivity timer is the exception.
- The error state waits for software. The disabled state can leave only USB 2.0 running.

### Next

- These three SuperSpeed episodes end here.
- The next album is Type-C and power. Rp and Rd on the CC pin decide who is source and sink.
- Before SuperSpeed trains, the connector first settles orientation and current level.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| The LTSSM has 12 link states | USB 3.2 section 7.5 | U0 to U3; Rx.Detect, Polling, Recovery, Hot Reset; Loopback, Compliance; eSS.Inactive, eSS.Disabled | 已核对 |
| U0 enabled and can carry packets; U2 saves more than U1 and exits slower; U3 is link suspend | Same | Packets only move in U0 | 已核对 |
| Polling.LFPS timeout 360 ms; Polling.Idle timeout 2 ms | Table 7-12 | Active and Configuration: 12 ms for x1, 24 ms for x2. SSP LFPS to RxEQ is 60 µs | 已核对 |
| Downstream Rx.Detect quiet timeout 12 to 120 ms; upstream 12 ms | Same | eSS.Inactive.Quiet is 12 ms | 已核对 |
| tU0LTimeout 10 µs; tU0RecoveryTimeout 1 ms | Same | Recovery.Active 12 ms, Configuration 6 ms, Idle 2 ms | 已核对 |
| Link timer tolerance 0 to +50%, except the U2 inactivity timer | Section 7.5 | Longer is allowed, shorter is not. U2 tolerance in section 10.4.1 | 已核对 |
| No LFPS response from U1 or U2: eSS.Inactive after 2 ms; U1 ping 300 ms | Table 7-12 | U3 no-response timeout is 10 ms and stays in U3 | 已核对 |
| eSS.Disabled turns off SuperSpeed; the link can work on USB 2.0 | Section 7.5 | Downstream ports can be directed in from any state. Self-powered upstream ports enter on invalid VBUS | 已核对 |

## Show notes

- [USB 3.x and SuperSpeed](../../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
- [USB 3.x packet format and LTSSM](../../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)

Table 7-12 also lists Loopback exit and Hot Reset exit. The script covers Hot Reset; Loopback is only named in the grouping. LFPS electrical amplitude is not in this timeout table, so the script gives no voltage.
