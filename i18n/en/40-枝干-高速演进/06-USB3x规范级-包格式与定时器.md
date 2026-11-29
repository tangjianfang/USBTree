---
title: "USB 3.x at spec level: packet formats and timers"
layer: 枝干/高速演进
doc-path: 40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md
---
# USB 3.x at spec level: packet formats and timers

> 🌿 Knowledge-tree location: trunk → branch [High-speed evolution] → leaf
> Drill-down prerequisite: [04-USB3x包格式与LTSSM.md](04-USB3x包格式与LTSSM.md) · Next leaf: [07-USB4规范级-配置空间与隧道.md](07-USB4规范级-配置空间与隧道.md)
> Trunk foundation: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md) · [../10-树干-USB核心/11-错误处理与可靠性.md](../10-树干-USB核心/11-错误处理与可靠性.md)
> Spec-text cache index: [../80-参考资料/README.md](../80-参考资料/README.md)

[Leaf 04](04-USB3x包格式与LTSSM.md) gave the link-layer panorama. This leaf drills in field by field against the USB 3.2 specification (the local cache `80-参考资料/usb-core/USB3.2-Specification-2018.zip` contains `USB 3.2 Revision 1.0.pdf`, called the USB 3.2 spec below): the 16-byte layout of the Header Packet, the full TP/LMP subtype tables, the ITP structure, the ordered-set family, and link commands plus credit-management/retransmission timing. Every number is taken from the PDF parse. Where the parse is misaligned, the text says so explicitly. A value that cannot be verified is not written.

## 1. The four packet classes and the Header Packet skeleton

| Type | Full name | Addressing/routing | Responsibility (USB 3.2 spec §8.2) |
|---|---|---|---|
| LMP | Link Management Packet | Carries no address, **not routable**, only the two ends of the link | The link's own management and test |
| TP | Transaction Packet | Route String + Device Address, through the whole path | Flow control, halt, notification; no data payload |
| DP | Data Packet | Same as above | DPH (header) + DPP (payload + CRC-32) |
| ITP | Isochronous Timestamp Packet | No address, **multicast** to every link that is in U0 and has finished port configuration | The host broadcasts a timestamp |

On-wire structure (§7.2.1.1):

- A protocol-layer Header Packet = **12 B of header information + 2 B CRC-16 + 2 B Link Control Word = 16 B**.
- Gen 1: add a 4-symbol framing delimiter HPSTART (3×SHP + EPF), 20 symbols in all.
- Gen 2: a non-deferred DPH switches to DPHSTART (3×DPHP + EPF), and a **Length-field replica** is appended after the LCW (24 B), for single-bit error tolerance. A deferred DPH still uses HPSTART and has no replica.
- The common claim "a Header Packet is 32 bytes" is a rough count that includes framing symbols/buffer granularity. The specification's protocol-layer count is the 16 B above plus framing symbols.

CRC implementation (§7.2.1.1.2): the CRC-16 polynomial is **100Bh**, initial value FFFFh, the remainder is inverted, and the constant residue at the receiver is **F6AAh** — different from the CRC-16 of USB 2.0. CRC-5 (used by the LCW) has polynomial 00101b, initial value 11111b, residue 01100b.

## 2. 16-byte field layout (DW0–DW3)

Taking a TP as the example (USB 3.2 spec Figure 8-2, Table 8-13; bit order follows the specification table):

| DW | Bit field (bit) | Field | Description |
|---|---|---|---|
| 0 | 4:0 | Type | Table 8-1, 5 bits, see §3 |
| 0 | 24:5 | Route String / Reserved (20 b) | A downstream packet is routed by the hub; set to 0 when the device sends upstream (§8.9: a 4-bit port number per hub level, Hub Depth×4 is the offset) |
| 0 | 31:25 | Device Address (7 b) | 1–127; 0 is the default address (§8.8) |
| 1 | 3:0 | SubType | TP subtype, see §3 |
| 1 | 5:4 | Rsvd | 0 |
| 1 | 6 | rty (ACK only) | Request to resend a data packet |
| 1 | 7 | D (Direction) | 0=Host→Device, 1=Device→Host |
| 1 | 11:8 | Ept Num (4 b) | Endpoint number |
| 1 | 14:12 | TT (Transfer Type, valid for SSP only) | 100b=Control and others; reserved as 0 in SS mode |
| 1 | 15 | HE (ACK only) | Header Error indication |
| 1 | 20:16 | NumP (ACK/ERDY semantics only) | Number of buffers that can be received |
| 1 | 25:21 | Seq Num (5 b) | Data-packet sequence number |
| 1 | 30:26 | Rsvd (TPF bit group) | 0 |
| 1 | 31 | PP (Packet Pending, ACK only) | The host still has data |
| 2 | 15:0 | Stream ID (SSP stream) | A streaming endpoint |
| 2 | 31:29 | NBI / DBI / RWRPA / SSI flag group | Differs by direction/TP (Table 8-13; **the bit-field parse is misaligned; the specification table wins**) |
| 3 | 15:0 | CRC-16 | Covers the first 12 B |
| 3 | 31:16 | Link Control Word | See the table below |

