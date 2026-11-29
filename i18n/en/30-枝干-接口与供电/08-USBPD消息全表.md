---
title: "USB PD full message tables: authoritative numbers and data-object bit fields"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/08-USBPD消息全表.md
---
# USB PD full message tables: authoritative numbers and data-object bit fields

> 🌳 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Sibling links: [04 USB PD protocol](04-USBPD协议.md) ｜ [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md) (this article is the "numbers + bit fields" full-table extension of that one; the narrative is not repeated) ｜ [09 Type-C at spec level: state machines and CC timing](09-TypeC规范级-状态机与CC时序.md) ｜ Trunk: ../10-树干-USB核心/ ｜ High-speed evolution: ../40-枝干-高速演进/
> Spec-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

This article gives **every USB PD message-type number** and the **bit-by-bit definitions of the data objects**. Message numbers and bit fields are extracted from the Linux kernel headers `include/linux/usb/pd.h`, `pd_vdo.h`, and `pd_bdo.h` (torvalds/master) as the authoritative source — those headers correspond one-to-one with the USB PD specification message-type tables, and they are a cross-check that can be verified offline. The PD specification itself **is cached**: `usb-core/USB-PD-3.2-V1.2.zip` (R3.2 V1.2, the numbering baseline checked for this article) and `usb-core/USB-PD-3.3-V1.0.zip` (R3.3 V1.0, 2026-10-16, the current usb.org revision; per its Reorganization Guide, 3.3 is a chapter reorganization that stays technically equivalent, and the chapter numbers differ from 3.2). Where a number in the body conflicts with the specification message-type tables, the specification wins. Frame structure, GoodCRC/MessageID reliable transfer, negotiation timing, and the rest of the narrative are in [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md).

## 1. Message-routing overview

```mermaid
flowchart LR
    H["Header bit15=0<br/>ordinary message"] --> N(["Number of<br/>Data Objects"])
    H -->|"bit15=1"| E["Extended message<br/>+2-byte extended header"]
    N -->|"=0"| C["Control message<br/>types 0x00–0x18"]
    N -->|">0"| D["Data message<br/>types 0x00–0x0F<br/>payload 1–7 objects of 32 bits"]
    D -->|"type=3"| B["BIST (BDO)"]
    D -->|"type=15"| V["Vendor_Defined (VDM)"]
    E --> X["Extended-message types 0x01–0x0F<br/>data 2–260 bytes"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class H,E,C,D,B,V,X state
    class N decision
```

## 2. Full control-message type table (NDO=0 in the Header, type number in bits 4:0)

Source: kernel `pd.h` enum `pd_ctrl_msg_type` (the number is the on-wire value, hexadecimal).

