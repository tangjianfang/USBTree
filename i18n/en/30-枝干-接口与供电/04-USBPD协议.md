---
title: "USB PD protocol"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/04-USBPD协议.md
---
# USB PD protocol

> 🌿 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Back: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md) ｜ Sibling: [02-USBType-C详解.md](02-USBType-C详解.md) ｜ [05-AlternateMode与E-marker.md](05-AlternateMode与E-marker.md)

USB Power Delivery (PD) is the power-negotiation protocol that runs on the **CC wire**: the Source advertises what it can supply (PDO), the Sink requests what it needs (RDO), and the two sides talk in message frames. PD also carries role management (power/data role swap) and cable-chip (E-marker) communication. It is the hub of the modern Type-C ecosystem.

## 1. Physical layer: BMC on CC

- After the connection is established, the CC wire switches from "resistor encoding" to **BMC (Biphase Mark Coding)** modulated communication, at about **300 kbps**;
- **Half duplex**: only one sender is on CC at a time, and every transmission must receive the far end's GoodCRC response (retransmit on timeout);
- Line coding is 4b5b + BMC, with CRC-32 inside the frame. It is sent on only the **one** CC wire that matches the connection orientation;
- PD 1.0 once used BPSK carrier communication on VBUS. It was abandoned because the implementation was complex. From PD 2.0 on, CC+BMC is the single method.

## 2. Protocol-version evolution

| Version | Year | Key change |
| --- | --- | --- |
| PD 1.0 | 2012 | VBUS carrier communication; abandoned by the market |
| PD 2.0 | 2014 | Moved to CC+BMC; messages are **fixed length** (Header + a fixed maximum of 7 data objects, sent at the maximum length) |
| PD 3.0 | 2015/2016 | Messages are **variable length** (sent according to the object count); PPS (APDO) introduced; Extended Messages; a stronger base for message security |
| PD 3.1 | 2021 | **EPR** (Extended Power Range) introduced: 28/36/48 V, up to 240 W; AVS extended into the EPR tiers |
| PD 3.2 | 2023 | Consolidated 3.1 and the ECNs (including security and the EPR-mode entry flow); V1.2 is the last revision of the 3.2 series |
| PD 3.3 | 2026-10 | R3.3 V1.0 (2026-10-16) is the current usb.org revision: per the official Reorganization Guide, the content stays technically equivalent to 3.2 V1.2, with chapters reorganized; PDUSB Status and States was split out as a companion specification, and the BMC receiver design example was split out as a white paper |

Engineering effect: PD 2.0 and 3.0 message structures differ (fixed length vs variable length). The two sides use the Specification Revision bits in the Header to negotiate down to a common version.

## 3. Message-frame structure

Every PD message = a **16-bit Header** + 0–7 **32-bit data objects**.

### 3.1 Header bit-field table

| Bits | Field | Description |
| --- | --- | --- |
| 15 | Extended | 1 = extended message (may span multiple chunks; PD 3.0 chunked transfer) |
| 14:12 | Number of Data Objects | Count of following 32-bit objects (0–7) |
| 11:9 | Message ID | Message sequence number (cycles 0–7), used with GoodCRC for dedup/confirm |
| 8 | Port Power Role / Cable Plug | SOP message: power role (0=Sink, 1=Source); SOP'/SOP'': cable-plug-end identifier |
| 7:6 | Specification Revision | 00=Rev1, 01=Rev2 (PD 2.0), 10=Rev3 (PD 3.0) |
| 5 | Port Data Role | 0=UFP, 1=DFP |
| 4:0 | Message Type | Message type (see the table below) |

### 3.2 Common message types

| Type | Number | Direction/meaning |
| --- | --- | --- |
| GoodCRC | 1 (control) | Immediate response to any received message |
| Accept / Reject | 3 / 4 (control) | Accept/reject a request |
| PS_RDY | 6 (control) | The power supply has finished switching (voltage/current in place) |
| Get_Source_Cap | 7 (control) | The Sink actively asks for the PDO list |
| Soft_Reset | 13 (control) | Protocol-layer soft reset |
| Source_Capabilities | 1 (data) | The Source advertises the PDO list (at most 7) |
| Request | 2 (data) | The Sink requests one PDO (contains an RDO) |
| Sink_Capabilities | 4 (data) | Sink capability report |
| Vendor_Defined (VDM) | 15 (data) | Vendor extension: Discover Identity, Alt Mode, cable capability, and so on |

