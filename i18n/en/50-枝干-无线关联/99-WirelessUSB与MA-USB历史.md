---
title: "Wireless USB and MA-USB History"
layer: 枝干/无线关联
doc-path: 50-枝干-无线关联/99-WirelessUSB与MA-USB历史.md
---
# Wireless USB and MA-USB History

> 🌿 Knowledge-tree location: trunk → branch [wireless] → leaf [99 historical dead branch]
> ⬆️ Parent: [00 Wireless overview and the USB intersection](00-无线概览与USB交汇.md)

---

This page records two "dead branches": Certified Wireless USB (WUSB) and MA-USB. They were official wireless schemes from USB-IF, aimed at "replacing the USB cable", and both failed. Understanding why they failed is more valuable than memorizing the parameters.

## 1. Certified Wireless USB (CWUSB / WUSB)

### 1.1 Technical base: UWB ultra-wideband

| Item | Contents |
|---|---|
| Wireless technology | UWB (Ultra-Wideband), operating band 3.1–10.6 GHz |
| Waveform | MB-OFDM (Multi-Band OFDM) from the WiMedia Alliance, slicing the band into 528 MHz sub-bands that hop |
| Rate steps | 53.3 / 80 / 110 / 160 / 200 / 320 / 400 / 480 Mbps (adaptive); the public claim was "480 Mbps @ 3 m, 110 Mbps @ 10 m" (nominal, aligned with USB 2.0) |
| Specification | USB-IF *Certified Wireless USB* 1.0, published May 2005 (month 5) |
| Topology | One host cluster of at most 127 devices, extendable through a hub-ish DWA |
| Security | AES-128 link encryption; pairing by "cable association" (Cable Association: plug in a cable once to exchange keys) or "numeric association" (enter a PIN) |

Regulation was a congenital handicap: the FCC (United States) opened the full 3.1–10.6 GHz band in 2002; the EU and Japan initially approved only 3.1–4.8 GHz (with a DCR detect-and-avoid mechanism), and the upper segment (6–10 GHz, Band Group 3+) was held back for a long time — a chip sold worldwide had to implement extra band combinations, and both cost and time to market got worse.

### 1.2 Architecture

WUSB reproduced USB's host-centric model:

- **HWA (Host Wire Adapter)**: the host-side adapter. It "carries" USB requests from the system onto the wireless channel and appears to the operating system as a standard USB 2.0 controller.
- **DWA (Device Wire Adapter)**: the device-side adapter. It lets an **ordinary wired USB device** become a "wireless device" without a hardware change — that was the ambition: wireless-ize the installed base of USB peripherals with no redesign.
- For the stack, enumeration, standard requests, and descriptors all reuse the trunk (see [08 Enumeration and standard requests](../10-树干-USB核心/08-枚举流程与标准请求.md)). Only the physical layer changes from copper to UWB.

Mechanisms paired with the wired USB world:

| Wired USB | WUSB counterpart |
|---|---|
| Hub expansion | One host cluster directly manages 127 devices |
| Enumerate on plug-in | Enumeration is triggered when the device "appears" in RF range |
| The cable is the trust | Pairing issues keys: Cable Association (plug in to exchange keys) or a numeric PIN association |
| Transfer types (control / interrupt / bulk / isochronous) | The same four, mapped onto time slices of the UWB channel |

### 1.3 Civil war in the UWB camp: two "standards"

| Camp | Waveform | Representative vendors | Outcome |
|---|---|---|---|
| WiMedia Alliance | MB-OFDM (multi-band OFDM, 528 MHz sub-band hopping) | Intel, TI, NEC, and others | Adopted by USB-IF as the WUSB base |
| UWB Forum | DS-UWB (direct-sequence spread spectrum) | Freescale, Motorola, and others | Pushed a separate "Cable-Free USB"; it never took hold |

The IEEE 802.15.3a task group tried to unify the two. It was chartered in 2002 and dissolved in 2006 because the two factions could not reach a 75% majority — a short-range high-speed UWB standard **never came into being** inside IEEE, and the industry alliances had to govern themselves. That was the key setup for the later ecosystem failure.

### 1.4 Timeline

