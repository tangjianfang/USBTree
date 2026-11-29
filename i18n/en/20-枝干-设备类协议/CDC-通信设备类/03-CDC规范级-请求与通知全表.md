---
title: "CDC Specification Appendix: Complete Tables of Requests, Notifications, and Functional Descriptors"
layer: 枝干/设备类协议
section: CDC-通信设备类
doc-path: 20-枝干-设备类协议/CDC-通信设备类/03-CDC规范级-请求与通知全表.md
---
# CDC Specification Appendix: Complete Tables of Requests, Notifications, and Functional Descriptors

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [CDC] → appendix [specification quick reference]
> ⬆️ Parent: [00-CDC概述.md](00-CDC概述.md)
> 📖 Every value is taken from **CDC 1.2** (core specification Table 4/5/13/19, §6.2/6.3), **PSTN 1.2**, **ECM 1.2**, and **WMC 1.1** (the same zip cache; see [../../80-参考资料/README.md](../../80-参考资料/README.md)). Models and driver practice are in [01-虚拟串口ACM.md](01-虚拟串口ACM.md) / [02-网络子类ECM-NCM-RNDIS.md](02-网络子类ECM-NCM-RNDIS.md).

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("CDC specification appendix:<br/>requests,<br/>notifications, and functional descriptors"))
    Class codes,<br/>the full subclass table, and protocol codes
    Complete class-specific request table
      ECM request payload details
    Complete class-specific notification table
    Complete functional-descriptor subtype table
    Core functional descriptors, field by field