| Number | Kernel macro | Message | Version | One-line use |
| --- | --- | --- | --- | --- |
| 0x00 | — | Reserved | — | Reserved |
| 0x01 | PD_CTRL_GOOD_CRC | GoodCRC | 1.0 | PHY-level confirm; echoes MessageID |
| 0x02 | PD_CTRL_GOTO_MIN | GotoMin | 1.0 | Ask to drop to the minimum current (deprecated in PD 3.x) |
| 0x03 | PD_CTRL_ACCEPT | Accept | 1.0 | Accept a request/swap |
| 0x04 | PD_CTRL_REJECT | Reject | 1.0 | Reject (the contract is kept) |
| 0x05 | PD_CTRL_PING | Ping | 1.0 | Source keepalive probe (removed in PD 3.0) |
| 0x06 | PD_CTRL_PS_RDY | PS_RDY | 1.0 | Power-state switch complete |
| 0x07 | PD_CTRL_GET_SOURCE_CAP | Get_Source_Cap | 1.0 | Ask for Source_Capabilities |
| 0x08 | PD_CTRL_GET_SINK_CAP | Get_Sink_Cap | 1.0 | Ask for Sink_Capabilities |
| 0x09 | PD_CTRL_DR_SWAP | DR_Swap | 2.0 | Data role swap |
| 0x0A | PD_CTRL_PR_SWAP | PR_Swap | 2.0 | Power role swap |
| 0x0B | PD_CTRL_VCONN_SWAP | VCONN_Swap | 2.0 | Swap of the VCONN supplier |
| 0x0C | PD_CTRL_WAIT | Wait | 1.0 | "Wait a moment"; the initiator may retry on timeout |
| 0x0D | PD_CTRL_SOFT_RESET | Soft_Reset | 1.0 | Reset the protocol layer (MessageID/timers) |
| 0x0E–0x0F | — | Reserved | — | Reserved |
| 0x10 | PD_CTRL_NOT_SUPP | Not_Supported | 3.0 | The specified response to an unsupported message |
| 0x11 | PD_CTRL_GET_SOURCE_CAP_EXT | Get_Source_Cap_Extended | 3.0 | Trigger a Source_Cap_Extended response |
| 0x12 | PD_CTRL_GET_STATUS | Get_Status | 3.0 | Trigger a Status response |
| 0x13 | PD_CTRL_FR_SWAP | FR_Swap | 3.0 | Fast power role swap |
| 0x14 | PD_CTRL_GET_PPS_STATUS | Get_PPS_Status | 3.0 | Trigger a PPS_Status response |
| 0x15 | PD_CTRL_GET_COUNTRY_CODES | Get_Country_Codes | 3.0 | Trigger a Country_Codes response |
| 0x16 | PD_CTRL_GET_SINK_CAP_EXT | Get_Sink_Cap_Extended | 3.x | Trigger a Sink_Cap_Extended response |
| 0x17 | — | Reserved | — | Marked reserved in kernel pd.h |
| 0x18 | PD_CTRL_GET_REVISION | Get_Revision | 3.x | Ask for Revision (triggers the data message Revision) |
| 0x19–0x1F | — | Reserved | — | Reserved |

## 3. Full data-message type table (NDO≥1, type number in bits 4:0)

Source: kernel `pd.h` enum `pd_data_msg_type`.

| Number | Kernel macro | Message | Payload | One-line use |
| --- | --- | --- | --- | --- |
| 0x00 | — | Reserved | — | Reserved |
| 0x01 | PD_DATA_SOURCE_CAP | Source_Capabilities | ≤7×PDO | Source-capability advertisement (PDOs in section 6) |
| 0x02 | PD_DATA_REQUEST | Request | 1×RDO | Request power (RDO in section 5) |
| 0x03 | PD_DATA_BIST | BIST | 1×BDO | Compliance-test entry (see section 10) |
| 0x04 | PD_DATA_SINK_CAP | Sink_Capabilities | ≤7×PDO | Sink capability report |
| 0x05 | PD_DATA_BATT_STATUS | Battery_Status | 1×BSDO | Battery status (end of section 3) |
| 0x06 | PD_DATA_ALERT | Alert | 1–2 objects | Asynchronous event alert (bit definitions are in the PD specification) |
| 0x07 | PD_DATA_GET_COUNTRY_INFO | Get_Country_Info | 1 object | Ask for country/region information |
| 0x08 | PD_DATA_ENTER_USB | Enter_USB | 1×EUDO | Request entry into a specified USB mode (see section 8) |
| 0x09 | EPR_Request | EPR request (inside EPR mode) | 3.1 | **Verified against PD 3.2 specification Table 6.5** (evolve: extracted from the cached PD 3.2 V1.2; kernel pd.h gives no macro) |
| 0x0A | EPR_Mode | Enter/exit EPR mode | 3.1 | Same as above (Table 6.5) |
| 0x0B | Source_Info | Source information (PDP/operating state) | 3.0 | Same as above (Table 6.5; note that it is paired with the Get_Source_Info control message) |
| 0x0C | PD_DATA_REVISION | Revision | 2 objects | The response to Get_Revision (version negotiation) |
| 0x0D–0x0E | — | Reserved | — | Reserved |
| 0x0F | PD_DATA_VENDOR_DEF | Vendor_Defined | VDM | Vendor extension: Alt Mode/cable query (see section 9) |
| 0x10–0x1F | — | Reserved | — | Reserved |

