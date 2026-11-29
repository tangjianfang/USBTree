---
title: "Commercial USB Protocol Analyzers in Detail"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/02-商用USB协议分析仪详解.md
---
# Commercial USB Protocol Analyzers in Detail

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [commercial analyzers]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Principles: [01 USB Capture Principles and Observation Layers](01-USB抓包原理与观测分层.md)

Three mainstream vendors: **Total Phase** (the Beagle series, strong on price/performance and the API), **Teledyne LeCroy** (Mercury / Advisor / Voyager; the CATC Trace view is the de facto industry standard, covering USB4 and compliance testing), and **Ellisys** (Explorer / Tracker, capturing USB + PD + VBUS + logic signals together). Every parameter in the tables below is taken from a vendor product page, data sheet, or user manual (checked 2026-11). An item the vendor has not published is written "not published".

## 1. Principle: the shared skeleton, and where the three differ

The shared skeleton is in [01 §2.2/§2.3](01-USB抓包原理与观测分层.md): pass-through + a listening PHY (USB 2.0), or bidirectional receive and reshape (USB 3.x) → FPGA decode/timestamp/filter/trigger → on-board buffer → upload to the PC. The differences are mainly in four places:

| Dimension | Total Phase | Teledyne LeCroy | Ellisys |
|---|---|---|---|
| Analysis software | Data Center (free, Win/Linux/macOS) | USB Protocol Suite (CATC Trace view; the host systems listed in the current manual are 64-bit Windows) | Ellisys USB Analysis software (Win10+, Linux, macOS; a free full-featured Viewer) |
| Further development | Beagle Software API (multiple languages, cross-platform; you can write your own disk writer / decoder) | Automation API / scripts (shipped with Protocol Suite) | Remote API automation (stated on the Type-C Tracker page) |
| Top of the product line | USB 3.0 5 Gbps (Beagle USB 5000 v2) | USB4 40 Gbps / TBT3/4 (Voyager M4x and higher models) | USB 3.2 Gen 2 10 Gbps + PD (EX350) |
| Active capability | Analysis only | The Voyager series has an Exerciser (traffic generation) and a compliance suite | The EX350 has a Generator (emulate host/device/Sink/Source) and an Examiner (compliance) |

## 2. Architecture: from the link under test to a conclusion

```mermaid
flowchart TB
    DUT["Host ⇄ device under test"] --> ANA["Analyzer hardware<br/>capture · trigger · filter"]
    ANA -->|"USB / GbE"| SW["Analysis software"]
    SW --> V1["Packet / transaction / transfer<br/>three-level view"]
    SW --> V2["Class decode<br/>HID · MSC · UAC · UVC …"]
    SW --> V3["Statistics<br/>throughput · error rate · time distribution"]
    SW --> EXP["Export<br/>CSV · text · proprietary trace"]
    EXP --> SCRIPT["Custom script<br/>report-rate histogram · vendor protocol"]
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef ext fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class DUT hw
    class ANA ext
    class SW,V1,V2,V3,EXP,SCRIPT host
```

## 3. Total Phase Beagle series

| Model | Rate | Time resolution | On-board buffer | Trigger / I/O | List price (2026-11) |
|---|---|---|---|---|---|
| **Beagle USB 12** | LS / FS | 21 ns | No large buffer; data streams straight to the PC over an HS link ("Capture traces to >25 GB") | The product page does not list a hardware trigger | US$495 (TP320221) |
| **Beagle USB 480** | LS / FS / HS | 16.67 ns | 64 MB | 4 digital inputs + 4 digital outputs (Mini-DIN 9, 3.3 V); hardware packet suppression; Chirp K/J detection; suspend/resume detection | US$1,295 (TP320510, the page marks Limited Availability) |
| **Beagle USB 5000 v2 Standard** | SS 5 Gbps + USB 2.0 at the same time | USB3 2 ns / USB2 16.7 ns | USB3 2 GB + USB2 128 MB | See Ultimate | not confirmed in this review |
| **Beagle USB 5000 v2 Ultimate** | Same as above | Same as above | USB3 4 GB + USB2 128 MB; SuperSpeed upload link | SMA trigger, 1 in and 1 out (USB3), Mini-DIN 9 (USB2), HDMI cross-analyzer sync; Complex Match trigger | US$6,000 (TP322610) |

