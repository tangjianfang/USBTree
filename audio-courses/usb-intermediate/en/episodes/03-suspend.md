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
- Every number follows the spec-check table in the show notes.
- This album is USB Intermediate. This is episode three.
- Last episode's split transactions still forward traffic in the working state.
- This time: what devices and hubs must do once the bus goes quiet.
- 3, 10, 20, and 5 milliseconds each govern a different thing.

### You will learn

- After more than 3.0 milliseconds of idle, a device begins entering suspend.
- A little later, by 10 milliseconds at most, it may only draw suspend current.
- When the host resumes, it drives K for at least 20 milliseconds.
- To wake on its own, a device must first stay quietly suspended for a full 5 milliseconds.
- Suspend current is now 2.5 milliamps for everyone, except a configured bus-powered hub.

### Chapter: The host stops SOF, and the device keeps time

```diagram
caption: 空闲、挂起电流、主机恢复，是三件先后的事
caption_en: Idle, suspend current, and host resume are three steps in order.
mermaid: |
  flowchart TB
  Idle["Idle over 3 ms"]:::state
  Sus["Suspend current by 10 ms"]:::hw
  K["Host K at least 20 ms"]:::host
  Sof["SOF within 3 ms"]:::note
  Idle --> Sus --> K --> Sof
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- USB 2.0 suspend is not a new command packet.
- Section 7.1.7.6: a device may enter suspend from any powered state.
- When a device sees the upstream bus idle for more than 3.0 milliseconds, it starts the change.
- On the host side, the way to do it is to stop sending SOF.
- There is no "please suspend" request that a device could refuse.
- Within 10 milliseconds of the last bus activity, it must really be suspended.
- Really suspended means: drawing only suspend current from the bus.
- 3.0 milliseconds is when you start. 10 milliseconds is when you must be done.
- If firmware treats those two numbers as one deadline, wakeup becomes unreliable.

### Chapter: Suspend current, and the ECN

- The original USB 2.0 text, section 7.2.3, had two levels: 500 microamps for low-power.
- Only high-power devices with remote wakeup enabled could draw 2.5 milliamps.
- The later Suspend Current ECN merged those two levels.
- Now every device except Inter-Chip USB has a suspend limit of 2.5 milliamps.
- High-power or low-power, wakeup enabled or not, no longer matters.
- A configured bus-powered hub may draw up to 12.5 milliamps.
- That includes 2.5 milliamps set aside for each external downstream port.
- An unconfigured hub counts as a low-power device, so it is still 2.5 milliamps.
- The calculation must include current flowing through the pull-up and pull-down resistors.
- Short spikes are allowed during suspend, but no one-second average may exceed the limit.
- A spike may not rise faster than 100 milliamps per microsecond.
- Where older material says 500 microamps, read 2.5 milliamps under this ECN.

### Chapter: How the host brings the bus back

- The resume signal is the host driving the bus to K.
- Section 7.1.7.7: that K lasts at least 20 milliseconds. Its name is TDRSMDN.
  朗读：Section 7.1.7.7: that K lasts at least 20 milliseconds. Its name is T D R S M D N.
- It is followed by a low-speed end of packet.
- After resume ends, the host must send the first SOF within 3 milliseconds.
- In that window, the device must get its clocks and endpoints ready.
- A common symptom: the first IN after resume times out.
- Often the PLL has not locked yet, and the serial engine drops the first packet.
- The host retries. With too short a retry window, the device seems to drop off as it wakes.
- A hub must repeat the resume downstream within 1 millisecond. That is TURSM.
  朗读：A hub must repeat the resume downstream within 1 millisecond. That is T U R S M.
- Selective suspend stops just one port: SetPortFeature, feature 2.
- SOF continues on the other ports, so the bus as a whole never sits idle for 3 milliseconds.
- The suspended device still counts idle on its own port.

### Chapter: Three conditions for remote wakeup

- After suspending, a device may drive the bus to K to ask the host to resume.
- It cannot do that whenever it likes.
- Section 7.1.7.7: first stay suspended for at least 5 milliseconds. That is TWTRSM.
  朗读：Section 7.1.7.7: first stay suspended for at least 5 milliseconds. That is T W T R S M.
- Then the device drives K for 1 to 15 milliseconds. That is TDRSMUP.
  朗读：Then the device drives K for 1 to 15 milliseconds. That is T D R S M U P.
- Hubs relay that K upstream. A resume driven by an intermediate hub is also 1 to 15 milliseconds.
- The descriptor must declare remote wakeup, and the host must authorize it with SET_FEATURE.
- Driving K without authorization is a firmware bug. A hub should not treat it as a valid resume.
- Authorization, the descriptor, and those 5 milliseconds: you need all three.
- If you only wire up a wake pin without SET_FEATURE,
- an analyzer shows a K that nobody accepts.

### Chapter: LPM, only briefly

- Everything above is USB 2.0 suspend from the main spec, with entry and exit in milliseconds.
- Link Power Management later added a lighter state, L1.
- It uses an extended token, instead of stopping SOF for that long.
- L1 timing lives in the LPM supplement, not section 7.1.7. This episode does not go into it.
- To support L1, a device must declare the USB 2.0 Extension capability in its BOS.
- Without that descriptor, the host should not send LPM tokens.
- USB 3's U1, U2, and U3 are a different set of link states, in the SuperSpeed album.
- Do not treat U3 and this 3.0 millisecond suspend as the same timer.

### Recap

- Idle over 3.0 milliseconds starts suspend. Within 10, only suspend current may flow.
- The suspend limit is 2.5 milliamps for all. A configured bus-powered hub gets 12.5.
- Host resume drives K for at least 20 milliseconds, followed by SOF within 3.
- A device must be suspended a full 5 milliseconds before waking. Its own K is 1 to 15.
- Microsecond figures for L1 are not treated as a clause in this episode.

### Next

- Next episode is about errors.
- The full- and low-speed transaction timeout is 16 to 18 bit times.
- 816 bit times is the high-speed limit. Do not apply it to full-speed.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Idle over 3.0 ms starts suspend; only suspend current within 10 ms | USB 2.0 section 7.1.7.6 | 3 ms is start, 10 ms is done | 已核对 |
| Suspend limit 2.5 mA for all; configured bus-powered hub 12.5 mA | USB 2.0 Suspend Current Limit Changes ECN, revising section 7.2.3 and Table 7-7 | The old 500 µA / 2.5 mA split is gone. Includes 2.5 mA per external downstream port. ICUSB stays 150 µA | 已核对 |
| One-second average must not exceed suspend current; spikes rise at most 100 mA/µs | Same | Short spikes allowed, average not | 已核对 |
| Host downstream resume K at least 20 ms, then SOF within 3 ms | USB 2.0 section 7.1.7.7 | TDRSMDN. Hub repeat limit TURSM is 1 ms | 已核对 |
| Suspended at least 5 ms before remote wakeup; device K is 1 to 15 ms | Same | TWTRSM, TDRSMUP | 已核对 |
| Selective suspend uses PORT_SUSPEND, feature 2 | USB 2.0 Table 11-17 | Stops one port only | 已核对 |
| L1 entry and exit take tens of microseconds | Knowledge-tree power management | Not marked as a USB 2.0 timing table. Microsecond values not spoken | 待核实 |

## Show notes

- [Power management, suspend, and wakeup](../../../../10-树干-USB核心/10-电源管理与挂起唤醒.md)
- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)

The first IN timing out after resume is a capture symptom from the knowledge base, not a timer name in section 7.1.7.7.
