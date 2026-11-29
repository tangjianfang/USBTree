---
title: "Alternate Mode and E-marker"
layer: 枝干/接口与供电
doc-path: 30-枝干-接口与供电/05-AlternateMode与E-marker.md
---
# Alternate Mode and E-marker

> 🌿 Knowledge-tree location: trunk → branch [Interfaces and Power] → leaf
> ⬆️ Back: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md) ｜ Sibling: [02-USBType-C详解.md](02-USBType-C详解.md) ｜ [04-USBPD协议.md](04-USBPD协议.md)

Type-C has 4 high-speed differential lanes. **Alt Mode (Alternate Mode)** allows all or part of them to be remapped to a non-USB protocol (DisplayPort, Thunderbolt, and others). An **E-marker (Electronic Marker)** is the "identity card" inside the cable, so the Source knows how much current and how high a rate this cable can actually run. Together they decide "what one C cable can actually do."

## 1. Alt Mode principle

The 4 high-speed lanes on the receptacle (2 TX pairs + 2 RX pairs) form a USB 3.x/USB4 link by default. After PD negotiation they can be reassigned:

| Assignment | Lane use | Result |
| --- | --- | --- |
| USB only | All 4 lanes | USB 3.x Gen 2 / USB4 40 Gbps |
| 2 lanes lent out | 2 lanes to the external protocol + 2 lanes kept for USB 3.x | Video and data in parallel (a typical full-featured dock) |
| All 4 lanes lent out | All of them to the external protocol | Maximum display bandwidth; USB high-speed data is unavailable (USB 2.0 D+/D− is still available) |

The protocol is identified by **SVID (Standard or Vendor ID)**: VESA is 0xFF01, and Intel (Thunderbolt) has its assigned SVID. SBU1/SBU2 are usually borrowed as DisplayPort AUX/HPD and other low-speed signals.

## 2. The flow for entering Alt Mode

It is all done with PD **VDM (Vendor Defined Message, message type 15)**:

```mermaid
sequenceDiagram
    autonumber
    participant DFP as Source/DFP
    participant MK as Cable E-marker (SOP')
    participant UFP as Sink/UFP
    DFP->>MK: Discover Identity (SOP': read cable current/rate/type)
    DFP->>UFP: Discover Identity (SOP: read device identity, optional)
    DFP->>UFP: Discover SVIDs (ask: which external protocols do you support?)
    UFP->>DFP: Reply with the SVID list (for example 0xFF01 = DP)
    DFP->>UFP: Discover Modes (ask: pin-assignment modes under that SVID)
    UFP->>DFP: Mode bitmap (for example Assignment C/D)
    DFP->>UFP: Enter Mode (selected mode)
    UFP->>DFP: Enter Mode ACK
    Note over DFP,UFP: Lane MUX switches; DP mode then finishes link init<br/>with DP_Configuration/HPD messages
```