**Data Center points** (data sheet / official blog): live display, search, and filter; an LTSSM graphical view; descriptor and class-level decode; automatic rate detection; capture files are saved as binary `.tdc`, and File → Export can export CSV (the vendor reminds you to clear "export visible records only"). There is also command-line batch export. Low-level error detection on the 5000 v2 includes an illegal PID, a CRC error, a timeout, a wrong frame number, and a wrong state transition.

**Where it applies**: the main tool for FS/HS peripheral debugging by one person or a small team; when the analyzer has to be wired into automated tests (the API is mature); and when the analysis software also has to run on a Linux/macOS host.
**Limits**: the top rate is only 5 Gbps (no Gen 2, no USB4); no PD capture (Total Phase's USB Power Delivery Analyzer is discontinued; the official recommended replacement is the Infineon CY4500 EZ-PD Protocol Analyzer); Data Center cannot stream directly to disk.

**The Data Center window** (📦 official screenshots):

![Total Phase Data Center official screenshot: the main window, a transaction list on the left, and filter/search plus a detail pane on the right](../../site/public/img/tools/vendor-tp-data-center-overview.webp)

*Source: <https://www.totalphase.com/products/data-center/>, captured 2026-11.*

![Total Phase Data Center official screenshot: HS class-level decode, the transaction list expanded to a class request, hex below and field decode on the right](../../site/public/img/tools/vendor-tp-hs-class-decoding.webp)

*Source: <https://www.totalphase.com/products/beagle-usb480/>, captured 2026-11. Class-level decode turns the 8 bytes of SETUP directly into a class-request name such as HID/MSC, the counterpart of Wireshark's usbhid/usbms dissectors, with packet-level timestamps added.*

![Total Phase Data Center official screenshot: the Statistics tab of the Beagle USB 480, counting packets, transactions, and errors by device/endpoint](../../site/public/img/tools/vendor-tp-beagle480-statistics-tab.webp)

*Source: <https://www.totalphase.com/products/beagle-usb480/>, captured 2026-11.*

## 4. Teledyne LeCroy

| Model | Protocol / rate | Recording memory | Key capabilities |
|---|---|---|---|
| **Mercury T2C** | USB 1.0/1.1/2.0 (1.2–480 Mb/s) + PD 2.0/3.0 (BMC, option USB-MCPD-M02-A) | 256 MB + spool-to-disk | Type-C port; high-impedance non-retiming probe; sequential trigger (Standard up to 4 states, Advanced 7 states, 2 sequences each); hardware filtering; live statistics; Alt Mode pass-through compatible |
| **Mercury T2P** | Same as T2C | 512 MB | Adds Power Tracker (VBUS and CC voltage plots) |
| **Advisor T3** | USB 2.0 + USB 3.2 Gen 1x1 (5 Gb/s) | The product page writes 2 GB; the specification table in the v10.50 user manual writes 1 GB or 4 GB (the figures disagree; the ordered configuration is authoritative) | Trigger on bus state, ordered sets (U0, SKP, and similar), packet type, and header fields (End of Burst, Packets Pending); drop SKP/idle/training sequences in real time; spool-to-disk; intelligent termination detection |
| **Voyager M310** | USB 2.0 + USB 3.2 Gen 2x1 (10 Gb/s) | 16 GB | Analysis + Exerciser; SMA external trigger in/out; GbE upload; derivative models such as M310C/M310P add Type-C/PD |
| **Voyager M4x** | USB4 40/20 Gb/s, USB 3.2 up to 20 Gb/s (x2), USB 2.0, PD (CC), TBT3/TBT4 | 32 GB | One analysis path + one Exerciser path; DP Alt Mode AUX; compliance suite: Type-C function, PD (SPR), USB 3.2 Gen1/Gen2 and x2 link layer, USB4 |

**USB Protocol Suite / CATC Trace**: a recording is folded layer by layer as "packet → transaction → transfer → class". Colored field cells are the signature of the CATC style. The recording-file extension is `.usb` (the default is `data.usb`; a dual channel is `data_0.usb`/`data_1.usb`); File → Save As → Save Range can cut out a packet-number range, and File → Export can export text or packet/transaction/table CSV. Traffic Summary and real-time statistics (RTS) give throughput and error rate per endpoint.

**Where it applies**: a team that needs USB 3.2 Gen 2, USB4/TBT, PD + USB on one screen, a traffic generator for fault injection, or a USB-IF link-layer/PD compliance pretest.
**Limits**: the analysis software currently lists only 64-bit Windows; high-end models are large and need AC power; prices are not published (the online store lists only some options), so a quote is required.

![Total Phase Data Center official screenshot: the LiveFilter pane, filtering live by device, endpoint, and packet type](../../site/public/img/tools/vendor-tp-usb-livefilter.webp)

*Source: <https://www.totalphase.com/products/data-center/>, captured 2026-11. LiveFilter filters at the display layer (it does not affect captured data). It corresponds to the "look only at EP0" step in the capture setup of §8.*

**The USB Protocol Suite window** (📦 official screenshots):

![Teledyne LeCroy official screenshot: a CATC-style Trace View, one row per packet, colored field cells showing each field name and value](../../site/public/img/tools/vendor-lc-m4x-decode.webp)

*Source: <https://www.teledynelecroy.com/protocolanalyzer/usb/voyager-m4x>, captured 2026-11. Each cell is one field (packet number, direction, type, length, time, …). Click to expand. These are the "colored field cells" the text refers to.*

![Teledyne LeCroy official screenshot: Mercury's advanced trigger setup, chaining multi-level trigger conditions with state boxes](../../site/public/img/tools/vendor-lc-mercury-adv-trigger.webp)

*Source: <https://www.teledynelecroy.com/protocolanalyzer/usb/mercury-t2>, captured 2026-11.*

## 5. Ellisys

| Model | Protocol / rate | Buffer | Key capabilities |
|---|---|---|---|
| **USB Explorer 200** | LS / FS / HS | 32 MB FIFO, data uploaded continuously | 16.67 ns timestamps; detects bit-stuffing, CRC5, and CRC16 errors; measures bus states such as Reset, Suspend, Keep Alive, and High Speed Handshake; a BNC trigger port; hardware trigger (Professional edition); can export XML/text/raw; has an SDK and a free Viewer |
| **USB Explorer 350** | USB 3.2 x1 Gen 1/Gen 2, USB 2.0, PD 3.0 (Baseband), VBUS (EPR hardware 0–54 V, ±5 A), 16 logic channels | Capacity not published on the product page | Synchronous capture of USB2/USB3/PD/VBUS/logic; USB3 time resolution 400 ps; adaptive equalization, configurable de-emphasis and swing; Generator emulates host/device/Sink/Source (including error injection); Examiner compliance; Type-C needs an adapter board and a custom cable |
| **Type-C Tracker** | PD 3.1, Type-C voltage states, USB 2.0 LS/FS/HS, DP Alt Mode and AUX, TBT3/USB4 sideband, HDMI Alt Mode, plus TCPCI/I²C/UART/SPI/SWD | not published | Pocket size, bus powered; high-speed differential pairs pass through passively ("typically 20 Gbps or higher can pass"); 5 ns time resolution; measures VBUS (up to 55 V), SBU, CC, and VCONN; EPR support |
| **USB Tracker 110** | USB 2.0 (an older low-cost model) | — | Ellisys says it is still sold (including an education price); this library has not obtained a complete specification table |

**Where it applies**: a product that tunes USB data and power/Type-C at the same time (a dock, a display, a peripheral with PD); one instrument that both captures and emulates a host or a device; cross-platform analysis software.
**Limits**: the EX350 is x1 only (no Gen 2x2/USB4); memory capacity is not published; the price is not published, and a quote is required.

**The Ellisys window** (📦 official screenshots):

![Ellisys USB Explorer 350 official diagram: the analyzer sits between the host under test and the device under test, uploads over USB 3.0 to the control computer, and captures USB 3.1, 2.0, PD, VBUS, and logic signals at the same time](../../site/public/img/tools/vendor-ellisys-ex350-setup-analyzer.webp)

*Source: <https://www.ellisys.com/products/usbex350/>, captured 2026-11.*

![Ellisys analysis-software official screenshot: the USB 3.1 Overview list, folded by protocol layer, Instant Link State on the right, Instant Timing at the bottom](../../site/public/img/tools/vendor-ellisys-ex350-soft-overview.webp)

*Source: <https://www.ellisys.com/products/usbex350/screenshots.php>, captured 2026-11.*

![Ellisys analysis-software official screenshot: the Instant Timing timeline, showing the distribution and spacing of packets in time](../../site/public/img/tools/vendor-ellisys-ex350-soft-timing.webp)

*Source: <https://www.ellisys.com/products/usbex350/screenshots.php>, captured 2026-11.*

## 6. Quick match to a scenario

| Your problem | The lowest commercial model that is enough |
|---|---|
| An FS/LS device (a keyboard, a simple HID, CDC) | Beagle USB 12 |
| An HS peripheral (an 8 kHz mouse, a UAC2 sound card, an HS HID configuration channel) | Beagle USB 480 / Ellisys EX200 / Mercury T2 |
| Type-C/PD and USB 2.0 at the same time | Mercury T2C/T2P (PD option), Ellisys Type-C Tracker |
| An SS 5 Gbps device | Beagle USB 5000 v2, Advisor T3 |
| SS 10 Gbps / need to generate abnormal traffic | Voyager M310, Ellisys EX350 |
| USB4 / TBT / link-layer compliance | Voyager M4x and above |

## 7. Limits (shared)

- All of them are **closed hardware + a proprietary trace format**. Exchanging a trace across vendors depends on CSV/text export.
- "Class decode" does not understand a vendor-defined HID report or vendor request. Decode those yourself on the exported data.
- Inserting an analyzer changes the channel (especially at SS). When a problem appears, first confirm "whether it still reproduces without the analyzer".

## 8. Hands-on case: capture a configuration client's HID Feature Report with an HS analyzer

Scenario: a peripheral configuration client on Windows (lighting, DPI settings) calls `HidD_SetFeature`, and the device occasionally does not take effect. At the software layer USBPcap shows every request completing successfully. The suspicion is that the device dropped data while it was busy, or that the timing is wrong.

**Steps**

1. Topology: host → Beagle USB 480 (or an equivalent) → mouse under test. Connect the analyzer's upload port to **another** computer (the Wireshark Wiki also recommends keeping the capture host and the host under test separate, so capture load does not affect the system under test).
2. Hardware filter: suppress SOF and NAK (otherwise 8000 SOFs per second at HS fill the buffer quickly).
3. Trigger condition: SETUP packet data = `21 09 xx 03 ...` (bmRequestType 0x21, a class request · interface · host to device; bRequest 0x09 SET_REPORT; the high byte of wValue 0x03 = a Feature report, see HID 1.11 §7.2).
4. Turn on USB class decode in Data Center and reproduce the problem.

> 📌 **Data in this section**: the analyzer trace is a 🧪 **example**. The ✅ measured look of the same kind of SET_REPORT(Feature) request in a software capture (including a 65-byte wLength, a STALL, and the comparison after the fix) is in [06 §6](06-软件抓包工具实操.md), and the capture can be downloaded and read alongside it.

> 🧪 **Example trace** (transaction level, constructed for teaching)

```text
#     Time          Transaction                                       Result
2041  12.400 115    SETUP  ADDR 3 EP0  21 09 05 03 01 00 41 00          ACK    ← SET_REPORT Feature ID=5, wLength=65
2042  12.400 118    OUT    ADDR 3 EP0  DATA1 64 bytes                    ACK
2043  12.400 121    OUT    ADDR 3 EP0  DATA0 1 byte                      NAK
2044  12.400 124    PING   ADDR 3 EP0                                    NAK    ← HS control/bulk OUT uses PING flow control
...   (PING/NAK × 811, about 1.9 ms)
2856  12.402 057    PING   ADDR 3 EP0                                    ACK
2857  12.402 060    OUT    ADDR 3 EP0  DATA0 1 byte                      ACK
2858  12.402 066    IN     ADDR 3 EP0  DATA1 0 bytes (status stage)      ACK
2859  12.402 190    SETUP  ADDR 3 EP0  21 09 05 03 01 00 41 00          ACK    ← the client sends the next one immediately
2860  12.402 193    OUT    ADDR 3 EP0  DATA1 64 bytes                    ACK
2861  12.402 196    OUT    ADDR 3 EP0  DATA0 1 byte                      ACK    ← the second one has no NAK and finishes quickly
```

**Analysis**: the last 1 byte of the first request was NAKed for 1.9 ms (at HS the host switches to PING probes and retransmits the data only after the device ACKs; see USB 2.0 §8.5.1; the software layer cannot see these PINGs at all) — the device does not accept data while it is writing Flash/EEPROM, which is allowed; but when the second request arrives immediately, the device **ACKs it directly**, which means the firmware, while "busy", accepted the new data into the same buffer and overwrote the first request before it was committed. The software layer can see only that both "succeeded".
**Root cause and fix**: while firmware is handling a Feature report, it should keep NAKing EP0 OUT (or ACK only at the status stage) until the previous one is finished; the client can read back (GET_REPORT) between the two writes and check.
**Verification**: replay 1000 times under the same trigger and count whether every SET_REPORT is followed by a complete NAK window plus a matching read-back.

## Sources

- Total Phase: Beagle USB 12 <https://www.totalphase.com/products/beagle-usb12/>, Beagle USB 480 <https://www.totalphase.com/products/beagle-usb480/>, Beagle USB 5000 v2 Ultimate <https://www.totalphase.com/products/beagle-usb5000-v2-ultimate/> and the data sheet <https://www.totalphase.com/media/datasheet/TP_Beagle_USB_5000_SuperSpeed_Protocol_Analyzer-Datasheet.pdf>; buffer-explanation blog <https://www.totalphase.com/blog/2020/08/how-does-the-beagle-usb-5000-v2-protocol-analyzer-store-data-beyond-its-internal-buffer/>; saving and exporting <https://www.totalphase.com/blog/2022/05/data-center-software-series-saving-exporting-captures/>; PD analyzer discontinuation notice <https://www.totalphase.com/products/usb-power-delivery-analyzer/>
- Teledyne LeCroy: Mercury T2C/T2P <https://www.teledynelecroy.com/protocolanalyzer/usb/usb-mercury-t2c-t2p> and the data sheet <https://cdn.teledynelecroy.com/files/pdf/mercury-t2c-datasheet.pdf>; Advisor T3 <https://www.teledynelecroy.com/protocolanalyzer/usb-advisor-t3> and manual specifications <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/advisor-t3-specifications>; Voyager M310 manual <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/voyager-m310-analyzer>; Voyager M4x <https://www.teledynelecroy.com/protocolanalyzer/usb-voyager-m4x> and the manual <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/voyager-m4x-analyzer>; recording options (`.usb` files) <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/general-tab>; CSV export <https://manuals.teledynelecroy.com/usb-protocol-suite-manuals/v10.50/exports-to-csv>
- Ellisys: USB Explorer 200 <https://www.ellisys.com/products/usbex200/technical.php>; USB Explorer 350 <https://ellisys.com/products/usbex350/technical.php> and the brochure; Type-C Tracker <https://ellisys.com/products/ctr1/technical.php>
- HID 1.11 §7.2 (SET_REPORT/GET_REPORT and report-type encoding)
