---
id: 03-suspend
module: core-hub-power
title: Episode 3. Suspend, remote wake, and LPM
cover: Suspend
sources:
  - 10-树干-USB核心/10-电源管理与挂起唤醒.md
  - 90-附录/03-时序参数全表.md
---
# Episode 3. Suspend, remote wake, and LPM

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode is how USB 2.0 puts the bus to sleep, and how it wakes.
- A time that matches a section is spoken. A time that does not is left out.

### You will learn

- Suspend starts when the host stops frames.
- The device enters on idle time. There is no please-sleep token.
- Remote wake must be enabled, and it must not start too soon.
- Selective suspend sleeps one subtree. LPM is a shorter sleep.

### Chapter: What counts as suspend

```diagram
caption: 总线闲下来进入挂起，回来可以是主机恢复，也可以是远程唤醒
caption_en: Idle leads to suspend. The host can resume, or the device can signal remote wake.
mermaid: |
  flowchart TB
  Idle["Idle bus"]:::hw
  Sus["Suspend"]:::state
  Res["Host resume"]:::host
  Rw["Remote wake"]:::device
  Idle --> Sus
  Sus --> Res
  Sus --> Rw
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- USB 2.0 treats the bus as one whole.
- The host stops sending start-of-frame. That is the switch.
- On the device, idle longer than 3.0 milliseconds starts suspend.
- The section is USB 2.0 7.1.7.6.
- The same section says suspend is fully in effect within 10 milliseconds.
- The device should then draw only suspend current.
- That 10 milliseconds is the suspend limit.
- It is not a firmware deadline after reset. Do not merge the two.

### Chapter: Who wakes the bus

- Host resume drives K downstream for at least 20 milliseconds.
- The name is TDRSMDN, section 7.1.7.7.
- The first start-of-frame is due within 3 milliseconds. Same section.
- A device that wakes the host is doing remote wake.
- It must already have been idle for at least 5 milliseconds. That is TWTRSM.
- It then drives K for 1 to 15 milliseconds. That is TDRSMUP.
- The hub reflects the wake upstream within 1 millisecond. That is TURSM.
- A wake with no enable is the device's fault.

### Chapter: Enable and selective suspend

- The enable is SET_FEATURE, device remote wakeup.
- The configuration descriptor must declare the capability first.
- The lesson puts that capability in bmAttributes bit 5.
- That bit is spoken from the lesson, with no extra table number.
- Three conditions: declared, enabled, and idle for 5 milliseconds.
- Selective suspend is not the whole tree.
- The host suspends one port, and only the subtree below it sleeps.

### Chapter: LPM is a different sleep

- Link power management can enter a state called L1.
- The host sends an extended token. It does not stop frames for that long.
- The lesson puts the in and out on the order of tens of microseconds.
- The device declares support in the USB 2.0 extension capability, inside BOS.
- The lesson's power page states 2.5 milliamps, with no spec section.
- This episode does not speak that current as a checked fact.

### Recap

- Idle past 3.0 milliseconds starts suspend. It is fully in effect within 10.
- Host resume is at least 20 milliseconds of K.
- Remote wake waits 5 milliseconds, then drives K for 1 to 15.
- Selective suspend is one port. L1 is the short sleep.

### Next

- Next is what happens after an error: silence, retry, STALL, and Babble.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Idle longer than 3.0 ms starts suspend | USB 2.0 section 7.1.7.6 | No please-sleep token | 已核对 |
| Suspend fully in effect within 10 ms | USB 2.0 section 7.1.7.6 | Not the firmware limit after reset | 已核对 |
| Host resume K at least 20 ms, TDRSMDN | USB 2.0 section 7.1.7.7 | First SOF within 3 ms | 已核对 |
| Remote wake: idle at least 5 ms, then K for 1 to 15 ms | USB 2.0 section 7.1.7.7 | TWTRSM and TDRSMUP. Hub reflect within 1 ms, TURSM | 已核对 |
| 2.5 mA suspend current | Power lesson, no spec section | Left out of the recording | 待核实 |

## Show notes

- [Power and suspend](../../../../10-树干-USB核心/10-电源管理与挂起唤醒.md)
- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