## 4. Full extended-message type table (Header bit 15 = 1) and extended-header bit fields

Source: kernel `pd.h` enum `pd_ext_msg_type` and the `PD_EXT_HDR_*` macros.

| Number | Kernel macro | Message | Direction/use |
| --- | --- | --- | --- |
| 0x00 | — | Reserved | Reserved |
| 0x01 | PD_EXT_SOURCE_CAP_EXT | Source_Cap_Extended | Source→Sink: capability extension (headroom and others) |
| 0x02 | PD_EXT_STATUS | Status | Source→Sink: the Get_Status response (includes PPS status bits) |
| 0x03 | PD_EXT_GET_BATT_CAP | Get_Battery_Cap | Ask for battery capability |
| 0x04 | PD_EXT_GET_BATT_STATUS | Get_Battery_Status | Ask for battery status (triggers a BSDO) |
| 0x05 | PD_EXT_BATT_CAP | Battery_Capability | Battery-capability response (kernel `batt_cap_ext_msg`: VID/PID/design capacity 0.1 Wh/last full capacity/type) |
| 0x06 | PD_EXT_GET_MANUFACTURER_INFO | Get_Manufacturer_Info | Ask for manufacturer information |
| 0x07 | PD_EXT_MANUFACTURER_INFO | Manufacturer_Info | Manufacturer-information response |
| 0x08 | PD_EXT_SECURITY_REQUEST | Security_Request | Authentication challenge (paired with USB PD Authentication) |
| 0x09 | PD_EXT_SECURITY_RESPONSE | Security_Response | Authentication response |
| 0x0A | PD_EXT_FW_UPDATE_REQUEST | FW_Update_Request | Firmware-update request |
| 0x0B | PD_EXT_FW_UPDATE_RESPONSE | FW_Update_Response | Firmware-update response |
| 0x0C | PD_EXT_PPS_STATUS | PPS_Status | Get_PPS_Status response |
| 0x0D | PD_EXT_COUNTRY_INFO | Country_Info | Country/region information response |
| 0x0E | PD_EXT_COUNTRY_CODES | Country_Codes | Get_Country_Codes response (list of country codes) |
| 0x0F | PD_EXT_SINK_CAP_EXT | Sink_Cap_Extended | Sink capability extension (kernel `sink_caps_ext_msg`: SKEDB version, load characteristics, SPR/EPR min/op/max PDP, mode bits SINK_MODE_PPS/VBUS/AC_SUPPLY/BATT/AVS) |
| 0x10–0x1F | — | Reserved | Reserved |

**Extended-header (16-bit) bit fields** (kernel `PD_EXT_HDR_*`):

| Bits | Field | Description |
| --- | --- | --- |
| 15 | Chunked | 1=chunked transfer (PD 3.0) |
| 14:11 | Chunk Number | Chunk number 0–15 (`PD_EXT_HDR_CHUNK_NUM`) |
| 10 | Request Chunk | 1=request retransmission of a specified chunk |
| 9:0 | Data Size | Total extended-data bytes 0–511 (specification ceiling 260) |

Each chunk of data is a fixed **26 bytes** (kernel `PD_EXT_MAX_CHUNK_DATA`), that is, the effective payload of one chunk after the extended header is deducted from 7 objects of 32 bits.

**Battery Status Data Object (BSDO) bit fields** (kernel `BSDO_*`): B31:16 present charge 0.1 Wh; B11:10 charge state (0=charging, 1=discharging, 2=idle); B9 battery present; B8 invalid battery reference.

## 5. RDO (Request Data Object) 32-bit bit-field table

Source: kernel `pd.h` `RDO_*` macros. Note: **B19:10 is the operating current (units of 10 mA), and B9:0 is the maximum current (units of 10 mA)**. An RDO has no voltage field (voltage is decided by the PDO it points at).