## 4. PDO type table

Each 32-bit object in Source_Capabilities is a PDO (Power Data Object):

| PDO type | Content | Description |
| --- | --- | --- |
| Fixed Supply | Fixed voltage + maximum current | 5 V must be the 1st; common tiers are 9/15/20 V |
| Battery | Voltage range + maximum power | Requested by power; battery-powered systems |
| Variable Supply (non-battery) | Vmin/Vmax + current | An adapter whose voltage may drift |
| APDO: PPS (Augmented) | Continuous inside 3.3–21 V, **20 mV steps**, current in 50 mA steps, renegotiable at any time | Direct-charge / constant-voltage constant-current closed loop; the mainstay of gaming-phone fast charge |
| APDO: EPR | Fixed tiers 28/36/48 V | PD 3.1; needs a 5 A E-marker cable; entering EPR mode requires a dedicated flow |
| APDO: AVS | Continuously adjustable voltage (100 mV step order of magnitude) | SPR tier 15–20 V, EPR tier higher; tier detail is in the specification |

### Power-tier quick reference

| Tier | Power | Tier | Power |
| --- | --- | --- | --- |
| 5 V/3 A | 15 W | 20 V/3 A | 60 W |
| 9 V/3 A | 27 W | 20 V/5 A | 100 W (PD 2.0/3.0 ceiling) |
| 12 V/3 A | 36 W | 28 V/5 A | 140 W |
| 15 V/3 A | 45 W | 36 V/5 A | 180 W |
| 9 V/5 A | 45 W | 48 V/5 A | **240 W (EPR ceiling)** |

## 5. Key RDO bits

The 32-bit object in a Request message is an RDO (Request Data Object). The core fields:

| Bit field | Field | Description |
| --- | --- | --- |
| 9:0 | Maximum operating current (10 mA/LSB) | Maximum current allowed for this tier |
| 19:10 | Operating current (10 mA/LSB) | Current actually needed now |
| 24 | No USB Suspend | Set to 1 when suspend is not allowed |
| 23 | USB Comm Capable | Capable of USB data communication |
| 27 | GiveBack | Supports dropping to the minimum operating current (weakened to a historical bit from PD 3.0 on) |
| 26 | Capability Mismatch | 1 = no Source tier fully meets the Sink's need; supply only the closest tier (evolve correction: it was once wrongly written as B27; kernel `RDO_CAP_MISMATCH`=26) |
| 31:28 | Object Position | 1–7: points at the PDO being requested inside Source_Capabilities (kernel `RDO_OBJ_POS_SHIFT`=28; evolve correction — it was once wrongly written as "EPR Mode"; entering EPR uses the EPR_Mode Entry message sequence, see [article 08](08-USBPD消息全表.md)) |

The **Capability Mismatch bit** is the key evidence for diagnosing "it charges, but not at full speed." Object Position says which PDO is being requested. **240 W is not reachable in one ordinary Request step** — EPR mode must be entered first through the EPR Mode Entry message sequence (see [article 08](08-USBPD消息全表.md)).

## 6. Negotiation-flow timing

```mermaid
sequenceDiagram
    autonumber
    participant Src as Source (charger)
    participant Snk as Sink (device)
    Src->>Snk: Source_Capabilities (advertise the PDO list)
    Snk->>Src: GoodCRC
    Snk->>Src: Request (selected PDO + RDO)
    Src->>Snk: GoodCRC
    alt Can be met
        Src->>Snk: Accept
        Src->>Src: Adjust voltage/current output
        Src->>Snk: PS_RDY
        Note over Src,Snk: The new tier takes effect; the Sink may draw power
    else Cannot be met
        Src->>Snk: Reject (or Wait)
    end
```

- The Source periodically re-advertises Source_Capabilities (the post-connect and timeout retransmit timers are in the specification). The Sink may Request again when its need changes;
- **Hard Reset**: the fallback when the protocol is stuck — VBUS drops to vSafe0V and returns to 5 V. The device may restart the charging session;
- When a new tier is requested, the Source sends Accept first, finishes the adjustment, then sends PS_RDY. The Sink must not assume the voltage has switched before PS_RDY.