```mermaid
timeline
    title Rise and fall of Certified Wireless USB
    2002 : FCC (US) opens UWB for civilian use (power spectral density limit -41.3 dBm/MHz)
    2004 : IEEE 802.15.3a task group dissolves after deadlock between MB-OFDM and DS-UWB
    2005 : USB-IF publishes the WUSB 1.0 specification
    2007–2008 : A few laptops/motherboards integrate it (mostly Intel demos); chips are expensive
    2009 : WiMedia Alliance stops operating; patents and specifications are transferred
    2010 : The industry is effectively dead; the same year the Wi-Fi Alliance publishes Wi-Fi Direct
```

### 1.5 A short-lived ecosystem

In 2007–2008 there were a few real products: laptops with an integrated WUSB host controller (mostly Intel demos and OEM trials), WUSB hub and adapter kits from D-Link/IOGEAR and others, and wireless external optical drives and disk enclosures. Shared traits: expensive (kits on the order of one or two hundred dollars), a dongle was required, and drivers often misbehaved — every one of those lost to "a USB cable".

### 1.6 Why it failed (by importance)

1. **Spectrum and regulation were insufficient from the start**: the FCC's 2002 rules pressed UWB power down near the noise floor (−41.3 dBm/MHz), so real coverage fell far short of the advertised 10 m / 110 Mbps; regulation also differed by region. Europe and Japan early on allowed only the lower 3.1–4.8 GHz segment (the DCR era). The WiMedia scheme had to be rescued by "full-band planning" (Band Group extension), and products were postponed again and again.
2. **A standards civil war burned the time window**: the UWB camp itself split into WiMedia (MB-OFDM, the Intel/TI camp) and the UWB Forum (DS-UWB, the Freescale/Motorola camp). IEEE 802.15.3a could not unify them and dissolved in 2006. Three golden years were spent on infighting.
3. **Chips were expensive and power-hungry**: early OFDM radio plus baseband was tens of dollars of BOM per set, and power was several times a later BLE solution. Laptop vendors had no reason to pay for a scenario where the speedup was invisible.
4. **The competition was too strong**: in the same period 802.11n (Wi-Fi 4) pushed practical wireless throughput to hundreds of Mbps and became ubiquitous, so the "file transfer" scenario was eaten by Wi-Fi; in 2010 Wi-Fi Direct was published and directly took over "device-to-device direct connection".
5. **The positioning was awkward**: WUSB aimed at "replacing the high-speed peripheral cable inside 3 m", but it could not deliver the low power and low latency that keyboards and mice need (that became the territory of BLE and 2.4G proprietary schemes), and it was less stable than a wire for displays and disks.

### 1.7 What remained

UWB itself did not die; it came back on a different track. After 2019 the Apple U1 chip (directional AirDrop, precise AirTag finding) and automotive digital keys (CCC Digital Key 3.0 uses a UWB/BLE hybrid from the FiRa ecosystem) brought UWB back as **centimeter-scale ranging and positioning** — a completely different job from "being a wireless cable". The irony is that today's UWB devices generally use BLE for discovery and pairing and UWB for ranging. If WUSB could see that from underground, it would probably admit the split is more reasonable than its original design.

After the WiMedia Alliance stopped in 2009, its specifications were formally handed over in March 2010 (month 3) to three clubs: the Bluetooth SIG (which wanted a high-speed base for Bluetooth), USB-IF (the WUSB promoter group), and the OMA (high-bandwidth content distribution). What Bluetooth chose next is symbolic: **Bluetooth 3.0 + HS ended up using 802.11 as the AMP high-speed channel, not UWB**. Bluetooth tried the path of "borrowing another radio for high speed" and gave it up too, a footnote to MA-USB's fate.

## 2. MA-USB (Media Agnostic USB)

| Item | Contents |
|---|---|
| Full name | Media Agnostic USB, a USB-IF specification (1.0 published around 2015) |
| Idea | Map USB transport semantics (transfer types, packets, flow control) onto **any** high-speed medium, with the emphasis on WiGig (IEEE 802.11ad, 60 GHz, 7 Gbps theoretical) |
| End to end | A host-side "MA-USB host controller" corresponds to an 802.11ad station; the device side is the same; MA-USB protocol headers encapsulate the traffic in between |
| Ecosystem | Intel and others shipped 802.11ad wireless docks (commonly called a WiGig Dock: a wireless dock outputting display, USB, and network at once), briefly present in 2015–2017 |

MA-USB's layering: USB endpoints and pipes are mapped to MA-USB "channels", the four transfer semantics (control / interrupt / bulk / isochronous) are kept as-is, and the 802.11ad MAC carries them — that is, **transfer semantics are decoupled from the medium**. In the same period USB-IF also floated a sibling idea, an "MA-Display Port Extension" used by the DisplayLink ecosystem (putting the display stream in the same framework), but the whole system never crossed the threshold of scale.