| Bits | Field (Fixed RDO) | Description |
| --- | --- | --- |
| 31:28 | Object Position | Index 1–7 of the selected PDO inside Source_Cap (`RDO_OBJ_POS`) |
| 27 | GiveBack | Supports dropping to the minimum operating current (`RDO_GIVE_BACK`) |
| 26 | Capability Mismatch | No fully matching PDO (`RDO_CAP_MISMATCH`) |
| 25 | USB Comm Capable | USB communication capability (`RDO_USB_COMM`) |
| 24 | No USB Suspend | Does not accept USB suspend (`RDO_NO_SUSPEND`) |
| 23:20 | Reserved | — |
| 19:10 | Operating Current | Operating current, **units of 10 mA** (`RDO_FIXED_OP_CURR`) |
| 9:0 | Maximum Operating Current | Maximum current, **units of 10 mA** (`RDO_FIXED_MAX_CURR`) |

The other RDO variants (kernel macros):

| Variant | Bit field | Unit |
| --- | --- | --- |
| Battery RDO | B19:10 operating power / B9:0 maximum power (`RDO_BATT_OP_PWR`/`RDO_BATT_MAX_PWR`) | 250 mW |
| PPS RDO (`RDO_PROG`) | B19:9 output voltage (`RDO_PROG_VOLT`, 11 bits) / B6:0 operating current (`RDO_PROG_CURR`) | **20 mV / 50 mA** (kernel `RDO_PROG_VOLT_MV_STEP`/`RDO_PROG_CURR_MA_STEP`) |
| SPR AVS RDO | B20:9 output voltage (`RDO_SPR_AVS_VOLT`) / B6:0 operating current | **25 mV / 50 mA** (kernel `RDO_SPR_AVS_OUT_VOLT_MV_STEP` and others) |

The first object of a Request in EPR mode (EPR_Request) is an **RMDO (Request Message Object, PD 3.1+)**. Kernel `RMDO()`: B31:28 Revision Major, B27:24 Revision Minor, B23:20 Version Major, B19:16 Version Minor, B15:0 set to zero; EPR data objects (EDOs) follow. The EDO bit fields are not defined in the kernel; see PD specification §6.x.

## 6. Fixed / Variable / Battery PDO bit-field table

Source: kernel `pd.h` `PDO_*` macros. The object type is in B31:30 (`PDO_TYPE`): 00=Fixed, 01=Battery, 10=Variable, 11=APDO.

**Fixed PDO (Source)**:

| Bits | Field | Description |
| --- | --- | --- |
| 31:30 | Fixed | Type=00 |
| 29 | Dual-Role Power | Supports PR_Swap (`PDO_FIXED_DUAL_ROLE`) |
| 28 | USB Suspend (Source) / Higher Capability (Sink) | Same bit, two uses: `PDO_FIXED_SUSPEND` / `PDO_FIXED_HIGHER_CAP` |
| 27 | Externally Powered | Externally powered (`PDO_FIXED_EXTPOWER`) |
| 26 | USB Comm Capable | USB communication (`PDO_FIXED_USB_COMM`) |
| 25 | Dual-Role Data | Supports DR_Swap (`PDO_FIXED_DATA_SWAP`) |
| 24 | Unchunked Extended (Source) / high bit of the current FRS tier | `PDO_FIXED_UNCHUNK_EXT`; on the Sink side B24:23 is the FR_Swap current tier (`PDO_FIXED_FRS_CURR`) |
| 23 | Low bit of the current FRS tier | Together with B24 this makes the 2-bit FR_Swap current capability |
| 22:20 | Peak Current | Peak-current tier 0–3 (`PDO_FIXED_PEAK_CURR`) |
| 19:10 | Voltage | Voltage, **units of 50 mV** (`PDO_FIXED_VOLT`) |
| 9:0 | Maximum Current | Maximum current, **units of 10 mA** (`PDO_FIXED_CURR`) |

**Variable / Battery PDO**:

| Type | Bit field | Unit |
| --- | --- | --- |
| Variable | B29:20 maximum voltage / B19:10 minimum voltage (50 mV) / B9:0 maximum current (10 mA) | `PDO_VAR_*` |
| Battery | B29:20 maximum voltage / B19:10 minimum voltage (50 mV) / B9:0 maximum allowed power | **250 mW** (`PDO_BATT_*`) |