> LMP/ITP do not carry a Route String or a Device Address (not routable). The high bits of DW0 are their own fields, such as a timestamp. DW1/DW2 of a DPH carry fields such as Data Length. Per-packet differences follow the tables in §8.3–§8.7.

Link Control Word (§7.2.1.1.3, Table 8-2; the offset is written as 3:bit):

| Bit field (SS) | Bit field (SSP) | Field | Description |
|---|---|---|---|
| 3:16–3:18 | 3:16–3:19 | Header Sequence Number | 0–7 (SS) / 0–15 (SSP) |
| 3:19–3:21 | 3:20–3:21 | Reserved | 0 |
| 3:22–3:24 | 3:22–3:24 | Hub Depth | Valid only for a Deferred packet, 0–4 |
| 3:25 | 3:25 | DL (Delayed) | The packet was delayed/resent; once set along the path, it is not cleared |
| 3:26 | 3:26 | DF (Deferred) | Only a hub may set it: the target downstream port is in U1/U2 |
| 3:27–3:31 | 3:27–3:31 | CRC-5 | Protects the first 11 bits |

## 3. The Type field and the full TP subtype table

## 3.5 Gen 2 special-symbol 8-bit encoding (Table 6-2, extracted for evolve #29)

| Symbol | Name | Gen 1 (8b/10b K-code) | Gen 2 (128b/132b) | Description |
|---|---|---|---|---|
| SKP | Skip | K28.1 | CCh | Bit-rate compensation; may be inserted/deleted dynamically; Gen2 SSP is not scrambled |
| SKPEND | Skip End | Not applicable | 33h | The boundary between a SKP OS and what follows; not scrambled |
| SDP | Start Data Packet | K28.2 | 96h | Start of a data-packet payload; Gen2 is scrambled and only in a data block |
| EDB | End Bad | K28.3 | 69h | End of an aborted (nullified) packet |