The failure is highly isomorphic to WUSB: 60 GHz millimeter waves penetrate poorly (one wall and the link is gone), the radios need to be roughly aligned, and modules are expensive. In the same period USB Type-C + USB 3.1 (10 Gbps) + DP Alt Mode solved everything with one cable, and the "wireless dock" quickly retreated to a niche. 802.11ay, the successor to 802.11ad, did not revive MA-USB either, and the USB-IF site rarely mentions the specification now.

## 3. Lessons from the failures

| Lesson | WUSB | MA-USB | How the later winners won |
|---|---|---|---|
| The scenario must be narrow and sharp | It tried to "replace USB entirely"; a 3 m high-speed scenario is too narrow | It depended on the single scenario of a "wireless dock" | BLE locked onto "a coin cell for ten years"; 2.4G proprietary schemes locked onto "gaming-grade keyboards and mice" |
| Cost and power are life or death | UWB chips were expensive and power-hungry | 60 GHz modules were even more expensive | A BLE chip is cents to a few dollars, with µA-class sleep |
| A standard cannot fight a civil war | MB-OFDM vs DS-UWB dragged 802.15.3a to death | No civil war, but born at the wrong time | One Bluetooth SIG in control, with continuous version evolution |
| Wired keeps improving; wireless has to outrun it | USB 2.0 → USB 3.0 widened the gap | Type-C / USB 3.1 / DP Alt Mode converged | Wireless schemes do not compete with wire on bandwidth; they compete on "freedom only wireless has" |
| Ecosystems ride the installed base | The DWA tried to stay compatible with the installed base and became a burden itself | A dock needs a dedicated module | HOGP reuses the HID descriptor; installed software changes nothing |

One sentence: **the wireless-peripheral market was eventually eaten by three parties — BLE (low power / interoperability) + 2.4G proprietary schemes (low latency / report rate) + Wi-Fi Direct (direct transfer) — and was not taken over by "another wireless cable".**

### 3.1 Parameters against the eventual winners

| Metric | WUSB (2005) | MA-USB (2015) | BLE | 2.4G proprietary scheme |
|---|---|---|---|---|
| Peak rate | 480 Mbps | ≈Gbps (depends on 802.11ad) | 1–2 Mbps | 1–2 Mbps (proprietary frames) |
| Power target | Peripheral class (wire replacement) | Dock class | A coin cell for several years | A rechargeable battery for months–several years |
| Link cost (in the currency of the time) | Tens of dollars | Over a hundred dollars (module) | Under a dollar | Under a dollar |
| Penetration / coverage | Poor (UWB pressed down to the noise floor) | Extremely poor (60 GHz fears walls) | Good (2.4 GHz) | Good (2.4 GHz) |
| Host-side ecosystem | Needs a WUSB stack + HWA | Needs a dedicated driver | Built into the OS | Invisible (enumerates as HID) |

The conclusion is immediate: two generations of "wireless USB" lost on cost and ecosystem. The winners' moat is "cheap enough to ignore + zero host-side driver".

## 4. Why the knowledge tree keeps this dead branch

1. **Completeness**: writing about "USB and wireless" cannot skip the route the official body actually tried, or readers will mistake a 2.4G dongle or BLE for "wireless USB" — they are not, on the air protocol.
2. **Avoid reinventing**: WUSB's "cable-association pairing" (plug in to exchange keys) and MA-USB's "decouple transfer semantics from the medium" still cast shadows on today's USB4 tunneling, Wi-Fi 7 multi-link, and similar designs.
3. **A decision reference**: whenever someone wants to "build another wireless USB", these two histories are the best roadblock.

## Related nodes

- [00 Wireless overview and the USB intersection](00-无线概览与USB交汇.md)
- [BLE / 00 BLE overview](BLE-低功耗蓝牙/00-BLE概述.md)
- [10 trunk — USB core / 01 Overview and version history](../10-树干-USB核心/01-概述与版本演进.md) — comparison with how USB's own versions evolved
- [10 trunk — USB core / 06 The four transfer types](../10-树干-USB核心/06-四种传输类型.md) — MA-USB encapsulates exactly this semantics
- [10 trunk — USB core / 08 Enumeration and standard requests](../10-树干-USB核心/08-枚举流程与标准请求.md)