The first PDO must be the vSafe5V fixed tier (kernel `VSAFE5V`=5000 mV). There are at most 7 PDOs (`PDO_MAX_OBJECTS`).

## 7. APDO bit-field table (B31:30=11b, PPS/AVS)

Source: kernel `pd.h` `PDO_APDO_*`/`PDO_PPS_APDO_*`/`PDO_EPR_AVS_*`/`PDO_SPR_AVS_*`. The APDO subtype is in B29:28 (`PDO_APDO_TYPE`): 00=PPS, 01=EPR AVS, 10=SPR AVS.

**PPS APDO (Source)**:

| Bits | Field | Description |
| --- | --- | --- |
| 29:28 | 00b | PPS |
| 27 | PPS Power Limited | Power-limited bit — **kernel pd.h does not define this macro**; the definition is in PD specification §6.x (the PPS APDO table) |
| 26:25 | Reserved | — |
| 24:17 | MAX Voltage | Maximum voltage, **units of 100 mV** (`PDO_PPS_APDO_MAX_VOLT`, 8 bits) |
| 16 | Reserved | — |
| 15:8 | MIN Voltage | Minimum voltage, **units of 100 mV** (`PDO_PPS_APDO_MIN_VOLT`) |
| 7 | Reserved | — |
| 6:0 | MAX Current | Maximum current, **units of 50 mA** (`PDO_PPS_APDO_MAX_CURR`, 7 bits) |

**AVS APDO (defined in the kernel, and directly checkable)**:

| Subtype | Bit field | Unit |
| --- | --- | --- |
| EPR AVS (Source/Sink) | B27:26 peak-current tier; B25:17 maximum voltage; B15:8 minimum voltage (all 100 mV); B7:0 PDP | **1 W** (PDP) |
| SPR AVS (Source) | B27:26 peak-current tier; B19:10 maximum current of the 9–15 V tier; B9:0 maximum current of the 15–20 V tier | **10 mA**; voltage tiers 9/15/20 V (kernel `SPR_AVS_TIER*`), step 100 mV |

The narrative of the PPS voltage range starting at 3.3 V, the 20 mV step, and the operating loop is in section 10 of [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md).

## 8. Enter_USB data object (EUDO) bit fields

Source: kernel `pd.h` `EUDO_*`. The payload of the Enter_USB message (data message 0x08), used to request a USB2/USB3/USB4 data mode (the USB4 negotiation entry; see ../40-枝干-高速演进/).

| Bits | Field | Value |
| --- | --- | --- |
| 30:28 | USB Mode | 0=USB2, 1=USB3, 2=USB4 |
| 26 / 25 | USB4/USB3 Dual-Route | Per-direction capability |
| 23:21 | Cable Speed | 0=USB2, 1=USB3 Gen1, 2=USB4 Gen2, 3=USB4 Gen3 |
| 20:19 | Cable Type | 0=passive, 1=retimer, 2=redriver, 3=optical |
| 18:17 | Cable Current | 0=not supported, 2=3 A, 3=5 A |
| 16/15/14 | PCIe/DP/TBT support | 1 bit each |
| 13 | Host Present | Host present |

## 9. VDM header and the Discover Identity response structure

Source: kernel `pd_vdo.h`. The first 32-bit object of a VDM is the VDM Header:

| Bits | Field | Description |
| --- | --- | --- |
| 31:16 | SVID | Standard or Vendor ID (for example DP=0xFF01) |
| 15 | VDM Type | 1=structured SVDM, 0=unstructured UVDM |
| 14:13 | SVDM Version | Structured version (kernel `VDO_SVDM_VERS`) |
| 12:11 | Reserved (kernel comment) | In the SVDM specification this is VDO Version — the two definitions disagree; the PD specification wins |
| 10:8 | Object Position | Mode index 1–7 (used by Enter/Exit Mode) |
| 7:6 | Command Type | 0=INIT (initiate), 1=ACK, 2=NAK, 3=BUSY (`CMDT_*`) |
| 5 | Reserved (SVDM) | Used as a command-type bit in a UVDM |
| 4:0 | Command | 1=Discover Identity, 2=Discover SVIDs, 3=Discover Modes, 4=Enter Mode, 5=Exit Mode, 6=Attention, 0x10+ vendor-defined |

