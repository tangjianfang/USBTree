---
id: 03-timeouts
module: core-timing
title: Episode 3. Timeouts and inter-packet gaps
cover: Timeouts
sources:
  - 90-附录/03-时序参数全表.md
  - 10-树干-USB核心/11-错误处理与可靠性.md
---
# Episode 3. Timeouts and inter-packet gaps

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Advanced. This is episode three.
- Intermediate episode four already set the bit times for transaction timeouts.
- This one covers the gaps required between packets, and why connect debounce is 100 ms.
- Both kinds of timing get called "timeouts", but they measure different things.

### You will learn

- High-speed packets in the same direction are 88 bit times apart or more. Opposite: at least 8.
- The host's reply to a device comes at most 192 bit times later.
- That 192 only limits answers within one transaction, not two unrelated ones.
- Connect debounce is at least 100 ms, and restarts if the line drops midway.
- A hub sees a downstream connect within 2 ms when awake, and up to 12 ms when suspended.

### Chapter: First, tell the three clocks apart

```diagram
caption: 事务超时、包间隔、连接去抖是三套钟
caption_en: Transaction timeout, inter-packet gap, and connect debounce are three clocks.
mermaid: |
  flowchart TB
  Tx["Transaction timeout"]:::state
  Gap["Inter-packet gap"]:::hw
  Deb["Connect debounce"]:::host
  Tx --> Gap
  Gap --> Deb
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- A transaction timeout answers: did the expected handshake arrive?
- Full- and low-speed use 16 to 18 bit times. High-speed uses 736 to 816.
- The Intermediate course covered that from section 7.1.19. Here it is just the first clock.
- The second clock is the inter-packet gap. The packet did arrive; how long between two packets?
- The third is connect debounce. No transactions yet, just plug contacts bouncing.
- Wait 100 ms of debounce for one NAK, and the device would long since have timed out.
- Use 18 bit times to filter connect bounce, and a plug-in looks like a string of errors.

### Chapter: High-speed gaps depend on direction

- Section 7.1.18.2, Table 7-13.
- Two packets in the same direction are at least 88 high-speed bit times apart. That is THSIPDSD.
- Packets in opposite directions are at least 8 apart. That is THSIPDOD.
- The opposite gap is shorter because the answer turns around right away on the same pair.
- After the host sends a token, the device's response gap is at most 192 bit times.
- The host's own reply to a device data packet is also at most 192. That is THSRSPIPD1.
- The spec says: between two transactions with no causal link, there is no such maximum.
- So 200 idle bit times on the bus is not necessarily a timeout.
- First check whether the two sides of the gap are the question and answer of one transaction.
- If a device fires its handshake back within 8 bit times, the opposite-direction gap fails.
- If the host leaves only a few dozen bit times between two OUTs, the 88 minimum fails too.

### Chapter: Connect debounce is the host's 100 ms

- Section 7.1.7.3: connect debounce is at least 100 ms. That is TATTDB.
- That time lets the contacts settle. It is not waiting for the device to answer.
- If the line disconnects during debounce, the interval starts over.
- When debounce ends, the device should already have its upstream port idle.
- How fast a hub detects a downstream connect is a separate column.
- Table 7-13: for an awake hub, TDCNN is 2.5 µs to 2 ms.
- For a suspended hub, the same detection may take up to 12 ms.
- Disconnect detection, TDDIS, is 2 to 2.5 µs. Disconnect is far faster than connect.
- So "unplug is instant, plug-in takes a moment" comes from two detectors, not software mood.
- The 100 ms is debounce that software waits after those detections finish.
- Do not add 12 and 100 to make 112 and call it a rule. The spec does no such sum.

### Chapter: What the host does after a timeout

- Section 7.1.19.1: the host waits 18 full- or low-speed bit times or more before the next one.
- With no answer, that transaction is void. The data toggle does not advance.
- That is like a bad CRC: this transaction did not succeed.
- It differs from a halt under section 5.7.5. A halt means the endpoint clearly answered STALL.
- A timeout has no handshake. The port usually stays enabled.
- Only Babble makes the nearest hub turn the port off. That is section 8.7.4, not this timeout.
- On an analyzer, a timeout is a question followed by a stretch of idle.
- Babble is the line still moving after the frame has ended, then the port's enable bit dropping.
- Debounce is the connect change bit, then 100 ms of software silence, no SOF to the new device.

### Recap

- Transaction timeout, inter-packet gap, and connect debounce are three clocks.
- High-speed: at least 88 bit times same direction, at least 8 opposite, at most 192 for a reply.
- 192 does not limit two unrelated transactions.
- Connect debounce is at least 100 ms, and restarts on a midway disconnect.
- A suspended hub may take 12 ms to detect a connect. Disconnect detection is only 2 to 2.5 µs.

### Next

- Next episode is test mode.
- A device must enter test mode within 3 ms after the status stage completes.
- It may not switch early. Leaving test mode on an upstream port needs a power cycle.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| High-speed same-direction gap at least 88 bit times, opposite at least 8 | USB 2.0 section 7.1.18.2, Table 7-13 | THSIPDSD, THSIPDOD | 已核对 |
| Host reply gap at most 192 high-speed bit times | Same, THSRSPIPD1 | Only limits causally linked replies | 已核对 |
| Low- and full-speed host waits at least 18 bit times before the next transaction | USB 2.0 section 7.1.19.1 | Intermediate episode four covers the device-side 16 to 18 | 已核对 |
| Connect debounce TATTDB at least 100 ms, restarts on disconnect | USB 2.0 section 7.1.7.3 | Device upstream port should be idle when it ends | 已核对 |
| Awake hub connect detection 2.5 µs to 2 ms; up to 12 ms when suspended | Table 7-13, TDCNN | Disconnect detection TDDIS is 2 to 2.5 µs | 已核对 |
| A timeout does not advance the toggle; only Babble disables the port | USB 2.0 sections 5.7.5 and 8.7.4 | A halt means STALL was received, unlike a timeout | 已核对 |

## Show notes

- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)
- [Error handling and reliability](../../../../10-树干-USB核心/11-错误处理与可靠性.md)

The derivation of 16 to 18 and 736 to 816 is in Intermediate episode four. This episode treats them as the established first clock.