## 7. Bidirectional roles and the three Swaps

| Operation | Full name | Effect |
| --- | --- | --- |
| PR_Swap | Power Role Swap | Swap the power direction (for example, the phone powers the display ↔ the display charges the phone back). The plug and the data role do not change |
| DR_Swap | Data Role Swap | Swap the DFP/UFP data role (for example, the phone sends files to the PC while the PC still supplies power) |
| VCONN_Swap | VCONN swap | Swap which end supplies VCONN to the E-marker cable chip (this must be handled after a role swap, or the cable chip loses power) |

PD 3.0 also introduces **FRS (Fast Role Swap)**: when the Source loses power, the Sink takes over the supply in milliseconds, for docking to a UPS-type device or a dual-port mutual-backup case.

## 8. SOP / SOP' / SOP'' communication targets

| Channel | K-code sequence (4b5b Sync codes) | Communication target |
| --- | --- | --- |
| SOP | Sync-1, Sync-1, Sync-1, Sync-2 | The far-end port (Source↔Sink) |
| SOP' | Sync-1, Sync-1, Sync-3, Sync-3 | The near-end cable chip (E-marker, VCONN-powered) |
| SOP'' | Sync-1, Sync-3, Sync-1, Sync-3 | The far-end cable chip (active cables only) |

The classic message to a cable is **Discover Identity (VDM)**: read the E-marker's vendor, current tier (3 A/5 A), cable type (passive/active, electrical/optical), and rate generation (see leaf 05 for detail).

## 9. The policy-layer stack

The PD specification describes the implementation as logical layers (the same shape as the trunk's layered model):

```mermaid
flowchart TB
    DPM["Device Policy Manager system policy<br/>decides how much power, and which functions to turn on"] --> PE["Policy Engine per-port state machine<br/>decides when to advertise/request/switch"]
    PE --> PL["Protocol Layer message construction<br/>Header/RDO/CRC/retry"]
    PL --> PHY["Physical Layer BMC<br/>modulation and detection on CC"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class DPM,PE,PL,PHY state
```

| Layer | Responsibility |
| --- | --- |
| Device Policy Manager (DPM) | System-level policy: budget, multi-port allocation, thermal management |
| Policy Engine (PE) | Port-level PD state machine (Source/Sink state sets) |
| Protocol Layer | Message encoding, MessageID, timers, retransmission |
| Physical Layer | BMC transmit/receive, CC detection, connection state machine |

## 10. Extended messages and security from PD 3.0 on

- **Extended Messages**: a payload of more than 7 objects uses Chunked transfer, such as Get_Source_Cap_Extended, battery status, and firmware information;
- **EPR Mode Entry** (PD 3.1): the dedicated handshake before entering the 28 V+ tiers (the EPR_Mode/EPR_SourceCap message group), and a 5 A cable is required;
- **Security message group**: during the PD 3.2 phase, authentication/signature requirements (Type-C Authentication, anti-spoofing) were gradually brought into the specification system. Implementation detail is in the specification and the security leaf.

## 11. Measurement tools (one-line dossiers)

- **PD protocol analyzers**: GRL, Total Phase, Ellisys, LeCroy, and others all support CC BMC decode (the USB4 era needs tunnel parsing; see branch 40);
- **Open-source sniffers**: Twinkie from the Chromium OS EC project can listen to CC messages in-line;
- **PD decoys/triggers** (such as the ZY12OGG and CH224 modules): simulate a Sink requesting a chosen PDO, and quickly verify the charger's real output tiers.

## Related nodes

- Trunk: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md) (message/retry ideas have the same shape)
- Trunk: [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md)
- Sibling: [02-USBType-C详解.md](02-USBType-C详解.md) (CC, Rp/Rd, state machine)
- Sibling: [03-BC1.2与专有快充.md](03-BC1.2与专有快充.md) (the previous-generation mechanism that PD replaced)
- Sibling: [05-AlternateMode与E-marker.md](05-AlternateMode与E-marker.md) (the main user of SOP'/VDM)
- Neighboring branch: [../40-枝干-高速演进/02-USB4与雷电整合.md](../40-枝干-高速演进/02-USB4与雷电整合.md) (PD carries the entry to USB4 bandwidth negotiation)
