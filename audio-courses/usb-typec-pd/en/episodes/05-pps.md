---
id: 05-pps
module: pwr-pd
title: Episode 5. PD timers, including PPS
cover: PPS
sources:
  - 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
  - 90-附录/03-时序参数全表.md
shownotes_only:
  - tech-doc/03-usb-pd-messages-timers.md
---
# Episode 5. PD timers, including PPS

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is Type-C and USB PD. This is episode five, the last one.
- Last episode's contract stopped at fixed supplies: steps like 5, 9, 15, and 20 volts.
- PPS lets a sink name a voltage inside a range, in small steps.
- Its keep-alive is measured in seconds, not the 50 millisecond window from last time.

### You will learn

- A source's PPS object: voltage range in 100 millivolt units, current in 50 milliamp units.
- The only legal maximum voltages are 11, 16, and 21 volts. The minimum must reach 5 volts.
- A sink's request: voltage in 20 millivolt units, operating current in 50 milliamp units.
- A sink requests again within 10 seconds. After 12 to 15 silent seconds, the source hard resets.
- Those 10 seconds are not tSenderResponse.
- The 27 to 50 millisecond window has nothing to do with keep-alive.

### Chapter: The advertising step and the request step differ

```diagram
caption: 源按 100 毫伏广告范围。宿按 20 毫伏在范围内点名
caption_en: The source advertises a range in 100 millivolt steps. The sink names a point in 20 millivolt steps.
mermaid: |
  flowchart TB
  Apdo["APDO min to max"]:::host
  Rdo["RDO at 20 mV"]:::device
  Keep["Request within 10 s"]:::state
  Apdo --> Rdo --> Keep
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- Table 6.13. Power object type binary 11 means an augmented object.
  朗读：Table 6.13. Power object type binary one one means an augmented object.
- Within it, only subtype 00 is PPS.
  朗读：Within it, only subtype zero zero is P P S.
- Maximum voltage goes in 100 millivolt steps. The table says only three values are legal.
- 110 is 11 volts. 160 is 16 volts. 210 is 21 volts. For any other value,
- the receiver should treat that object as invalid.
- Minimum voltage also goes in 100 millivolt steps. 50, meaning 5 volts, must be supported.
- 33 stands for 3.3 volts, and is deprecated.
- Maximum current is in 50 milliamp units. 0 to 100 means 0 to 5 amps.
- Anything above 100 is invalid.
- The sink's request is in Table 6.21. Output voltage is in 20 millivolt units.
- That voltage must fall between the minimum and maximum of the chosen object.
- Operating current is in 50 milliamp units: the most the sink will draw during the contract.
- If the need changes, the sink must send a new request, not just change its local load.
- So "PPS steps in 20 millivolts" describes the request.
- The source advertises its range in 100 millivolts, with only three legal maximums.

### Chapter: Two timers measured in seconds

- Section 7.31.16.1.
- In PPS mode, the sink uses the SinkPPSPeriodicTimer.
- With no other traffic, it must periodically send a Request for the PPS object, as a keep-alive.
- Table 7.10: the maximum for tPPSRequest is 10 seconds.
  朗读：Table 7.10: the maximum for t P P S Request is 10 seconds.
- The timer restarts on entering the ready state, at the end of the matching GoodCRC packet.
- It stops when the sink leaves the ready state.
- The source uses the SourcePPSCommTimer. Section 7.31.16.2.
  朗读：The source uses the Source P P S Comm Timer. Section 7.31.16.2.
- It waits for that periodic request. tPPSTimeout is 12.0 seconds minimum, 13.5 nominal,
  朗读：It waits for that periodic request. t P P S Timeout is 12.0 seconds minimum, 13.5 nominal,
- and 15.0 seconds maximum.
- On timeout, the source must send a hard reset.
- 10 is less than 12. Even at its longest interval, the sink beats the source's shortest timeout.
- Set both timers to the same number, and a hard reset can fire by mistake at the edge.
- tSenderResponse is still 27 to 50 milliseconds.
- It only means: I asked, so you must answer.
- It does not restart the PPS keep-alive, and it cannot replace those 10 seconds.
- After a PPS contract, an analyzer should still show a Request about every 10 seconds.
- Silent for over 15 seconds with no hard reset? Then the source's timer is not running.

### Chapter: Keep Extended Power keep-alive separate

- Extended Power voltage changes are slower. In EPR mode, tPSTransition is 830, 925,
- and 1020 milliseconds.
- Standard Power is still last episode's 450 to 550. Do not wait 550 for a change near 48 volts.
- Extended Power has its own keep-alive, in milliseconds, not PPS's 10 seconds.
- On the source side, tSourceEPRKeepAlive is 750 minimum, 875 nominal,
  朗读：On the source side, t Source E P R Keep Alive is 750 minimum, 875 nominal,
- and 1000 milliseconds maximum.
- On the sink side, tSinkEPRKeepAlive is 250 minimum, 375 nominal,
  朗读：On the sink side, t Sink E P R Keep Alive is 250 minimum, 375 nominal,
- and 500 milliseconds maximum.
- Neither name contains PPS. In a capture, first check whether the object is fixed, PPS, or EPR.
- When reading status, output voltage in the PPS status block is in 20 millivolt units.
- Accuracy is plus or minus 3 percent, rounded to the nearest 20 millivolts. Table 6.67.
- All ones means the field is not supported.
- Output current is measured to plus or minus 150 milliamps.
- So a status reading 20 millivolts off the request may be rounding, not a lagging source.

### Chapter: This album's timeline

- Type-C attach takes 100 to 200 milliseconds.
- PD's first capabilities go out once every 100 to 200 milliseconds.
- Once someone answers, the answer window narrows to 27 to 50 milliseconds.
- The voltage change gets 550 milliseconds in Standard Power, up to 1.02 seconds in Extended.
- If the result is PPS, the keep-alive stretches to 10 seconds, and 12 to 15 seconds.
- All four stages happen on CC, but they are not the same timer.
- After a hard reset, the port returns to the default 5 volts, and the contract starts over.
- Last episode's no-response timer is about 5 seconds.

### Recap

- A PPS object's voltage range is in 100 millivolts, with maximums of only 11, 16, or 21 volts,
- and a minimum that reaches 5 volts.
- Requests use 20 millivolts and 50 milliamps. Advertised current also uses 50, up to 5 amps.
- A sink requests again within 10 seconds. A source that waits 12 to 15 seconds hard resets.
- 27 to 50 milliseconds is the answer window for other messages.
- EPR keep-alive is 250 to 1000 milliseconds, and its transition window reaches 1.02 seconds.

### Next

- These five Type-C and power episodes end here.
- Back in the SuperSpeed album: link training relies on a stable VBUS once this power is settled.
- A PPS hard reset tears down U0 along with it. Power and link are not unrelated threads.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| PPS APDO subtype 00b; voltage range in 100 mV units | PD R3.3 Table 6.13 | Maximum only 11 V, 16 V, 21 V. Minimum must be 5 V. 3.3 V deprecated | 已核对 |
| Maximum current in 50 mA units, 0 to 100 means 0 to 5 A | Same | Other values are invalid | 已核对 |
| Request output voltage in 20 mV units, operating current in 50 mA units | Table 6.21 | Voltage must fall inside the chosen APDO. A changed need requires a new request | 已核对 |
| Sink PPS keep-alive tPPSRequest maximum 10 s | Table 7.10, section 7.31.16.1 | Periodic Request when there is no other traffic | 已核对 |
| Source PPS timeout 12.0 / 13.5 / 15.0 s, then hard reset | Table 7.10, section 7.31.16.2 | tPPSTimeout. Longer than the sink's maximum interval | 已核对 |
| tSenderResponse 27 to 50 ms does not serve as PPS keep-alive | Table 7.10 | The previous episode covers its use for messages that need an answer | 已核对 |
| EPR tPSTransition 830 / 925 / 1020 ms | Table 7.10 | SPR stays 450 / 500 / 550 ms | 已核对 |
| EPR keep-alive: source 750 to 1000 ms, sink 250 to 500 ms | Table 7.10 | tSourceEPRKeepAlive, tSinkEPRKeepAlive. Not the PPS second-scale timers | 已核对 |
| PPS status voltage in 20 mV units, ±3% then rounded | Table 6.67 | Current accuracy ±150 mA. All ones means unsupported | 已核对 |
| Calling the APDO voltage step 20 mV | 20 mV belongs to the Table 6.21 request; the advertised step is 100 mV | This mixed claim is not spoken | 待核实 |

## Show notes

- [USB PD in depth: state machines and message tables](../../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)
- [PD messages and timers (document)](../../../../tech-doc/03-usb-pd-messages-timers.md)

The fixed-supply 10 milliamp unit is in the previous episode. The 50 milliamp unit here only applies to PPS current fields.