Type (Table 8-1): **LMP=00000b, TP=00100b, DPH=01000b, ITP=01100b**; the rest are reserved.
> 🔍 Adversarial spot-check (evolve #43): the four values match the body of USB 3.2 specification Table 8-1 (re-extracted with -table), item by item.


TP SubType (Table 8-12, 4 bits):

| Value | TP | Use and key fields (§8.5, each subsection) |
|---|---|---|
| 0000b | Reserved | — |
| 0001b | ACK | IN: the host requests and acknowledges; OUT: the device acknowledges and reports NumP; carries rty/PP (§8.5.1) |
| 0010b | NRDY | Endpoint not ready (Not Ready), device→host (§8.5.2) |
| 0011b | ERDY | Endpoint ready (Endpoint Ready); the device actively reports the NumP it can receive/send (§8.5.3) |
| 0100b | STATUS | The status stage of a control transfer (§8.5.4) |
| 0101b | STALL | Endpoint halted / request not supported (§8.5.5) |
| 0110b | DEV_NOTIFICATION | Device notification: Function Wake, LTM (latency tolerance message), Bus Interval Adjustment, Sublink Speed (§8.5.6) |
| 0111b | PING | The host probes that the link/device is present (§8.5.7) |
| 1000b | PING_RESPONSE | The response to PING (§8.5.8) |
| 1001b–1111b | Reserved | — |

## 4. LMP subtype table and the port-configuration flow

LMP SubType (Table 8-3, 4 bits, offset 0:5):

| Value | LMP | Use (§8.4, each subsection) |
|---|---|---|
| 0000b | Reserved | — |
| 0001b | Set Link Function | Includes the Force_LinkPM_Accept bit: force acceptance of LGO_U1/U2 (§8.4.2) |
| 0010b | U2 Inactivity Timeout | Carries an 8-bit timeout value (§8.4.3) |
| 0011b | Vendor Device Test | Reserved for vendor test (§8.4.4) |
| 0100b | Port Capability | Port-capability advertisement (§8.4.5) |
| 0101b | Port Configuration | Port configuration (the result of speed/lane negotiation is sent down, §8.4.6) |
| 0110b | Port Configuration Response | Configuration response (§8.4.7) |
| 0111b | Precision Time Management | Related to PTM/LDM (link delay measurement) (§8.4.8) |
| 1000b–1111b | Reserved | — |

**Handshake order for entering U0** (precondition 4 of §7.2.4.2.1, §8.4.5–8.4.7):

```mermaid
flowchart TB
  A["Link training complete, enter U0"] --> B["Header Sequence Number advertisement"]
  B --> C["Rx Header Buffer Credit advertisement"]
  C --> D["Port Capability LMP exchange"]
  D --> E["Port Configuration LMP sent down"]
  E --> F["Port Configuration Response LMP confirmation"]
  F --> G["Port configuration complete before<br/>TP/DP may be forwarded and ITP received"]
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class A,B,C,D,E,F,G hw
```

## 5. ITP structure

ITP (§8.7, Table 8-26): the host sends it inside **every bus interval** (125 µs), and only when the root-port link is in U0. It produces no response. It starts within tIsochronousTimestampStart after entering U0. Fields:

| DW | Field | Bit field | Description |
|---|---|---|---|
| 0 | Type | 4:0 | 01100b |
| 0 | ITS (Isochronous Timestamp) | 31:5 | Low 14 bits = the 125 µs bus-interval counter (wraps at 0x3FFF); high 13 bits = Delta (time from the previous bus-interval boundary, in units of tIsochTimestampGranularity; if it would cross the boundary, the nearest value is taken) |
| 1 | Bus Interval Adjustment Control | 7:0 | **Deprecated in this revision**, set to 0 |
| 1 | Correction | 20:8 | Negative-delay correction accumulated through a PTM hub (same granularity); the host sets it to 0 |
| 2 | Reserved | — | 0 |
| 3 | CRC-16 + LCW | — | Same as other header packets |

If a received ITP has the DL bit of the LCW set, the timestamp may be badly wrong, and the device may ignore it.

## 6. Ordered sets and framing symbols

The full set of Gen 2 control blocks (§6.3.2.2): **TS1, TS2, TSEQ, SYNC, SKP, SDS**.

| Ordered set | Use | When it appears |
|---|---|---|
| TSEQ | The initial training sequence used for equalization training | Polling.RxEQ; SKP must not be inserted during Gen 1 (§6.4.1.1.1) |
| TS1 / TS2 | Link-parameter exchange, state negotiation | Every retraining occasion: Polling, Recovery, Hot Reset, Loopback, and others |
| SYNC | Scrambler reset/block alignment | Gen 2 forcibly inserts one every 16,384 TSEQ (§6.3.2.3 rule 10) |
| SKP (+SKPEND) | Clock compensation | Inserted periodically; in Gen 2 it is delimited by ending with SDP |
| SDS | Start-of-data-stream mark | In front of a Gen 2 data-block stream (128b/132b) |

Framing/control symbols (Table 6-2; Gen 1 values are reliable; Gen 2 values list only those the parse confirmed):

| Symbol | Gen 1 | Gen 2 | Meaning |
|---|---|---|---|
| SKP | K28.1 | CCh | Compensate frequency offset |
| SKPEND | — | 96h | End of a SKP run (not scrambled) |
| SDP | K28.2 | 69h | Start of a data packet |
| EDP | K28.3 | (parse misaligned; see the specification) | End of a data packet |
| EDB | — | 9Ah | End of an aborted (nullified) packet |
| SUB | K28.4 | (see the specification) | Replacement symbol for a decode error |
| COM | K28.5 | (see the specification) | Symbol alignment |
| SHP | K27.7 | (65h/4Bh misaligned; see the specification) | Start of a Header Packet |
| DPHP | — | Same as above | Start of a Gen 2 non-deferred DPH |
| SLC | K30.7 | (see the specification) | Start of a Link Command |
| EPF | K23.7 | E1h/36h (misaligned; see the specification) | End of a packet frame |
| SDS | — | (see the specification) | Start of a data stream |

> The PDF extract of Table 6-2 has row misalignment in the Gen 2 column. Only the four values SKP/SKPEND/SDP/EDB can be paired reliably. The rest follow specification Table 6-2. Also note: **EIEOS, RESET, FTS, and CDRSYNC belong to USB4's link-training ordered sets** (USB4 specification §4.2). They do not exist in the USB 3.2 specification. See [07-USB4规范级-配置空间与隧道.md](07-USB4规范级-配置空间与隧道.md) for detail.

## 7. Link Commands

Structure (Table 7-3): 8 symbols = SLC×3 + EPF + **a 16-bit link-command word + its replica**. The command word = 11 bits of command information + CRC-5 (the same algorithm as the LCW).

Command fields (Table 7-4): Class=b10:9, Type=b8:7, SubType=b6:4 and b3:0.

| Class:Type | Command | Meaning (Table 7-5) |
|---|---|---|
| 00 | LGOOD_n (n=sequence number) | Acknowledge that the Header Packet of the corresponding sequence number was received (SS: n=0–7; SSP: 0–15) |
| 00 | LCRD_x / LCRD1_x / LCRD2_x | Rx Header Buffer credit (x=A–G; Type1 and Type2 traffic each have a set) |
| 00 | LBAD | A bad-sequence-number HP was received; retransmission is required |
| 00 | LRTY | Ask the far end to retransmit (a retransmitted HP does not change CRC-16) |
| 01 | LGO_U1 / LGO_U2 / LGO_U3 | Request entry into a low-power link state |
| 01 | LAU / LXU / LPMA | Accept/reject a low-power request / power-management acknowledgement |
| 10 | LUP / LDN | A port in U0 announces that it is present (up/down) |

In Gen 2x2 each class of credit expands from A–D to **A–G** (3 more, §7.2.2.2). Traffic classes: Type 1 = periodic DP, TP, ITP, LMP; Type 2 = asynchronous DP.

## 8. Credit management and Replay retransmission timing

- **Credit initialization**: after entering U0, the Header Sequence Number advertisement and the Rx Header Buffer Credit advertisement are done first (§7.2.4.1; low-power transition conditions §7.2.4.2.1-4 require both to be complete). Credit is returned with LCRD_x, representing an empty slot in the far end's "Remote Rx Header Buffer."
- **Retransmission (Replay) mechanism**: the sender waits for LGOOD_n. If the receiver's CRC-16/CRC-5 check fails, or the sequence number is wrong, it returns LBAD, and the sender triggers retransmission with LRTY. A retransmitted HP sets the DL bit of the LCW.
- **Timing** (Tables 7-7/7-8, all §7.2.4):

| Timer | Value | Meaning |
|---|---|---|
| PENDING_HP_TIMER | 10 µs | Wait for an LGOOD_n/LBAD acknowledgement |
| CREDIT_HP_TIMER | 5,000 µs | Wait for far-end credit |
| LGOOD/LBAD acknowledgement deadline | SS 3.0 µs / SSP 1.5 µs | Must acknowledge after an HP is received |
| Link-command processing deadline | 200 ns | The processing window after a command is received |
| PM_LC_TIMER / PM_ENTRY_TIMER | 4/8 µs, 8/16 µs (x1/x2) | Low-power entry |
| Ux_EXIT_TIMER / U1_MIN_RESIDENCY_TIMER | 6,000 µs / 3 µs | Low-power exit/residency |

Timer tolerance is 0–+50% (§7.5). The full LTSSM state-timeout table is in [../90-附录/03-时序参数全表.md](../90-附录/03-时序参数全表.md).

## 9. DFP / UFP transfer-direction terms

| Term | Full name | Position |
|---|---|---|
| DFP | Downstream Facing Port | The host-side port and a hub's downstream-direction port. LTSSM Polling.PortConfig splits into (DFP)/(UFP) variants (§7.5.4.6). It is responsible for starting Hot Reset |
| UFP | Upstream Facing Port | The device-side port and a hub's upstream-direction port |
| Host | — | The only one that may start an ITP (§8.7); the initiator of a control transfer |
| Device | — | Actively reports with ERDY/DEV_NOTIFICATION (§8.5.3/8.5.6) |

Low-power request direction: either port may send LGO_Ux, and the far end answers with LAU/LXU (§7.2.4.2) — different from USB 2.0, where "only the host can start suspend."

## 10. Comparison with the USB 2.0 packet system

| Dimension | USB 2.0 | USB 3.x |
|---|---|---|
| Broadcast token | OUT/IN/SETUP broadcast | No token; Route String point-to-point routing |
| Retransmission unit | A transaction (3 packets) | A single Header Packet (LGOOD/LBAD/LRTY) |
| Flow control | NAK handshake | NumP credit + LCRD buffer credit |
| Sync header | SYNC of 8/32 bits | HPSTART of 4 symbols + a 16 B header |
| Check | CRC5/CRC16 | CRC-16 (header) + CRC-32 (DPP) + HEC-class framing tolerance |

## Related nodes

- [04-USB3x包格式与LTSSM.md](04-USB3x包格式与LTSSM.md): link-layer overview and the LTSSM state diagram
- [05-USB4深入-路由隧道与配置.md](05-USB4深入-路由隧道与配置.md): the USB4 system context
- [07-USB4规范级-配置空间与隧道.md](07-USB4规范级-配置空间与隧道.md): USB4 transport-layer packets and ordered-set additions
- [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md): the USB 2.0 packet-format foundation
- [../10-树干-USB核心/11-错误处理与可靠性.md](../10-树干-USB核心/11-错误处理与可靠性.md): retransmission and error-recovery semantics
- [../90-附录/03-时序参数全表.md](../90-附录/03-时序参数全表.md): the LTSSM/LFPS timing-parameter summary
