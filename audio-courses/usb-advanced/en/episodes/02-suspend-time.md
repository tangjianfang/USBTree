---
id: 02-suspend-time
module: core-timing
title: Episode 2. Suspend and resume limits
cover: Suspend
sources:
  - 90-附录/03-时序参数全表.md
  - 10-树干-USB核心/10-电源管理与挂起唤醒.md
---
# Episode 2. Suspend and resume limits

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Advanced. This is episode two.
- The Intermediate course already separated suspend current from the remote-wake conditions.
- This one adds how a high-speed device tells suspend from reset, and how resume ends.

### You will learn

- After 3.0 ms of high-speed idle, a device reverts to full-speed termination by 3.125 ms.
- Then it samples: J means suspend, SE0 means reset.
- Full- and low-speed resume ends with a low-speed EOP. High-speed resume goes straight to idle.
- After resume, software must leave the freshly woken device alone for 10 milliseconds.
- A device doing remote wakeup lets go into high impedance. It does not drive J itself.

### Chapter: A high-speed device reverts to full-speed, then decides suspend or reset

```diagram
caption: 高速空闲之后，采样结果决定挂起还是复位
caption_en: After high-speed idle, the sampled line state selects suspend or reset.
mermaid: |
  flowchart TB
  Idle["HS idle 3 ms"]:::state
  Fs["Back to FS by 3.125 ms"]:::hw
  Sample{"Sample 100 to 875 us"}:::decision
  J["FS J means suspend"]:::note
  Se0["SE0 means reset"]:::os
  Idle --> Fs --> Sample
  Sample --> J
  Sample --> Se0
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
```

- At first, the idle a high-speed device sees cannot be told apart from reset.
- Section 7.1.7.6: after 3.0 ms or more of high-speed idle, it must start reverting to full-speed.
- It must finish by 3.125 milliseconds. That is TWTREV, the same window as in the reset episode.
- To revert, it disconnects high-speed termination and connects the D+ pull-up.
- Then it samples within 100 to 875 microseconds. That is TWTRSTHS.
- If it sees full-speed J, it stays in suspend.
- If it sees SE0, the port is driving reset, and it goes on to the high-speed detection handshake.
- So chirp is not a step in suspend. It only happens when the sample shows SE0.
- The device must remember it was high-speed before suspend. On resume, there is no new handshake.

### Chapter: Disconnect detection is turned on late on purpose

- In global suspend, a high-speed downstream port goes to full-speed idle after 3.0 ms idle.
- Full-speed disconnect detection waits another 1.0 millisecond before it is enabled.
- Section 7.1.7.6.1: first be sure the device is in full-speed idle, to avoid a false disconnect.
- Selective suspend is different.
- As soon as the port receives SetPortFeature PORT_SUSPEND,
  朗读：As soon as the port receives Set Port Feature, port suspend,
- it goes to full-speed idle at once, and blocks downstream activity.
- Full-speed disconnect detection waits until that port has sat in full-speed idle for 4.0 ms.
- That is section 7.1.7.6.2.
- Global is "after 3 milliseconds, wait 1 more". Selective is "switch at once, then wait 4".
- If an analyzer shows a disconnect as suspend begins, check if detection was enabled too early.

### Chapter: How resume ends depends on the speed before suspend

- Section 7.1.7.7: the resume signal is still K, driven by the host for at least 20 milliseconds.
- It can end in two ways.
- If the link was low- or full-speed before suspend, it ends with a low-speed end of packet.
- That is two low-speed bit times of SE0, then J.
- If it was high-speed before suspend, it goes straight to high-speed idle.
- The SE0-to-J edge at the end of a full-speed resume is left out on a high-speed link.
- Within two low-speed bit times after K turns to SE0, the device is back in high-speed.
- There is no new negotiation.
- The inactivity timer starts only after those two bit times.
- The host must then send SOF within 3 ms of idle, or the whole high-speed tree suspends again.
- One more layer for software: for 10 ms after resume, do not access the bus segment just woken.
- That 10 milliseconds is TRSMRCY. It is software recovery time, not the length of K.
  朗读：That 10 milliseconds is T R S M R C Y. It is software recovery time, not the length of K.
- If firmware starts a control transfer at 3 ms, it breaks this rule, not the 20 ms one.

### Chapter: A device doing remote wakeup does not end it itself

- Before a device starts a wakeup, the bus must have been continuously idle for 5 milliseconds.
- Then the device drives K for at least 1 and at most 15 milliseconds.
- To finish, the device puts its driver into high impedance. It does not drive the bus to J.
- Section 7.1.7.7 says "stop driving". It does not say send an end of packet.
- The upstream hub starts repeating it within 1 millisecond. That is TURSM.
- An intermediate hub drives upstream for at least 1 ms, while its downstream port keeps driving.
- Within 15 ms of first driving upstream, it must stop, and reverse to drive downstream instead.
- The controlling hub really owns the timing. It makes sure K lasts at least 20 ms in total,
- then ends it by the rules above.
- So the device's 15 milliseconds means "I let go", not "the whole resume is over".
- Connect or disconnect can make a hub send a resume, if it is enabled as a remote-wake source.

### Recap

- After 3 ms of high-speed idle, revert to full-speed. Sampling J means suspend, SE0 means reset.
- Global suspend enables disconnect detection 1 millisecond later. Selective suspend waits 4.
- Low- and full-speed end with a low-speed EOP. High-speed skips the J, back in two LS bit times.
- Software then leaves the device alone for 10 more milliseconds.
- A remote-waking device ends in high impedance. The controlling hub fills out the 20 ms.

### Next

- Next episode covers transaction timeouts.
- The Intermediate course already separated 16 and 18 from 736 and 816.
- This one adds packet gaps in the same and opposite directions, and the 100 ms connect debounce.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| After at least 3.0 ms of high-speed idle, revert to full-speed by 3.125 ms | USB 2.0 section 7.1.7.6 | TWTREV. Disconnect HS termination, connect the D+ pull-up | 已核对 |
| Sample 100 to 875 µs after reverting: J stays suspended, SE0 enters the reset handshake | Same | TWTRSTHS | 已核对 |
| Global suspend: wait another 1.0 ms after full-speed idle before full-speed disconnect detection | Section 7.1.7.6.1 | Avoids a false disconnect | 已核对 |
| Selective suspend: full-speed idle at once, disconnect detection after 4.0 ms | Section 7.1.7.6.2 | SetPortFeature(PORT_SUSPEND) | 已核对 |
| Low- and full-speed resume ends with a low-speed EOP; high-speed resume goes to HS idle | USB 2.0 section 7.1.7.7 | HS skips SE0 to J. Back to HS within two LS bit times, no renegotiation | 已核对 |
| Software resume recovery TRSMRCY is 10 ms; the woken segment must not be accessed | Same | Not the same window as the host's 20 ms of K | 已核对 |
| A remote-waking device ends in high impedance, not by driving J | Same | The controlling hub ensures at least 20 ms. Intermediate hubs reverse within 15 ms | 已核对 |

## Show notes

- [Timing parameter table](../../../../90-附录/03-时序参数全表.md)
- [Power management, suspend, and wakeup](../../../../10-树干-USB核心/10-电源管理与挂起唤醒.md)

The suspend current limit (2.5 mA for all devices under the ECN) is in Intermediate episode three, and is not repeated here.