Key point: check the **cable** first (SOP', to confirm the cable is not the bottleneck), then check the **device** (SOP). If any step has no response, the MUX does not switch. That is the theoretical basis for troubleshooting a failed screen cast (see section 7).

One link can have several Alt Modes registered at the same time (for example DP + Thunderbolt registered together), but the **physical assignment of the 4 lanes is mutually exclusive**: the same lane cannot run USB and an external protocol at once. A switch is a MUX direction change. After Exit Mode, the lanes are returned to USB 3.x/USB4.

## 3. DP Alt Mode (SVID 0xFF01)

DisplayPort Alt Mode is the most widespread Alt Mode. VESA defined several **Pin Assignments**:

| Pin assignment | DP lanes | Parallel high-speed USB | Typical use |
| --- | --- | --- | --- |
| C | 4 lanes | None (only USB 2.0 in parallel) | Direct-attached display, full-bandwidth video |
| D | 2 lanes | USB 3.x in parallel | **Most common**: a full-featured dock "carrying video and data together" |
| A / B | 2-lane variants | Mapped per the specification | Early definitions; rare in real products |
| E | 4 lanes (mapping aimed at adapters) | None | Type-C→DP/HDMI adapter (converted to a traditional DP pinout) |
| F | Added in DP Alt Mode v2.0 | Per the specification | Paired with DP 2.0 UHBR high rates |

> The exact pin-by-pin mapping of ML0–ML3 to the TX/RX pairs, and of AUX/HPD, is in the VESA specification *DP Alt Mode on USB Type-C*. For engineering, the main line is enough: **C/E = 4-lane display only; D = 2-lane display + USB 3.x in parallel**.

- **2-lane (D) capability**: under DP 1.4 it can support about 4K@60 (depending on compression/DSC). If the display bandwidth is not enough, check whether it landed in 2-lane mode;
- **MST (Multi-Stream Transport)**: DP Alt Mode supports multi-stream transport, and can extend multiple screens through a display/dock daisy chain (the screens share the total bandwidth);
- HPD (hot-plug detect) is carried on CC as a PD message. It does not take a dedicated pin.

### Relationship to USB4

USB4 natively carries DisplayPort by **Tunneling**, and no longer depends on DP Alt Mode pin remapping (see [../40-枝干-高速演进/02-USB4与雷电整合.md](../40-枝干-高速演进/02-USB4与雷电整合.md)). A USB4 host may also support DP Alt Mode at the same time as a compatibility path. The D assignment "2-lane DP + USB 3.x" is incompatible with USB4. A USB4 system uses tunnels.

### The failure of HDMI Alt Mode, and the reality of DP conversion

The HDMI Forum also published HDMI Alt Mode (2016). Because its bandwidth tier (HDMI 1.4b class) is less flexible than "DP Alt Mode + a protocol-converter chip," **almost no product shipped**. Every "C to HDMI" product on the market is actually DP Alt Mode, or a USB4 DP tunnel, plus a built-in converter (DP→HDMI). The converter chip inside the cable or dock (a protocol converter) is the source of the HDMI output. When HDMI has no output, troubleshoot it as a DP link.

### DP Alt Mode 2.0 in brief

VESA later published DP Alt Mode 2.0 (paired with the UHBR10/13.5/20 high rates of DP 2.0/2.1). It adds pin assignments (such as F) and strengthens bandwidth management (DisplayPort bandwidth-allocation mode, dynamically adjusting the DP and USB quotas through PD messages). A product that uses UHBR needs both ends and the cable to support it together. The exact tiers are in the VESA specification.

### Thunderbolt Alt Mode in brief

In the Thunderbolt 3 era, Intel defined TB Alt Mode with its own SVID, implementing a mixed PCIe/DP link. After USB4 was published, Thunderbolt compatibility is provided natively by the USB4 router protocol. TB Alt Mode mainly remains in transitional cases such as "a USB4 device plugged straight into a Thunderbolt 2/3 host."

## 4. The E-marker (Electronic Marker) chip

A small chip inside the cable (often inside the plug), powered by **VCONN**, communicating with the Source through **SOP'**.

### 4.1 When an E-marker is required

| Cable class | Required? | Reason |
| --- | --- | --- |
| Power cable >60 W (the 5 A tier, that is 100 W/240 W) | Required | With no marker, the Source supplies only 3 A (60 W) or even the default tier |
| USB4 40 Gbps cable | Required | Length/generation declaration; the host configures the link from it |
| Thunderbolt 3/4 cable | Required | Required by the Thunderbolt certification system, including a chip identity |
| Active cable / optical cable | Required | The chip needs VCONN power and reports repeater capability |
| Ordinary 2.0/3.x charge cable at or below 60 W (3 A) | May be absent | No chip; CC straight through is enough |

### 4.2 What SOP' can read

A Discover Identity response contains: vendor/model, **current tier (3 A or 5 A)**, cable-end type, USB4 support (Gen 2/Gen 3, active/passive, electrical/optical), maximum usable length, and so on. A USB4 host also uses a dedicated Cable Discovery VDM to confirm the cable generation further. The direct evidence for "the wrong cable dropped 40 Gbps to 20 Gbps" is here.

### 4.3 Common E-marker misconceptions

- **Misconception 1**: "an E-marker means a high-speed cable." Wrong: an E-marker only means "there is a chip in the cable and it reported an identity." The identity content may be a low-end 2.0/3A cable. Rate and current follow the fields read back over SOP'.
- **Misconception 2**: "no marker means a fake cable." Wrong: a compliant passive cable at or below 60 W (3 A) is allowed to have no marker.
- **Misconception 3**: "if the Source does not supply VCONN, the cable is broken." If the Source does not supply VCONN as the specification requires, a cable with a marker falls back to minimum capability or even refuses high-speed negotiation. That is a host-side defect, not the cable's fault.
- **Practice**: the fastest way to judge whether a cable is genuine is to have the host or an analyzer read SOP' Discover Identity after insertion. The fields do not lie.

## 5. Passive vs active vs optical

| Type | Construction | Cost/limit |
| --- | --- | --- |
| Passive | Copper pairs wired straight through | Length is limited at the high-speed tier (a 40 Gbps passive copper cable is generally on the order of ≤0.8 m; see the specification/certification) |
| Active | Built-in Redriver/Retimer chips | Can reach 2–3 m; needs VCONN power |
| Optical (optical Thunderbolt cables and similar) | Electrical-to-optical conversion | Tens of meters; one-way power/orientation limits; mostly used for long-distance display and deployment |

> Active and optical cables need attention to **direction marks**: some products distinguish a Source end and a Sink end (reversed, they do not work, or they run at half rate), and the plug is marked. That is also the largest usage difference between them and an ordinary passive cable.

## 6. Cable certification and a buying guide

A USB-IF certification label prints the key capabilities on the plug or cable: **5 A** (power ceiling) and **40 Gbps** (USB4 generation) are two independent dimensions. The certification Logo (Certified USB4, Certified Thunderbolt, and so on) is bound to the corresponding tests.

| Need | Minimum requirement | Suggested marking |
| --- | --- | --- |
| Phone charging ≤30 W | 3 A cable | 60 W certification |
| Laptop 100 W / 240 W | **5 A cable (E-marker required)** | 100 W / 240 W certification |
| Portable drive 10 Gbps | Full SuperSpeed pairs + at least 3 A | 10 Gbps certification |
| 4K/8K dock, external GPU | USB4 40 Gbps or Thunderbolt certification | 40 Gbps / TB4 certification |
| Display over a distance >2 m | Active/optical | Length and generation marked explicitly |

> Buying principle: power looks at **5 A**, speed looks at **Gbps**, a display looks at **Alt Mode/USB4** — the three do not imply one another.

## 7. A common fault: checklist for a phone that fails to cast the screen

1. **Cable**: is it a USB 2.0 charge cable (no high-speed pairs means it cannot carry video)? Replace it with a certified full-featured cable;
2. **Phone side**: does that model support DP Alt Mode (the C port on quite a few mid-range and low-end models is power + 2.0 data only)?
3. **Display side**: is the C port on the display/dock/TV full-featured (many TV C ports can only take power)?
4. **Negotiation link**: if it still fails after a cable change, use a PD analyzer to see whether Discover SVIDs/Enter Mode is answered (this localizes "the device does not support 0xFF01");
5. **Mode conflict**: while the phone is running a USB peripheral in D mode, some platforms limit concurrent video. Unplug the peripheral and retry;
6. **Power**: insufficient dock power triggers video dropouts. Measure the PD negotiation result separately;
7. **Software**: whether the phone needs "desktop mode/DeX/PC mode" turned on by hand, and the system screen-cast switch;
8. **Orientation and adapters**: after a C-to-A or A-to-C adapter, video necessarily fails (Alt Mode exists only on a native C-to-C connection).

## Related nodes

- Trunk: [../10-树干-USB核心/03-物理层与电气特性.md](../10-树干-USB核心/03-物理层与电气特性.md)
- Trunk: [../10-树干-USB核心/05-包格式与事务.md](../10-树干-USB核心/05-包格式与事务.md)
- Sibling: [02-USBType-C详解.md](02-USBType-C详解.md) (CC/VCONN/SOP')
- Sibling: [04-USBPD协议.md](04-USBPD协议.md) (VDM messages and negotiation)
- Sibling: [01-接口形态演进.md](01-接口形态演进.md)
- Neighboring branch: [../40-枝干-高速演进/02-USB4与雷电整合.md](../40-枝干-高速演进/02-USB4与雷电整合.md) (cases where tunneling replaces Alt Mode)
