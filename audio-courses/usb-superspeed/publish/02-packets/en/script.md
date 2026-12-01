# Episode 2. Packets, credit, and replay

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Every number follows the spec-check table in the show notes.

This album is USB 3.x and the LTSSM. This is episode two.

Last time we split the wires into transmit and receive.

This time: the header on those wires. Which of the 16 bytes is protocol, and which is link.

## You will learn

A header is 12 bytes of information plus a 2-byte CRC-16, plus a 2-byte link control word.

There are four packet types: link management, transaction, data, and isochronous timestamp.

A data payload is 0 to 1024 bytes, followed by a CRC-32.

SuperSpeed sequence numbers wrap at 8. SuperSpeedPlus wraps at 16.

After a header arrives, SuperSpeed must answer LGOOD or LBAD within 3.0 microseconds.

For SuperSpeedPlus it is 1.5 microseconds.

## Chapter: How the 16 bytes are put together

Section 4.3.1.2: an Enhanced SuperSpeed packet starts with a 16-byte header.

Twelve bytes of header, CRC-16, and the link control word make the 16-byte header.

```mermaid
flowchart TB
Info["12-byte header info"]:::hw
Crc["CRC-16"]:::state
Lcw["Link control word"]:::host
Info --> Crc --> Lcw
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

Section 7.2.1.1.2 writes the packet header part as 14 bytes.

14 bytes is the 12 bytes of header information, plus the CRC-16 that protects them.

The last 2 bytes are the link control word. It has its own 5-bit CRC-5, outside the CRC-16.

There is framing on the wire too. A Gen 1 header packet is 20 symbols, with a 4-symbol HPSTART.

That is section 7.2.1.1. Twenty symbols is not a 20-byte protocol header.

A non-deferred Gen 2 data header uses DPHSTART, and copies the length after the link word.

A deferred Gen 2 data packet header still uses HPSTART, and carries no such copy.

If an analyzer counts framing symbols in the "header length", it will not match 16 bytes.

Strip the HPSTART first, then count.

## Chapter: Four packet types, and how far each one travels

A link management packet only travels between two directly connected ports.

A transaction packet has no payload. It crosses every link on the path from host to device.

A data packet is a data packet header plus a payload. The payload is 0 to 1024 bytes,

plus a 4-byte CRC-32.

That is section 7.2.1.2.2. The polynomial is 04C11DB7.

The initial value is all ones, and the remainder is inverted.

An isochronous timestamp packet is multicast by the host or hub to every active link.

Every other packet from the host carries a route string and travels unicast along that path.

Device packets need no route. A hub forwards what it sees downstream to its upstream port.

The broadcast tokens of USB 2.0 have no equivalent here.

When an endpoint is not ready, the device sends NRDY, instead of answering NAK on the bus.

Section 8.5.2: NRDY is only for non-isochronous endpoints. For OUT it means no buffer,

and for IN it means no data packet can be given right now.

When ready, the device sends ERDY. That is section 8.5.3.

The host does not have to keep asking in vain, the way it does on USB 2.0.

## Chapter: Sequence numbers and credits are different counters

The link control word has a header sequence number. SuperSpeed uses 3 bits: 0 to 7, then 0.

SuperSpeedPlus uses 4 bits and wraps at 16. That is section 7.2.4.

The partner confirms header n with LGOOD_n. Out of order, and the link enters Recovery.

Credit is a separate system. It says whether the partner still has an empty receive buffer.

SuperSpeed uses LCRD_x. SuperSpeedPlus splits traffic into two classes, each with credits.

Class one is periodic data packets, plus transaction, timestamp, and link management packets.

Class two is asynchronous data packets only.

The credits are LCRD1_x and LCRD2_x. The letters must arrive in order.

Out of order, the link enters Recovery as well.

Gen 2 dual-lane gives each class three extra credits, E, F, and G, to absorb bursts.

A sequence number answers "did you get this header". Credit answers "how many more may I send".

Treat LGOOD as credit, and a sender keeps going after the buffer is full,

until CREDIT_HP_TIMER expires.

## Chapter: How soon to answer, and what the deferred bit is for

Table 7-7: PENDING_HP_TIMER is 10 microseconds.

CREDIT_HP_TIMER is 5000 microseconds.

A SuperSpeed port that gets a header packet must answer LGOOD_n or LBAD within 3.0 microseconds.

For SuperSpeedPlus it is 1.5 microseconds.

That limit allows for the worst case: a maximum-payload data packet may be queued ahead of it.

After a link command arrives, it must be processed within 200 nanoseconds.

When a header packet is deferred, a hub must set the DL bit in the link control word.

A device or host may set it, but does not have to.

A retry, a link in Recovery, zero partner credit, or a busy transmit buffer can all defer it.

Section 7.2.4 says DL only has meaning on an ITP.

A device that syncs its clock from ITPs should ignore timestamps with DL set.

A retry does not change the 12 bytes of header information, so the CRC-16 stays the same.

What changes is the link control word and its own CRC-5.

## Recap

A 16-byte header is 12 bytes of info, a CRC-16, and the link control word. Framing is extra.

Payloads are at most 1024 bytes, plus a CRC-32.

NRDY and ERDY replace NAK on the bus.

Sequence numbers wrap at 8 or 16. Credits are split by traffic class. They are separate counts.

Answer LGOOD or LBAD within 3.0 microseconds for SuperSpeed, 1.5 for SuperSpeedPlus.

DL means a header was deferred. When syncing a clock, drop ITPs with DL set.

## Next

Next episode is the link state machine.

Rx.Detect finds the partner, Polling trains the link, and then it enters U0.

The Polling.LFPS timeout is 360 milliseconds. A failed training never lands in U0.
