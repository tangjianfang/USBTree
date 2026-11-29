---
title: "PD and Type-C Analyzers and Electrical Test Instruments"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/03-PD与Type-C分析仪及电气测试仪器.md
---
# PD and Type-C Analyzers and Electrical Test Instruments

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [CC/PD and electrical]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Protocol background: [USB PD Protocol](../../30-枝干-接口与供电/04-USBPD协议.md) · [Type-C State Machines and CC Timing](../../30-枝干-接口与供电/09-TypeC规范级-状态机与CC时序.md)

A USB data analyzer looks at D+/D− and the SS differential pairs. **Power and Type-C negotiation happen on CC**, and electrical-quality problems are visible only on an oscilloscope. This page covers those two classes of instrument that "a data analyzer cannot see".

## 1. Principle

### 1.1 What to capture on CC

| Layer | Contents | Specification basis |
|---|---|---|
| Resistance / voltage state | CC voltage set by Rp/Rd/Ra, Attach/Detach, orientation (CC1/CC2) | Type-C specification Chapter 4 |
| PD physical layer | BMC encoding, fBitRate **270 / 300 / 330 kbps** (min/nom/max) | PD R3.3 Table 5.9 |
| PD link layer | 4b5b, SOP/SOP′/SOP″ start sequences, CRC-32, GoodCRC (replied within tReceive 0.9–1.1 ms) | PD R3.3 Chapters 5 and 6; Table 7.10 |
| PD policy layer | Source_Capabilities → Request → Accept → PS_RDY; Reject/Wait; Soft/Hard Reset; VDM, Alt Mode entry | PD R3.3 Chapters 6, 8, and 9 |
| Power | VBUS voltage/current changing with the contract, VCONN | PD R3.3 Chapter 7 |

The core value of a PD analyzer is putting **messages and VBUS/CC voltage on the same time axis**: for example, whether VBUS has already reached the new voltage when PS_RDY is sent, and whether VBUS falls and then recovers as required after a Hard Reset.

### 1.2 The electrical-test chain

A correct protocol does not mean the signal passes. The USB 2.0 HS eye, rise/fall time, and Chirp amplitude, and the USB 3.x transmitter eye, jitter, and receiver margin, are all measured with an **oscilloscope + compliance fixture + compliance software**. The device under test first enters a test mode: USB 2.0 sends patterns such as Test_Packet through `SET_FEATURE(TEST_MODE)`; USB 3.x enters the LTSSM Compliance Mode and sends compliance patterns (see [Hands-on Compliance Testing](../05-合规测试实操.md)).

## 2. Architecture

```mermaid
flowchart TB
    subgraph PDL["PD protocol link"]
        SRC["Source / DFP<br/>charger, host"] <-->|"Type-C cable"| PDA["PD / Type-C analyzer<br/>high-impedance CC listen · VBUS/IBUS sample"]
        PDA <-->|"Type-C cable"| SNK["Sink / UFP<br/>peripheral under test"]
        PDA --> SW["Analysis software<br/>PD messages + voltage curve on one screen"]
    end
    subgraph ELEC["Electrical test (a separate link)"]
        DUT2["Device under test<br/>TEST_MODE / Compliance Mode"] --> FIX["Compliance test fixture"]
        FIX --> SCOPE["Real-time oscilloscope<br/>eye · jitter · rise time"]
        SCOPE --> CTS["Compliance software<br/>automatic judgment · report"]
    end
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef ext fill:#fef9c3,stroke:#ca8a04,color:#713f12
    class SRC,SNK,DUT2 hw
    class PDA,SW,FIX,SCOPE,CTS ext
```

## 3. PD / Type-C analyzers