```

## 1. Class codes, the full subclass table, and protocol codes

Interface classes: the communications control interface is `bInterfaceClass=0x02 (COMM)`; the data interface is `0x0A (Data Interface Class)` (its unused subclass is filled with 0).

**Complete communications-interface subclass table (CDC 1.2 Table 4, 0x00–0x0F):**

| Code | Subclass / model | Source | | Code | Subclass / model | Source |
|---|---|---|---|---|---|---|
| 00h | Reserved | — | | 08h | Wireless Handset Control Model (WHCM) | WMC1.1 |
| 01h | Direct Line Control Model (direct connection) | PSTN1.2 | | 09h | Device Management | WMC1.1 |
| 02h | Abstract Control Model (ACM, virtual serial port) | PSTN1.2 | | 0Ah | Mobile Direct Line Model (MDLM) | WMC1.1 |
| 03h | Telephone Control Model | PSTN1.2 | | 0Bh | OBEX | WMC1.1 |
| 04h | Multi-Channel Control Model | ISDN1.2 | | 0Ch | Ethernet Emulation Model (EEM) | EEM1.0 |
| 05h | CAPI Control Model | ISDN1.2 | | 0Dh | Network Control Model (NCM) | NCM1.0 |
| 06h | Ethernet Networking Control Model (ECM) | ECM1.2 | | 0Eh | Mobile Broadband Interface Model (MBIM)* | MBIM1.0 |
| 07h | ATM Networking Control Model | ATM1.2 | | 0Fh–7Fh reserved / 80h–FEh vendor | | |

\* 0Eh/MBIM is not in the CDC 1.2 table. It is taken from the MBIM 1.0 specification (that document is not cached in the zip). Cite it with care.

**Communications-interface protocol codes (CDC 1.2 Table 5):** `00h` no class protocol, `01h` AT commands (ITU-T V.250), `02h` PCCA-101 AT, `03h` PCCA-101 & Annex O, `04h` GSM 07.07 AT, `05h` 3GPP 27.007 AT, `06h` C-S0017-0 (CDMA TIA AT), `07h` USB EEM, `08h–FDh` an external protocol declared by a Command Set Functional Descriptor, `FEh` reserved, `FFh` vendor-specific.

**Data-interface protocols (Table 7 summary):** `00h` none, `01h` Network Transfer Block (NCM's NTB, the only class-protocol value on the data interface); `30h–32h+` ISDN BRI physical-layer protocols (I.430/HDLC and so on).

## 2. Complete class-specific request table (CDC 1.2 Table 19, 0x00–0x8A, grouped by sub-specification)
> 🔍 Adversarial spot check (evolve #20): SET_LINE_CODING=20h, SET_CONTROL_LINE_STATE=22h (PSTN), and SET_ETHERNET_PACKET_FILTER=**43h** (ECM — note the common mis-citation 0x0E) match the CDC 1.2 text.


Every class request uses bmRequestType: SET=`00100001b (0x21)`, GET=`10100001b (0xA1)`; the recipient is the communications interface (wIndex = interface number, wValue is usually 0 or a selector).

| Code | Request | Model / source | wValue / data payload |
|---|---|---|---|
| 00h | SEND_ENCAPSULATED_COMMAND | Core §6.2.1 | OUT: wLength = command length, Data = protocol command (AT and so on) |
| 01h | GET_ENCAPSULATED_RESPONSE | Core §6.2.2 | IN: Data = the response to the previous command (may be read in pieces) |
| 02h | SET_COMM_FEATURE | PSTN1.2 | OUT: wValue = Feature Selector (00h ABSTRACT_STATE / 01h COUNTRY_SETTING), Data = 2B state |
| 03h | GET_COMM_FEATURE | PSTN1.2 | IN: same as above, returns the current feature |
| 04h | CLEAR_COMM_FEATURE | PSTN1.2 | Restore the default feature, no Data |
| 05h–0Fh | Reserved | — | — |
| 10h | SET_AUX_LINE_STATE | PSTN | wValue: 0 disconnect / 1 connect the auxiliary handset |
| 11h | SET_HOOK_STATE | PSTN | wValue: 0000h ON_HOOK / 0001h OFF_HOOK / 0002h SNOOPING (caller ID) |
| 12h | PULSE_SETUP | PSTN | wValue=FFFFh ends the pulse-dial hold; any other value = prepare |
| 13h | SEND_PULSE | PSTN | wValue = number of make/break pulse cycles |
| 14h | SET_PULSE_TIME | PSTN | High byte break ms, low byte make ms |
| 15h | RING_AUX_JACK | PSTN | wValue = ring count |
| 20h | **SET_LINE_CODING** | PSTN | OUT: 7-byte Line Coding structure (below) |
| 21h | **GET_LINE_CODING** | PSTN | IN: the same structure |
| 22h | **SET_CONTROL_LINE_STATE** | PSTN | wValue bitmap: D0 RTS (carrier, V.24-105), D1 DTR (terminal present, V.24-108/2) |
| 23h | **SEND_BREAK** | PSTN | wValue = break duration in ms; FFFFh = continuous break until 0000h is received |
| 30h | SET_RINGER_PARMS / 31h GET_RINGER_PARMS | PSTN | Ringer-parameter structure |
| 32h | SET_OPERATION_PARMS / 33h GET_OPERATION_PARMS | PSTN | Dial / wait parameters |
| 34h | SET_LINE_PARMS / 35h GET_LINE_PARMS | PSTN | Line-parameter structure |
| 36h | DIAL_DIGITS | PSTN | Data = dial-string structure |
| 37h | SET_UNIT_PARAMETER / 38h GET_UNIT_PARAMETER / 39h CLEAR_UNIT_PARAMETER | ISDN | Unit parameters |
| 3Ah | GET_PROFILE | ISDN | IN: device configuration profile |
| 40h | SET_ETHERNET_MULTICAST_FILTERS | ECM | OUT: multicast MAC address table |
| 41h | SET_ETHERNET_POWER_MANAGEMENT_PATTERN_FILTER | ECM | OUT: power-management wake pattern filter |
| 42h | GET_ETHERNET_POWER_MANAGEMENT_PATTERN_FILTER | ECM | IN: read filter state |
| 43h | SET_ETHERNET_PACKET_FILTER | ECM | wValue bitmap (broadcast / multicast / unicast and so on, ECM §6.3.x); **note that older network write-ups often wrongly say 0x0E; the specification value is 43h** |
| 44h | GET_ETHERNET_STATISTIC | ECM | IN: statistics-counter structure |
| 50h | SET_ATM_DATA_FORMAT / 51h GET_ATM_DEVICE_STATISTICS / 52h SET_ATM_DEFAULT_VC / 53h GET_ATM_VC_STATISTICS | ATM | ATM data format / statistics |
| 60h–7Fh | Requests reserved for the MDLM semantic model (32 of them) | WMC1.1 Table 5-4 | The concrete values are defined by the semantic model declared in the MDLM Detail descriptor |
| 80h | GET_NTB_PARAMETERS | NCM1.0 | IN: NTB parameter structure (NTB format, buffer size, and so on) |
| 81h | GET_NET_ADDRESS / 82h SET_NET_ADDRESS | NCM1.0 | 6-byte MAC address |
| 83h | GET_NTB_FORMAT / 84h SET_NTB_FORMAT | NCM1.0 | wValue: 0001h = 16-bit NTB, 0002h = 32-bit NTB |
| 85h | GET_NTB_INPUT_SIZE / 86h SET_NTB_INPUT_SIZE | NCM1.0 | 4-byte dwNtbInMaxSize |
| 87h | GET_MAX_DATAGRAM_SIZE / 88h SET_MAX_DATAGRAM_SIZE | NCM1.0 | 2-byte maximum datagram (added in NCM1.0) |
| 89h | GET_CRC_MODE / 8Ah SET_CRC_MODE | NCM1.0 | wValue: 0000h no CRC / 0001h 32-bit CRC |
| 8Bh–FFh | Reserved | — | — |

**COMM_FEATURE selectors (PSTN Table 14, wValue of SET/GET/CLEAR_COMM_FEATURE):**

| Selector | Code | Data length | Meaning |
|---|---|---|---|
| ABSTRACT_STATE | 01h | 2 | Bitmap: D0 = call-management information is multiplexed onto the data-class interface; D1 = Idle (the interface pauses send and receive) — valid only for the ACM model |
| COUNTRY_SETTING | 02h | 2 | ISO3166 country code; must match the Country Selection functional descriptor |

**Line Coding structure (PSTN Table 17, the core of a virtual serial port):**

| Offset | Field | Value |
|---|---|---|
| 0 | dwDTERate (4B) | Baud rate in bps (LE) |
| 4 | bCharFormat (1B) | Stop bits: 0 = 1 bit, 1 = 1.5 bits, 2 = 2 bits |
| 5 | bParityType (1B) | 0 = None, 1 = Odd, 2 = Even, 3 = Mark, 4 = Space |
| 6 | bDataBits (1B) | Data bits 5/6/7/8/16 |

### 2.1 ECM request payload details (ECM 1.2 §6.2)

| Request | wValue | wLength / Data |
|---|---|---|
| SET_ETHERNET_MULTICAST_FILTERS (40h) | Filter count N | N×6-byte multicast MAC list (network byte order); changing one entry requires resending the whole table |
| SET_ETHERNET_POWER_MANAGEMENT_PATTERN_FILTER (41h) | Filter number | Power-management wake-pattern structure: MaskSize(2B)+Mask+Pattern (the pattern matches from the Ethernet frame DA); wLength=0 means clear that filter |
| GET_ETHERNET_POWER_MANAGEMENT_PATTERN_FILTER (42h) | Filter number | Returns a 2B Boolean: 0x0001 active / 0x0000 not set or will not fit |
| SET_ETHERNET_PACKET_FILTER (43h) | Filter bitmap | No Data. Bitmap: D0 PACKET_TYPE_PROMISCUOUS, D1 ALL_MULTICAST, D2 DIRECTED, D3 BROADCAST, D4 MULTICAST (multicast in the list); D5–D15 reserved |
| GET_ETHERNET_STATISTIC (44h) | Statistics feature selector | Returns a 4B unsigned count (accumulated since power-on / reset, wraps) |

Statistics feature selectors (ECM Table 9): `01h XMIT_OK`, `02h RCV_OK`, `03h XMIT_ERROR`, `04h RCV_ERROR`, `05h RCV_NO_BUFFER`, `06h–0Bh DIRECTED/MULTICAST/BROADCAST_BYTES/FRAMES_XMIT`, `0Ch–11h …_RCV` (4B each).

## 3. Complete class-specific notification table (CDC 1.2 §6.3 + PSTN Table 30 + ECM Table 11)

Notifications travel on the communications interface's **interrupt IN endpoint**, with a fixed `bmRequestType=10100001b (0xA1)` and wIndex = interface number.

| Code | Notification | Source | wValue / wLength / Data |
|---|---|---|---|
| 00h | NETWORK_CONNECTION | Core/PSTN/ECM | wValue 0 = disconnected, 1 = connected; wLength=0 |
| 01h | RESPONSE_AVAILABLE | Core/PSTN | The host should send GET_ENCAPSULATED_RESPONSE; wLength=0 |
| 08h | AUX_JACK_HOOK_STATE | PSTN | wValue 0 = On hook / 1 = Off hook |
| 09h | RING_DETECT | PSTN | POTS line ringing; wLength=0 |
| 20h | SERIAL_STATE | PSTN | wLength=2, UART status bitmap (below) |
| 28h | CALL_STATE_CHANGE | PSTN | wValue high byte = call index, low byte = state change; Data = variable-length extra information (caller ID and so on) |
| 29h | LINE_STATE_CHANGE | PSTN | Line-state change |
| 2Ah | CONNECTION_SPEED_CHANGE | Core/ECM | wLength=8: DLBitRate(4B)+ULBitRate(4B), bps; the specification requires this notification immediately after every NETWORK_CONNECTION |
| 40h–5Fh | Notifications reserved for the MDLM semantic model (32 of them) | WMC1.1 Table 5-5 | Defined by the semantic model |
| 0Ah–07h/21h–27h/2Bh–3Fh/60h–FFh | Reserved | — | — |

**SERIAL_STATE UART bitmap (PSTN Table 31):** D0 bRxCarrier (DCD, V.24-109), D1 bTxCarrier (DSR, V.24-106), D2 bBreak, D3 bRingSignal, D4 bFraming, D5 bParity, D6 bOverRun; D7–D15 reserved. One-shot signals (break / ring / overrun) clear themselves after the notification and are sent again only when the state changes again; carrier-class signals are notified only on a change.

## 4. Complete functional-descriptor subtype table (CDC 1.2 Table 13, inside CS_INTERFACE)

Common functional-descriptor format: `bFunctionLength(1) | bDescriptorType=0x24 CS_INTERFACE(1) | bDescriptorSubtype(1) | type-specific fields…`, placed in the class-specific trailer of the interface descriptor, and it must start with Header.

| Subtype | Functional descriptor | | Subtype | Functional descriptor |
|---|---|---|---|---|
| 00h | Header | | 0Dh | Multi-Channel Management (ISDN) |
| 01h | Call Management (PSTN) | | 0Eh | CAPI Control Management (ISDN) |
| 02h | Abstract Control Management (PSTN/ACM) | | 0Fh | Ethernet Networking (ECM) |
| 03h | Direct Line Management (PSTN/DLM) | | 10h | ATM Networking |
| 04h | Telephone Ringer (PSTN) | | 11h | Wireless Handset Control Model (WMC) |
| 05h | Telephone Call & Line State Reporting (PSTN) | | 12h | Mobile Direct Line Model (WMC) |
| 06h | Union (core) | | 13h | MDLM Detail (WMC) |
| 07h | Country Selection (core) | | 14h | Device Management Model (WMC) |
| 08h | Telephone Operational Modes (PSTN) | | 15h | OBEX (WMC) |
| 09h | USB Terminal (PSTN) | | 16h | Command Set (WMC) |
| 0Ah | Network Channel Terminal (PSTN) | | 17h | Command Set Detail (WMC) |
| 0Bh | Protocol Unit (PSTN) | | 18h | Telephone Control Model (WMC) |
| 0Ch | Extension Unit (PSTN) | | 19h | OBEX Service Identifier (WMC) |
| 1Ah | NCM Functional Descriptor (NCM1.0) | | 1Bh–7Fh reserved / 80h–FEh vendor | |

Data-class functional descriptors (Table 14) have only `00h Header`; the rest are reserved / vendor. The MBIM functional-descriptor subtype is 0x1F (MBIM 1.0, not cached in the zip; cite with care).

## 5. Core functional descriptors, field by field

**Header (subtype 00h, core Table 15):**

| Offset | Field | Value |
|---|---|---|
| 0 | bFunctionLength | 5 |
| 1 | bDescriptorType | 0x24 (CS_INTERFACE) |
| 2 | bDescriptorSubtype | 0x00 |
| 3 | bcdCDC | Specification version; a 1.2 device = 0x0120 (BCD, LE) |

**Union (subtype 06h, core Table 16):**

| Offset | Field | Description |
|---|---|---|
| 0 | bFunctionLength | 5+N |
| 1 | bDescriptorType | 0x24 |
| 2 | bDescriptorSubtype | 0x06 |
| 3 | bControlInterface | Controlling interface number (the communications interface) |
| 4– | bSubordinateInterface0..N-1 | Subordinate interface numbers that are bundled (the data interface and so on); the host uses this to pair an ECM/ACM control interface with its data interface |

**Call Management (subtype 01h, PSTN Table 3):**

| Offset | Field | Description |
|---|---|---|
| 0 | bFunctionLength | 5 |
| 1 | bDescriptorType | 0x24 |
| 2 | bDescriptorSubtype | 0x01 |
| 3 | bmCapabilities | D0: 1 = the device itself handles call management; D1: 1 = call-management information may travel on the data-class interface (when D0=0, D1 must be 0) |
| 4 | bDataInterface | Data interface number used for call management (fill 0 if unused) |

**Abstract Control Management (subtype 02h, PSTN Table 4):**

| Offset | Field | Description |
|---|---|---|
| 0 | bFunctionLength | 4 |
| 1 | bDescriptorType | 0x24 |
| 2 | bDescriptorSubtype | 0x02 |
| 3 | bmCapabilities | D0: supports SET/GET/CLEAR_COMM_FEATURE; D1: supports SET_LINE_CODING + SET_CONTROL_LINE_STATE + GET_LINE_CODING + the SERIAL_STATE notification; D2: supports SEND_BREAK; D3: supports the NETWORK_CONNECTION notification; D4–D7 reserved. A typical virtual-serial device uses **0x02** or **0x06** |

**Direct Line Management (subtype 03h, PSTN Table 5):**

| Offset | Field | Description |
|---|---|---|
| 0 | bFunctionLength | 4 |
| 1 | bDescriptorType | 0x24 |
| 2 | bDescriptorSubtype | 0x03 |
| 3 | bmCapabilities | D0: supports PULSE_SETUP + SEND_PULSE + SET_PULSE_TIME; D1: supports SET_AUX_LINE_STATE + RING_AUX_JACK + the AUX_JACK_HOOK_STATE notification; D2: pulse dialing needs an extra PULSE_SETUP to release the hold circuit; D3–D7 reserved |

Country Selection (subtype 07h, core Table 17): iCountryCodeRelDate (1, string index, date format ddmmyyyy) + wCountryCode0..N-1 (2B each, ISO3166 hexadecimal codes).

**Ethernet Networking (subtype 0Fh, ECM §5.3):**

| Offset | Field | Description |
|---|---|---|
| 0 | bFunctionLength | 13 |
| 1 | bDescriptorType | 0x24 |
| 2 | bDescriptorSubtype | 0x0F |
| 3 | iMACAddress | String index: the MAC address string (stored as UTF-16LE hexadecimal text in a String Descriptor) |
| 4 | bmEthernetStatistics (4B) | Bitmap: which Table 9 statistics counters the device supports |
| 8 | wMaxSegmentSize (2B) | Maximum frame segment on the segment (CRC excluded; Ethernet is usually 1514) |
| 10 | wNumberMCFilters (1B) | Number of multicast-address filters that can be supported, and capability bits |
| 11 | wNumberPowerFilters (1B) | Number of power-management pattern filters |

NCM functional descriptor (subtype 1Ah, NCM1.0 §5.3): bMasterInterface / bSlaveInterface0 (an NCM-flavored repeat of the Union declaration) + bmNetworkCapabilities (D0 = supports extended statistics? defined bit by bit — the zip does not contain the NCM original; field details follow NCM 1.0).

## Related nodes

- Parent sub-branch: [00-CDC概述.md](00-CDC概述.md); practice: [01-虚拟串口ACM.md](01-虚拟串口ACM.md) / [02-网络子类ECM-NCM-RNDIS.md](02-网络子类ECM-NCM-RNDIS.md)
- Cached originals: [../../80-参考资料/README.md](../../80-参考资料/README.md) (CDC-1.2.zip: core, PSTN, ECM, ISDN, ATM, and WMC PDFs)
