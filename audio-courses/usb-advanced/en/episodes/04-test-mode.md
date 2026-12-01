---
id: 04-test-mode
module: core-timing
title: Episode 4. The five test-mode selectors
cover: Test
sources:
  - 10-树干-USB核心/12-TestMode与调试模式.md
  - 90-附录/03-时序参数全表.md
---
# Episode 4. The five test-mode selectors

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Advanced. This is episode four, the last one.
- The timing windows of the last three episodes have to be measured with instruments.
- This episode covers how a high-speed port is commanded to hold a measurable state.
- Only high-speed devices must support it. Full-speed devices treat these requests as unsupported.

### You will learn

- Five selectors, 01 to 05, in the high byte of wIndex.
- An upstream port uses SetFeature, feature 2, and the recipient must be the device.
- The switch happens only after the status stage, and must finish within 3 ms.
- An upstream port only leaves test mode by a power cycle. A downstream port leaves by hub reset.
- Test_Packet gaps are no shorter than the normal packet gap, and no longer than 125 µs.

### Chapter: What the request looks like

```diagram
caption: 测试模式在状态阶段完成之后才进入
caption_en: Test mode starts only after the status stage completes.
mermaid: |
  flowchart TB
  Setup["SET_FEATURE TEST_MODE"]:::host
  Status["Status stage ACK"]:::state
  Enter["In test mode within 3 ms"]:::hw
  Exit["Power cycle or hub reset"]:::os
  Setup --> Status --> Enter --> Exit
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
```

- Section 9.4.9: TEST_MODE is only defined for the device recipient.
- bmRequestType is 0. The low byte of wIndex must be 0.
- The feature number in wValue is 2, from Table 9-6.
- The high byte of wIndex is the selector, from Table 9-7.
- 01 is Test_J. 02 is Test_K. 03 is Test_SE0_NAK.
- 04 is Test_Packet. 05 is Test_Force_Enable.
- 00 is reserved. 0x06 to 0x3F are reserved for standard selectors. 0xC0 to 0xFF are for vendors.
- With an invalid selector, the device returns a request error in the status stage.
- A hub's downstream ports do not use this device request.
- They use SetPortFeature with PORT_TEST.
  朗读：They use Set Port Feature with port test.
- Its feature number in Table 11-17 is 21.
- Section 11.24.2.13. bmRequestType is 00100011.
  朗读：Section 11.24.2.13. b m Request Type is 0 0 1 0 0 0 1 1.
- The port number goes in the low byte of wIndex.
- Only for this feature does the high byte hold a selector.
- Before this request, every enabled downstream port on that hub must be suspended first.
- Each downstream port must be disabled, disconnected, or suspended.
- Only one downstream port may be in test mode at a time.

### Chapter: Where each of the five modes holds the line

- Section 7.1.20. Test_J holds the port in high-speed J, to measure the high level on D+.
- Test_K holds high-speed K, to measure the high level on D−.
- Test_SE0_NAK enters high-speed receive and stays until exit.
- It lets you measure output impedance, low level, and loading.
- Only an upstream port, and only for an IN token with a good CRC,
- answers NAK within the normal response time.
- A downstream port has no such NAK duty.
- Test_Packet repeats the one packet assembled in section 7.1.20.
- It is used to measure rise and fall, eye diagrams, and jitter.
- The gap between packets is at least the section 7.1.18 minimum, and at most 125 µs.
- The script gives no byte count. The length is just the segments in that table added up.
- Test_Force_Enable is only for hub downstream ports.
- With no device attached, the port stays high-speed enabled, and forwards packets from upstream.
- It lets you read the disconnect bit as the load changes, to measure the disconnect threshold.
- A device's upstream port does not implement this one.

### Chapter: When to go in, and how to get out

- Section 9.4.9: the switch to test mode must not happen before the status stage completes.
- And it must happen no later than 3 ms after that. Section 7.1.20 says the same.
- Switch early, and the status-stage ACK never goes out. The host thinks the request failed.
- Switch after 3 ms, and the fixture has already started sampling plain idle.
- An upstream port leaves test mode by a power cycle of the device.
- There is no ClearFeature that clears test mode.
- A downstream port leaves by resetting the hub under test.
- Do that through the parent hub's port: reset it, or power-cycle it if it has per-port power.
- Section 11.24.2.13 also allows unplugging.
- During the test, the host sends no other hub class request.
- Only Get Port Status is allowed. To change tests, reset first; don't just swap the selector.
- Devices that are not high-speed do not support these requests.
- A high-speed device must accept them in the Default, Address, and Configured states.
- Section 9.4.9 lists all three.
- So testing does not need Set Configuration first. A selector can be sent in the Default state.

### Chapter: How this ties back to the last three episodes

- Test_Packet's 125 µs limit is the length of one high-speed microframe.
- The minimum gap comes from section 7.1.18, from last episode.
- The levels measured by Test_J and Test_K
- are on the same pair of wires as the K and J of chirp.
- In the reset episode, each chirp lasts tens of µs.
- Test mode holds one of those states and never lets go.
- The suspend and resume limits do not apply in test mode. The port no longer watches SOF.
- If an analyzer shows the bus stuck at J or K right after a status stage,
- that is test mode, not suspend.
- Suspend is preceded by 3 ms of idle. Test mode has no such idle.

### Recap

- Selectors 01 to 05 sit in the high byte of wIndex. Feature 2, recipient device.
- Hub downstream ports use port feature 21.
- Enter after the status stage, within 3 ms.
- Upstream exit takes a power cycle. Downstream exit takes a hub reset.
- Test_Packet gaps are at most 125 µs.
- Force_Enable only belongs to hub downstream ports.

### Next

- These four Advanced episodes end here.
- The next album moves to SuperSpeed.
- D+ and D− are still there, with two one-way SuperSpeed pairs beside them.
- Headers are no longer USB 2.0 tokens. That is a different link.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Five selectors 01H to 05H | USB 2.0 Table 9-7 | 00H reserved. 06H to 3FH standard reserved. C0H to FFH vendor | 已核对 |
| Device request: bmRequestType 0, wValue feature 2, wIndex low byte 0 | Section 9.4.9, Table 9-6 | Selector in the wIndex high byte. Invalid selectors get a request error in the status stage | 已核对 |
| Enter no earlier than status-stage completion, and no later than 3 ms after | Sections 9.4.9 and 7.1.20 | Upstream exit only by power cycle | 已核对 |
| Downstream ports use SetPortFeature(PORT_TEST); exit by resetting the hub under test | Section 11.24.2.13, Table 11-17 | Feature 21. bmRequestType 00100011. Suspend other enabled ports first, one port at a time. Exit by parent reset, power cycle, or unplug. Only Get Port Status during test | 已核对 |
| Test_SE0_NAK only requires an upstream port to NAK good-CRC INs | Section 7.1.20 | No such duty for downstream ports | 已核对 |
| Test_Packet gaps no shorter than the section 7.1.18 minimum and no longer than 125 µs | Same | The packet is assembled from that section's table | 已核对 |
| Test_Force_Enable is only for hub downstream ports | Same | Stays HS enabled and forwards, even with no device | 已核对 |
| Not supported by non-high-speed devices; high-speed devices accept in Default, Address, Configured | Sections 7.1.20 and 9.4.9 | A selector can be sent in the Default state | 已核对 |

## Show notes

- [Test mode and debug modes](../../../../10-树干-USB核心/12-TestMode与调试模式.md)
- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)

The bit patterns of each test-packet segment are in the table in section 7.1.20. The script does not read them bit by bit, and does not add them up into a spoken byte count.