| Model | PD capability (vendor's own words) | What else it can see | Notes |
|---|---|---|---|
| **Ellisys Type-C Tracker** | PD 3.1, VDM, Type-C voltage states; EPR | USB 2.0 LS/FS/HS, DP Alt Mode and AUX, TBT3/USB4 sideband, HDMI Alt Mode, TCPCI/I²C/UART/SPI/SWD, 16 logic channels | Pocket size, bus powered; measures VBUS (up to 55 V), SBU, CC, VCONN; high-speed pairs pass through passively |
| **Ellisys USB Explorer 350** | PD 3.0 (Baseband); Type-C CC needs a custom cable | USB 3.2 x1 Gen1/Gen2, USB 2.0, VBUS (EPR hardware 0–54 V, ±5 A), logic | Generator can emulate Sink/Source/DRP and an e-marker cable |
| **Teledyne LeCroy Mercury T2C / T2P** | PD 2.0/3.0 BMC (option): message type, Source/Sink capability, role swap, VCONN, Hard/Cable Reset, Alt Mode enter/exit | USB 2.0 | T2P adds Power Tracker (VBUS and CC voltage plots); a 100 W bidirectional cable is included |
| **Teledyne LeCroy Voyager M310C/M310P, M4x** | CC (PD) messages; the M4x compliance suite includes PD (SPR) and Type-C functional verification; PD Exerciser | USB 3.2 / USB4 | See [02 Commercial USB protocol analyzers](02-商用USB协议分析仪详解.md) |
| **Total Phase USB Power Delivery Analyzer** | — | — | **Discontinued**; the vendor's recommended replacement is the Infineon CY4500 EZ-PD Protocol Analyzer |
| **Infineon CY4500 EZ-PD Protocol Analyzer** | Total Phase says its function is comparable to the original PD analyzer | — | This library has not checked its specifications item by item. Before buying, follow the Infineon site |
| **Twinkie (Chromium OS)** | Sniff CC1/CC2, can inject PD messages, can present Rd/Rp/Ra; monitor VBUS/VCONN | — | Open source. See [04 Open-source and low-cost analysis tools](04-开源与低成本分析工具.md) |

**Where it applies**: charge negotiation fails, fast charge does not trigger, a display / dock cannot enter Alt Mode, role swap (PR_Swap/DR_Swap) is abnormal, an e-marker cable is not recognized.
**Limits**: a PD analyzer cannot see the policy decision inside the TCPC/PD controller (why a particular PDO was chosen). Combine it with a firmware log or the Linux TCPM log. EPR (>20 V) needs hardware that explicitly supports EPR. Older hardware's VBUS range only goes to 25 V (the Ellisys EX350 page notes that pre-EPR hardware tops out at 25 V).

**PD messages + VBUS on one screen, and compliance tests** (📦 official screenshots):

![Teledyne LeCroy official screenshot: a PS_RDY message in Trace View and the Vbus Power Tracker curve below, marked Delta(V) 9.984 V and the maximum rising slope](../../site/public/img/tools/vendor-lc-m3-power-tracker.webp)

*Source: <https://www.teledynelecroy.com/protocolanalyzer/usb/voyager-m4x>, captured 2026-11. A Voyager-series software screenshot shown on that page.*

![Teledyne LeCroy USB Compliance Suite official screenshot: PD compliance items (TDA 2.x), Pass/Fail item by item](../../site/public/img/tools/vendor-lc-m310c-pd-compliance.webp)

*Source: <https://www.teledynelecroy.com/protocolanalyzer/usb/voyager-m4x>, captured 2026-11. A Voyager-series software screenshot shown on that page.*

![Total Phase official screenshot: Current/Voltage Monitor, VBUS voltage and current curves](../../site/public/img/tools/vendor-tp-current-voltage.webp)

*Source: <https://www.totalphase.com/products/data-center/>, captured 2026-11.*

## 4. Electrical test instruments (oscilloscope + compliance software)

| Object under test | Example official toolchain | Points |
|---|---|---|
| USB 2.0 transmitter (eye, rise/fall time, Chirp) | Keysight **D9010USBC** USB 2.0 compliance test software + Infiniium oscilloscope + E2649B fixture | The software configures the scope automatically, does the eye template and timing items, and produces a report |
| USB 3.2 Gen1/Gen2 transmitter | Keysight **D9020USBC** USB 3.2 compliance test software + U7242A fixture | The scope bandwidth Keysight's MOI requires rises with the rate (Gen 2 higher than Gen 1). Follow the latest MOI |
| USB-IF official protocol / electrical tools | USB-IF compliance tools (USBCV, HSETT, and similar) | See [Hands-on Compliance Testing](../05-合规测试实操.md) |

Tektronix and Teledyne LeCroy oscilloscopes also offer USB compliance-test options. Models and fixtures follow each vendor's current site. **A protocol analyzer cannot replace an oscilloscope**: the analyzer only reports a result such as "CRC error / training failed". It does not tell you whether the cause is insufficient amplitude, too much jitter, or an impedance mismatch.

## 5. Where it applies, and limits

- A PD problem starts on a PD analyzer. Only when the messages look compliant but VBUS behavior is abnormal do you use an oscilloscope / electronic load to look at the power transient.
- Electrical tests require the device under test to support test mode. If product firmware has masked `TEST_MODE`, prepare a dedicated test firmware.
- The fixture and the scope bandwidth are hard floors. "Probing D+/D− with an ordinary probe" can only show a coarse low-speed / full-speed waveform. It cannot measure an HS eye.

## 6. Hands-on case: a 65 W charger negotiates only 5 V with a laptop

> 🧪 **Example trace** (an Ellisys/LeCroy-style PD message list, constructed for teaching)

```text
Time (ms)  SOP   Dir        Message                      Key fields                               VBUS (V)
0.000      SOP   SRC→SNK    Source_Capabilities          PDO1 5V/3A  PDO2 9V/3A  PDO3 15V/3A  PDO4 20V/3.25A   5.02
0.950      SOP   SNK→SRC    GoodCRC                                                                5.02
8.400      SOP   SNK→SRC    Request                      ObjPos=4  OpCurrent=3.25A  MaxCurrent=3.25A  5.02
9.300      SOP   SRC→SNK    GoodCRC                                                                5.02
11.100     SOP   SRC→SNK    Reject                                                                 5.02
...        (Sink returns to wait; every later Request is Rejected)
```

**How to read it**: the timing itself is compliant — the Sink sends Request within tReceiverResponse (≤15 ms, PD R3.3 Table 7.10), and the Source also replies within that limit. The Request selects PDO number 4 (20 V/3.25 A), and the current does not exceed that PDO's maximum, yet the Source returns Reject. Move the analyzer between the Source and the e-marker cable and look at SOP′:

```text
Time (ms)  SOP    Dir         Message                     Key fields
-120.0     SOP'   SRC→CABLE   Discover_Identity (REQ)
-119.1     SOP'   —           (no GoodCRC; gave up after nRetryCount retries)
```

**Root cause**: the cable has no e-marker (or the e-marker does not answer SOP′ Discover Identity). The Source can only treat it as a 3 A cable, but its Source_Capabilities still advertised PDO4 at 3.25 A — the Request is compliant, and it is rejected by the Source's own cable current-limit policy. This is the Source firmware's advertised capability disagreeing with the cable's capability.
**Fix**: when the Source does not recognize a 5 A cable, the maximum current of each PDO in Source_Capabilities should not exceed 3 A (the Type-C/PD current limit for a cable with no e-marker is in PD R3.3 Chapters 4 and 6); or switch to a 5 A cable with an e-marker.
**Verification**: recapture the same topology. Confirm PDO4 of Source_Capabilities becomes 20 V/3 A, that Request → Accept → PS_RDY is complete, and that VBUS is already stable near 20 V at the moment of PS_RDY.

A more complete PD failure mode (Request timeout triggering Hard Reset, and why HardResetCounter never runs out and forms a loop) is in [15 Case: PD contract negotiation failure](15-案例-PD契约协商失败.md).

## Sources

- USB PD R3.3 V1.0 (2026-10): Table 5.9 BMC Common Requirements (fBitRate), Table 7.10 (tReceive), §9.2.3.3 PE_SRC_Send_Capabilities
- Ellisys Type-C Tracker Technical Data <https://ellisys.com/products/ctr1/technical.php>; USB Explorer 350 Technical Data <https://ellisys.com/products/usbex350/technical.php>
- Teledyne LeCroy Mercury T2C/T2P <https://www.teledynelecroy.com/protocolanalyzer/usb/usb-mercury-t2c-t2p>; Voyager M4x <https://www.teledynelecroy.com/protocolanalyzer/usb-voyager-m4x>; models that support the PD Exerciser <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/traffic-generation-usb-3-2-usb4-and-pd-exerciser>
- Total Phase USB PD Analyzer discontinuation notice <https://www.totalphase.com/products/usb-power-delivery-analyzer/>
- Chromium OS Twinkie <https://www.chromium.org/chromium-os/developer-library/guides/hardware-schematics/twinkie/>
- Keysight D9010USBC <https://www.keysight.com/us/en/product/D9010USBC/usb-2-0-compliance-test-software.html>; D9020USBC <https://www.keysight.com/us/en/lib/software-detail/instrument-firmware-software/d9020usbc-usb-32-compliance-test-software-and-30day-trial-license-2524182.html>
