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
- Numbers follow the spec-check table in the show notes.
- The last episode is a lab mode.
- Five selectors, one request, and how you leave.

### You will learn

- The selector sits in the high byte of wIndex.
- A high-speed device must accept the request before it is configured.
- The device port leaves only by removing power.
- SE0_NAK answers a good IN with NAK. That is not PING.

### Chapter: The request

- bmRequestType is 0. Recipient device, host to device, no data stage.
- bRequest is 3, which is SET_FEATURE.
- wValue is 2. The feature selector TEST_MODE is 2, Table 9-6.
- The high byte of wIndex is the test selector. The low byte must be 0.
- wLength is 0. If it is not 0, the behavior is undefined, and this episode does not guess.
- Test_J is 1. Test_K is 2. Test_SE0_NAK is 3.
- Test_Packet is 4. Test_Force_Enable is 5.
- Both numbers are written in the high byte of wIndex.

### Chapter: Who must accept it, and how to leave

- A high-speed device accepts this in the default, addressed, and configured states.
- It does not have to be configured first. Sections 9.4.9 and 7.1.20.
- A device that is not high speed should STALL.
- A bad selector is a request error, and it also STALLs.
- Enter the mode within 3 milliseconds after the status stage is ACKed. Section 7.1.20.
- Do not switch before the status stage. The host would think the request failed.
- The device's own upstream port has no exit-test request.
- It leaves only when power is removed, including an unplug.
- A hub downstream port uses a class request. PORT_TEST is 21.
- The hub bmRequestType is hex 23.
- Exit by resetting that hub. Section 11.24.2.13.

### Chapter: What the five modes measure

```diagram
caption: 测试模式选择器决定端口发出 J、K、SE0、测试包，或强制使能
caption_en: The test selector picks J, K, SE0, a test packet, or force enable.
mermaid: |
  flowchart TB
  Sel["SET_FEATURE test mode"]:::host
  J["J"]:::state
  K["K"]:::state
  Se["SE0 NAK"]:::hw
  Pkt["Test packet"]:::note
  Fe["Force enable"]:::device
  Sel --> J
  Sel --> K
  Sel --> Se
  Sel --> Pkt
  Sel --> Fe
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Test_J holds high-speed J, to see the high level on D+.
- Test_K holds high-speed K, to see the high level on D-.
- Test_SE0_NAK stays in high-speed receive, and the bus stays at SE0.
- A CRC-good IN token is answered NAK.
- That measures impedance, the low level, and squelch. It is not the PING protocol.
- Test_Packet repeats one fixed packet, for the eye and for jitter.
- The contents are Table 7-9: SYNC, DATA0, the patterns, CRC, then end of packet.
- The gap is at least the minimum gap, and at most 125 microseconds. Section 7.1.18.
- The lesson says the packet is about 53 bytes. That about is not spoken.
- Test_Force_Enable is the fifth selector. This episode only confirms that it exists.

### Recap

- The selector is the high byte of wIndex.
- 1 through 5 are J, K, SE0_NAK, Packet, and Force_Enable.
- Enter within 3 milliseconds. A device port leaves by power. A hub port leaves by hub reset.
- SE0_NAK answers a good IN with NAK. The test packet is for the eye.

### Next

- USB 3.x compliance and loopback are a different state machine.
- They are not these five selectors.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| SET_FEATURE, bmRequestType 0, bRequest 3, wValue 2 | USB 2.0 section 9.4.9 and Table 9-6 | TEST_MODE is 2. wLength 0 | 已核对 |
| Selectors 1 through 5 in the high byte of wIndex | USB 2.0 section 7.1.20 | Low byte is 0. J, K, SE0_NAK, Packet, Force_Enable | 已核对 |
| Enter within 3 ms after the status stage | USB 2.0 section 7.1.20 | Accepted in default, addressed, and configured | 已核对 |
| Hub PORT_TEST is 21, bmRequestType hex 23 | USB 2.0 section 11.24.2.13 | Exit by resetting the hub. A device port exits by power cycle | 已核对 |
| Test packet gap at most 125 us | USB 2.0 section 7.1.18 and Table 7-9 | The about-53-byte sentence is not spoken | 已核对 |

## Show notes

- [Test mode](../../../../10-树干-USB核心/12-TestMode与调试模式.md)
- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
