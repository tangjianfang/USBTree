---
id: 04-errors
module: core-hub-power
title: Episode 4. Errors, Babble, and retry
cover: Errors
sources:
  - 10-树干-USB核心/11-错误处理与可靠性.md
  - 90-附录/03-时序参数全表.md
---
# Episode 4. Errors, Babble, and retry

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Intermediate. This is episode four.
- Last time we separated the suspend milliseconds.
- This time we separate timeouts, Babble, STALL, and NAK.

### You will learn

- Full- and low-speed: a response must start after 16 bit times and before 18.
- High-speed: no timeout before 736 bit times, and a timeout is required by 816.
- On Babble, the nearest hub shuts the port off.
- NAK means come back later. STALL needs software to clear it, or the next SETUP.
- Isochronous errors are not retransmitted. Only control, bulk, and interrupt retry.

### Chapter: When no answer comes, check the speed first

```diagram
caption: 超时的位时间按速率分成两套
caption_en: Timeout bit-times are different for full or low speed and for high speed.
mermaid: |
  flowchart TB
  Q{"Which speed?"}:::decision
  Fl["16 to 18 bit times"]:::state
  Hs["736 to 816 HS bit times"]:::hw
  Q --> Fl
  Q --> Hs
  classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- Section 7.1.19.1 covers low-speed and full-speed.
- The side waiting for an answer counts from the end-of-packet SE0 going back to J.
- Before 16 bit times, it must not declare a timeout.
- If no next packet has started by 18 bit times, it must declare a timeout.
- The host waits at least 18 bit times before starting the next transaction.
- These are bit times, not milliseconds. A full-speed bit is shorter than a low-speed bit.
- High-speed is section 7.1.19.2.
- If the inter-packet delay is under 736 high-speed bit times, it must not time out.
- If there is still no signal by 816 high-speed bit times, it must time out.
- The span in between is a window where implementations may choose.
- On an analyzer, check the speed first, then pick 16 to 18, or 736 to 816.

### Chapter: Packets need a gap between them

- At high-speed, between packets the host sends back to back, it leaves at least 88 bit times.
- That is THSIPDSD, section 7.1.18.2.
  朗读：That is T H S I P D S D, section 7.1.18.2.
- When a device answers the host, the gap is at most 192 bit times. That is THSRSPIPD1.
  朗读：When a device answers the host, the gap is at most 192 bit times. That is T H S R S P I P D 1.
- Between two unrelated transactions there is no such maximum gap.
- So 192 does not mean "the bus may idle that long and no longer".
- It is the limit for a reply within one transaction.
- Next to the timeout window: one says when an answer is due, the other how wide gaps may be.

### Chapter: Babble shuts the port

- Section 8.7.4: if activity runs past a frame's end, or no end of packet comes, none may wait.
- Full- and low-speed Babble is a packet still running when the frame has ended.
- At high-speed, it is the data lines still not squelched at the end of a microframe.
- The hub is the one that disconnects.
- The nearest hub disables the port where the offending device sits.
- Details are in section 11.2.5.
- Once disabled, the port's enable bit drops, and its change bit is set.
- If the host just retries the same address, the port is already off, and retries will fail.
- Handle the hub's port change first, then decide whether to reset that port.
- A CRC error is different. Usually just that transaction is lost, and the port stays open.

### Chapter: NAK, STALL, and the toggle bit

- NAK means the endpoint has no data right now, or cannot accept data yet.
- The host may ask again. It is not an error, and it does not advance the data toggle.
- STALL means the endpoint has halted, or a control request was not valid.
- Section 5.7.5: once an interrupt pipe halts, all pending requests are ended.
- Clearing it goes through the control pipe, and that resets the toggle on both ends to DATA0.
- Recovering a bulk pipe also resets the toggle to DATA0.
- A protocol STALL on a control transfer is cleared by the next SETUP.
- A functional STALL is not. You still need ClearFeature with the endpoint halt feature.
- When toggles disagree, the receiver treats it as a replay: it drops the payload but still ACKs.
- So the host thinks it worked, but the device has no new data.
- If the first transfer after a driver reload fails, check the toggle was reset with the halt.
- The spec only requires bus errors to be retried. It does not set a count.
- Common host controllers report after three errors in a row. That is the controller's choice.
- The count is a policy of the host controller and driver.

### Chapter: Isochronous transfers do not retry

- Section 5.6: if a transfer is lost to an error, it is not retransmitted.
- An isochronous endpoint also never halts for lack of a handshake.
- Section 5.6 says there is no handshake that could report a halt.
- A dropped audio frame sounds like a click. It does not STALL the endpoint.
- Clearing an endpoint halt means nothing for an isochronous pipe.
- High-speed bulk OUT also has PING. The device uses NYET to say it has no buffer left.
- The host switches to PING, and waits for ACK before sending the real data packet.
- PING is still answered ACK or NAK. Do not wait for a NYET there.
- That NYET follows a data packet, or it is the split-transaction NYET from episode two.

### Recap

- Full- and low-speed timeout is 16 to 18 bit times. High-speed is 736 to 816.
- On Babble, the nearest hub disables the port.
- NAK can be retried. STALL must be cleared, and the toggle goes back to DATA0.
- Isochronous errors are not retransmitted, and the endpoint does not halt by handshake.
- Three retries is a driver policy, not a clause.

### Next

- These four Intermediate episodes end here.
- The Advanced album walks reset, chirp, and test modes along the same timing table.
- The 16, 18, 736, and 816 from this episode are not derived again there.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Low- and full-speed: no timeout before 16 bit times; timeout required by 18 | USB 2.0 section 7.1.19.1 | Counted from EOP SE0 back to J. Host waits at least 18 | 已核对 |
| High-speed: no timeout under 736 bit times; timeout required by 816 | USB 2.0 section 7.1.19.2 | High-speed only | 已核对 |
| Host same-direction gap at least 88 HS bit times; response gap at most 192 | USB 2.0 section 7.1.18.2 | THSIPDSD, THSRSPIPD1. No limit between unrelated transactions | 已核对 |
| On Babble or loss of activity, the nearest hub disables the port | USB 2.0 section 8.7.4 | Recovery in section 11.2.5 | 已核对 |
| A halted interrupt pipe recovers through the control pipe, toggle back to DATA0 | USB 2.0 section 5.7.5 | Bulk recovery also returns to DATA0 | 已核对 |
| Isochronous failures are not retried; isochronous endpoints never halt by handshake | USB 2.0 section 5.6 | No handshake exists to report a halt | 已核对 |
| Knowledge-tree text giving 816 bit times for full- and low-speed timeout | Conflicts with section 7.1.19.1; 816 belongs to 7.1.19.2 | Not spoken | 待核实 |
| A common host controller reports after three consecutive errors | EHCI 1.0 qTD CERR is a 2-bit down-counter, maximum 3 | Controller behavior, not a USB 2.0 clause | 已核对 |

## Show notes

- [Error handling and reliability](../../../../10-树干-USB核心/11-错误处理与可靠性.md)
- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)

Linux EPIPE, EPROTO, and EOVERFLOW are host-side error codes, not fields in a USB packet. The script does not present them as spec terms.