**Discover Identity response object layout** (kernel `VDO_INDEX_*`): `[0]` SVDM header → `[1]` ID Header VDO → `[2]` Cert Stat VDO → `[3]` Product VDO (Cable VDO for a cable) → `[4]` AMA VDO / Cable VDO 1 → `[5]` Cable VDO 2. PD 2.0 and a passive cable are 4 objects; a PD 3.0 active cable is 5 objects.

**ID Header VDO** (`VDO_IDH`/`PD_IDH_*`): B31 can act as USB Host, B30 can act as USB Device; B29:27 product type UFP/Cable (0=not a UFP/cable, 1=Hub, 2=peripheral, 3=PSD, 3 (cable)=passive cable, 4 (cable)=active cable, 5=AMA, 6=VPD); B26 supports Modal operation; B25:23 product type DFP (1=Hub, 2=Host, 3=Power Brick); B22:21 connector type (SVDM 2.0+); B15:0 USB-IF VID.

**Cert Stat VDO**: B31:0 the XID assigned by USB-IF. **Product VDO**: B31:16 USB PID, B15:0 bcdDevice.

**Cable VDO essentials** (`pd_vdo.h`, the PD 2.0 version): B19:18 plug-end type; B16:13 cable latency (0001=<10 ns ≈1 m); B12:11 termination type (11b=both ends active and need VCONN); B6:5 **VBUS current capability (01b=3 A, 10b=5 A)** — judging a 3A/5A cable from the E-marker means reading this field; B4 VBUS through; B3 SOP'' controller present; B2:0 USB rate. The PD 3.0+ version adds B10:9 maximum VBUS voltage (20/30/40/50 V).

## 10. BIST message outline

Source: kernel `pd.h` (message 0x03) and `pd_bdo.h`. The BIST payload is 1 **BDO**. The mode is in B31:28 (`BDO_MODE_*`):

| Value | Mode | Use |
| --- | --- | --- |
| 0 | BDO_MODE_RECV | Receiver Mode: receive carrier test frames and do not return GoodCRC |
| 1 | BDO_MODE_TRANSMIT | Transmit Mode: the unit under test sends the carrier |
| 2 | BDO_MODE_COUNTERS | Counters Mode: return error/discard counts |
| 3–6 | BDO_MODE_CARRIER0–3 | Carrier Mode 2–5 (carrier sequences) |
| 7 | BDO_MODE_EYE | Eye Pattern Mode: send the nominal carrier for an eye diagram |
| 8 | BDO_MODE_TESTDATA | Test Data Mode |

BIST Carrier Mode lasts **30–60 ms** (kernel `PD_T_BIST_CONT_MODE` typical 50 ms). After entering BIST, test frames do not take part in the MessageID/GoodCRC rules. Exit with Hard Reset or Soft_Reset when finished. The overall test flow is in ../70-枝干-调试测试与安全/.

## 11. PD timer summary

Source: kernel `pd.h` `PD_T_*` (the "typical value" column) and the specification ranges in parentheses. The specification ranges were also checked against section 15 of [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md). Type-C-layer timers (the tCCDebounce/tPDDebounce/tDRP family) are in [09 Type-C at spec level: state machines and CC timing](09-TypeC规范级-状态机与CC时序.md).

