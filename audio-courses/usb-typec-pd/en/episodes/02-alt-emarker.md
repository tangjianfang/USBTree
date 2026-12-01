---
id: 02-alt-emarker
module: pwr-typec
title: Episode 2. Alternate mode and the e-marker
cover: Alt mode
sources:
  - 30-枝干-接口与供电/05-AlternateMode与E-marker.md
---
# Episode 2. Alternate mode and the e-marker

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is Type-C and USB PD. This is episode two.
- Last time, Rp could advertise at most 3 amps.
- If a cable must carry more, or is full-featured, its plug needs a chip that answers questions.

### You will learn

- Full-featured cables, and cables rated above 3 amps, are electronically marked.
- The marker chip answers on SOP prime. Ports use SOP. The far cable end uses SOP double prime.
- Before an explicit contract, the source may query the cable. After it, only the VCONN source.
- Alternate modes use vendor-defined messages: discover identity and modes first, then enter.
- Standard Power 5 amp cables are deprecated, replaced by Extended Power capable cables.

### Chapter: Who must carry a marker

```diagram
caption: 问线用 SOP 撇。问端口用 SOP。契约谈成后只有 VCONN 源能问线
caption_en: SOP prime addresses the cable. After the contract, only the VCONN source may ask.
mermaid: |
  flowchart TB
  Src["Source"]:::host
  Sop["SOP to port"]:::state
  Prime["SOP prime to eMarker"]:::hw
  Src --> Sop
  Src --> Prime
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- Section 4.9: every full-featured Type-C cable must be electronically marked.
- A USB 2.0 Type-C cable may have a marker, but does not have to.
- The introduction adds: full-featured, or rated above 3 amps, means electronically marked.
- So "up to 3 amps needs no chip" is only true for cables that are not full-featured.
- A SuperSpeed cable is full-featured, so it needs a marker even below 3 amps.
- The marker chip answers a Discover Identity sent to SOP prime.
- It reports current capability, performance, and vendor.
- Existing Standard Power 5 amp cables are deprecated, replaced by Extended Power cables.
- A note says the intent is that every 5 amp cable is an Extended Power capable version.
- If an analyzer shows SOP but no SOP prime, nobody asked the cable, or it has no chip.

### Chapter: Before and after the contract, who may talk to the cable

- Before an explicit contract, the power source may use SOP prime to discover the cable.
- After the contract, only the VCONN source may talk to SOP prime and SOP double prime.
- That is section 4.9, which points to section 6.1.1.
- Becoming the downstream-facing data role does not grant the right to query the cable.
- To query the cable, become the VCONN source first. VCONN swap is a separate message.
- Once a cable can use VCONN, it must run only from VCONN, not keep relying on VBUS.
- If VCONN arrives later than VBUS, the cable must switch over within tVCONNSwitch.
  朗读：If V conn arrives later than V bus, the cable must switch over within t V conn Switch.
- We will not give a millisecond value for tVCONNSwitch. Its table is not in that section.
  朗读：We will not give a millisecond value for t V conn Switch. Its table is not in that section.
- Without VCONN, a cable must not disturb sink detection, current advertising, or PD on CC.

### Chapter: An alternate mode lends out the SuperSpeed pins

- An alternate mode lets the SuperSpeed pin pairs carry a different protocol.
- USB 2.0 D+ and D− stay in place, so without an alternate mode,
- the device can still be used as ordinary USB.
- Entry uses vendor-defined messages, type value 15. The power episodes recheck the message table.
- The usual commands are Discover Identity, Discover SVIDs, Discover Modes, and Enter Mode.
- Query the cable with SOP prime. Query the port with SOP.
- Only after the port accepts Enter Mode do both sides flip their switches to the new protocol.
- Flip before the ACK, and the partner still waits for SuperSpeed training. The link errors out.
- In a capture, the DisplayPort alternate mode ID is 0xFF01.
- The Type-C spec body only uses DisplayPort as an example in an appendix,
- and does not define that hex value in its main text.

### Chapter: How this relates to current

- Rp's 3 amps is the top of Type-C current advertising. Above that come PD power objects.
- If a power object offers more than 3 amps, the source must first know the cable allows it.
- Sending 5 amps without knowing the cable's capability overloads an unmarked cable.
- After its first contract, an Extended Power source must also discover the cable plug in time.
- That limit is in the PD timers: 2 seconds.
- Its name is tEPRSourceCableDiscovery.
  朗读：Its name is t E P R Source Cable Discovery.
- It is counted from the GoodCRC that acknowledges PS_RDY.
- That is PD spec section 7.31.18.4.
- So the e-marker is not asked once and forgotten. An Extended Power contract asks again.

### Recap

- Full-featured cables, or cables rated above 3 amps, must be electronically marked.
- SOP is for ports, SOP prime for the cable. After a contract, only the VCONN source asks it.
- Alternate modes discover identity, SVIDs, and modes, and rewire the pins only after acceptance.
- DisplayPort's FF01 is a value from the knowledge base.
  朗读：DisplayPort's F F 0 1 is a value from the knowledge base.
- Standard Power 5 amp cables are deprecated. Extended Power cable discovery has a 2 second limit.

### Next

- Next episode leaves Type-C's CC and goes back to charging on older Type-A ports.
- BC 1.2 primary detection is not just "check whether D+ and D− are shorted".
- The device puts 0.5 to 0.7 volts on D+,
- then compares D− against 0.25 to 0.4 volts.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Full-featured Type-C cables must be e-marked; USB 2.0 Type-C cables may be | USB Type-C R2.5 section 4.9 | Cables above 3 A are also e-marked | 已核对 |
| The marker answers Discover Identity sent to SOP′ | Same | Reports current, performance, and vendor | 已核对 |
| Before an explicit contract the source may query on SOP′; after it, only the VCONN source | Section 4.9 | SOP″ is also reserved for the VCONN source | 已核对 |
| With VCONN present, an e-marked cable runs only from VCONN | Same | Without VCONN it must not disturb CC detection or PD | 已核对 |
| Standard Power 5 A cables deprecated in favor of Extended Power cables | Type-C introduction | Intent: all 5 A cables are EPR versions | 已核对 |
| An EPR source discovers the cable plug within 2 s after its first explicit contract | PD R3.3 section 7.31.18.4 | tEPRSourceCableDiscovery, from the GoodCRC of PS_RDY | 已核对 |
| DisplayPort SVID is FF01 | Knowledge-tree alternate mode and e-marker | Not a Type-C clause. The script says it is a knowledge-base value | 知识树 |
| Passive 40 Gbps cables are generally no longer than 0.8 m | No checkable clause number in the knowledge tree | Not spoken | 待核实 |

## Show notes

- [Alternate mode and e-marker](../../../../30-枝干-接口与供电/05-AlternateMode与E-marker.md)

The value of tVCONNSwitch is not in that part of section 4.9, so the script gives no milliseconds.