| Timer/counter | Kernel typical value | Specification range | Use |
| --- | --- | --- | --- |
| tReceive | — | 0.9–1.1 ms | Receive-frame / GoodCRC window (see article 07) |
| tSenderResponse | 60 (relaxed implementation) | 27–50 ms (PD R3.3 Table 7.10) | Response deadline for a request-class message (kernel comment "relaxed") |
| tReceiverResponse | 15 | ≤15 ms | Receiver response ceiling |
| tTypeCSendSourceCap (PD_T_SEND_SOURCE_CAP) | 150 | 100–200 ms | Interval at which the Source resends Source_Cap |
| tFirstSourceCap | — | about 100–250 ms (see the PD specification PD Timers table) | Window for the first Source_Cap after attach |
| nCapsCount | 50 | 50 | Source_Cap retransmit ceiling (PD_T_NO_RESPONSE÷tTypeCSendSourceCap) |
| tNoResponse | 5000 | 4.5–5.5 s | Overall no-response timeout |
| tSinkWaitCap | 310 | 310–620 ms | Sink waits for Source_Cap |
| tPSTransition | 500 | 450–550 ms | Power-switch window |
| tSrcTransition | 35 | See the PD specification | Source voltage-adjustment sub-window |
| tPSSourceOff | 920 | See the PD specification (kernel 920 ms) | PR_Swap source-off deadline |
| tPSSourceOn (PD_T_PS_SOURCE_ON_PRS for PRS) | 480/450 | 390–480 ms | PR_Swap source-on deadline |
| tSrcRecover | 760 (ceiling 1000) | 660–1000 ms | Recovery window after Hard Reset |
| tSrcTurnOn | 275 | ≤275 ms | vSafe0V→vSafe5V |
| tSafe0V | 650 | ≤650 ms | Discharge to vSafe0V |
| tVCONNSourceOn | 100 | ≤100 ms | Take over the VCONN supply |
| tSinkRequest | 100 | ≥100 ms | Minimum interval between two Requests |
| tPPSRequest | — | See the PD specification PD Timers table (not defined in kernel pd.h) | PPS keep-alive period for resending Request; exit PPS on timeout |
| tChunkNotSupp | 42 | 40–50 ms | Response window for refusing a chunk request |
| tVCONNStable | 50 | 50 ms | Wait for VCONN to settle |
| tBISTContMode | 50 | 30–60 ms | BIST carrier-mode duration |
| tErrorRecovery (kernel implementation value) | 100 | Type-C layer min 25 ms (see article 09) | Kernel comment "minimum 25 is insufficient"; the implementation takes 100 ms |
| tSrcSwapStdby / tNewSrc | 625/250 | ≤650 / ≤275 ms | Windows related to FR_Swap |
| tDRPTry / tDRPTryWait | 100/600 | 75–150 / 400–800 ms | Corresponds to Type-C tDRPTry/tDRPTryWait |
| nHardResetCount | 2 | 2 | Hard Reset retry ceiling |
| tAVSSrcTrans small/large | 50/700 | See the PD specification | AVS voltage-adjustment deadline |
| PD_I_SNK_STBY / PD_P_SNK_STDBY | 500 mA / 2500 mW | Specification constants | Standby current/power budget |

## Related nodes

- [04 USB PD protocol](04-USBPD协议.md): PDO/RDO introduction and the power-tier quick reference
- [07 USB PD in depth: state machines and the full message tables](07-USBPD深入-状态机与消息全表.md): frame structure, GoodCRC, and the full negotiation/role-swap flows (the narrative base of this article's number tables)
- [09 Type-C at spec level: state machines and CC timing](09-TypeC规范级-状态机与CC时序.md): Type-C-layer state machines, CC voltage windows, and debounce timers (extracted from the Type-C R2.5 text)
- [05 Alternate Mode and E-marker](05-AlternateMode与E-marker.md): the application layer of VDM/SOP'
- ../10-树干-USB核心/08-枚举流程与标准请求.md: enumeration requests compared with the Request message in this article
- ../40-枝干-高速演进/05-USB4深入-路由隧道与配置.md: where Enter_USB/EUDO goes
- ../80-参考资料/README.md: the PD text is cached as `usb-core/USB-PD-3.2-V1.2.zip` (public direct link USB_PD_R3.2_V1.2_2.zip); Type-C 2.5 is in the same directory
