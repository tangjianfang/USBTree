# COVERAGE · Knowledge Coverage Scorecard

<!-- usbtree-stats: articles=173 lines=30477 entities=118 edges=112 specs=71 checks=17 -->

> Scoring date: 2026-09-05 (after round three · EP-1/2/3; earlier rounds are in docs/evolve-log.md) · Scoring method is at the end. Goal: body coverage ≥95%, approaching 99% after counting "one step away via a cached specification".

## Scores by domain

| Domain | Coverage | vs. previous round | Main carriers | Remaining gaps (why unwritten / still to fill) |
|---|---|---|---|---|
| USB 2.0 core protocol | **97%** | +4 | Trunk, 13 articles (including [bandwidth and scheduling](10-树干-USB核心/13-总线带宽与调度计算.md) and the [timing-parameter tables](90-附录/03-时序参数全表.md)) | In-frame scheduler implementation strategy varies by host (the specification only sets the budget); a few OTG timers whose PDF extraction is misaligned are marked ※ |
| Device classes (five mainstream) | **96%** | +11 | Detail articles + five [specification-level appendices](20-枝干-设备类协议/HID-人机接口设备/12-HID规范级附录.md) (every request / every selector / every opcode, taken from the cached PDF) | A few two-column tables whose extraction is misaligned are marked "the original specification table is authoritative" |
| Device classes (long tail) | **90%** | +20 | [USBTMC](20-枝干-设备类协议/其他设备类/08-USBTMC测试测量类.md), [AV in detail](20-枝干-设备类协议/其他设备类/10-AV设备类详解.md), [PHDC in detail](20-枝干-设备类协议/其他设备类/11-PHDC健康医疗类.md), [long-tail classes](20-枝干-设备类协议/其他设备类/09-长尾设备类-AV-Billboard-Healthcare-I3C.md) | Some IEEE 11073 specialization codes are not listed (only three values held with confidence); public I3C-class material is limited |
| Type-C / PD | **99%** | +2 | Interface and power, 9 articles ([PD message tables](30-枝干-接口与供电/08-USBPD消息全表.md) at kernel-macro level, [Type-C state machines](30-枝干-接口与供电/09-TypeC规范级-状态机与CC时序.md) taken from the R2.5 text) | The PD 3.2 V1.2 body is now cached (`usb-core/USB-PD-3.2-V1.2.zip`; see [80 Reference Material](80-参考资料/README.md) and spec_fetch); places where the kernel and SVDM disagree are noted |
| USB 3.x / USB4 | **96%** | +11 | High-speed evolution, 9 articles ([USB3x specification level](40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md) at the level of Tables 8-1–8-26, [USB4 specification level](40-枝干-高速演进/07-USB4规范级-配置空间与隧道.md), [DROM](40-枝干-高速演进/08-USB4-DROM设备ROM规范.md), [CM guide](40-枝干-高速演进/09-USB4-CM指南要点.md)) | A few tables in the USB 3.2 text are misaligned on extraction (marked "the specification is authoritative"); new USB4 v2 adapter-type rows are unsettled; TMU precision nanosecond values were not extracted and are not written |
| BLE itself | **95%** | +15 | BLE, 17 articles ([LLCP full table](50-枝干-无线关联/BLE-低功耗蓝牙/12-LLCP控制过程全表.md) with 61 opcodes, [direction finding and channel sounding](50-枝干-无线关联/BLE-低功耗蓝牙/13-测向与信道探测.md), [RF parameter tables](50-枝干-无线关联/BLE-低功耗蓝牙/14-RF物理层参数全表.md), [standard UUID tables](50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md)) | New 6.0 LLCP (CS_SEC_REQ and 6 other items) is given only at opcode level; GATT characteristic semantics are not expanded item by item |
| Classic Bluetooth | **93%** | +18 | [classic Profile in detail](50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md), [A2DP/AVDTP parameters](50-枝干-无线关联/BLE-低功耗蓝牙/15-A2DP编解码与AVDTP参数.md) (A2DP 1.4.1 / AVDTP 1.3 / HFP 1.10 / AVRCP 1.6.3 are all cached) | AVRCP browsing / playlist detail can be deepened later as needed |
| Host side and implementation | **95%** | +7 | Host side, 9 articles ([Windows driver development](60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md), [macOS and Linux host development](60-枝干-主机侧与实现/09-macOS与Linux主机开发.md)) | A few KMDF constant spellings / DEXT systematic constants are handled as "the official documentation is authoritative" |
| Frameworks and APIs | **90%** | new | Frameworks and APIs, 12 articles ([browser API overview](65-枝干-框架与API/01-浏览器设备API总览与安全模型.md), [WebHID](65-枝干-框架与API/03-WebHID详解.md), [comparison and selection](65-枝干-框架与API/11-框架横向对比与选型指南.md), [seven hands-on cases](65-枝干-框架与API/12-实战案例-外设控制七例.md)); specifications and the blocklist are taken item by item from WHATWG/WICG text, and library APIs from official repositories | Flutter / React Native list only the community status; the Chromium internal "protected Usage" list follows the source and is not transcribed item by item |
| Debug / compliance / security | **90%** | +15 | Debug, 5 articles + [Tools and Analyzers](70-枝干-调试测试与安全/工具与分析仪/00-工具与分析仪索引.md), 19 articles (commercial / open-source analyzer comparison and selection, software-capture practice, 10 hands-on cases) ([hands-on compliance testing](70-枝干-调试测试与安全/05-合规测试实操.md); USB 2.0 Electrical Compliance Specification v1.08 is cached) | USB4-class laboratory testing is only an overview; USBCV distribution channels change with the official site; LeCroy/Ellisys prices and some capacities are not published |
| USB in the AI era | — | new | [USB in the AI era](78-AI时代的USB/00-索引.md), 13 articles (part A: AI enabling USB engineering / part B: USB's role in AI hardware), with facts / calculations / experience labeled separately | Benchmarks without a stated source are not collected; vendor product status changes over time and needs periodic review |
| Embodied-robot communication | — | new | [Embodied-robot protocols](72-枝干-具身机器人协议/00-索引.md), 6 articles (selection overview, EtherCAT, CAN/CANopen/CiA 402, ROS 2/DDS, TSN, RS-485/Modbus). Numbers are taken from ETG.2200, the EtherCAT Compendium, the ISO 11898-1 preview, public CiA pages, DDS 1.4, DDSI-RTPS 2.5, rmw `qos_profiles.h`, Modbus V1.02, and TIA-485 application notes | Camera links stay in the overview. The CiA 402 clause number, the 802.1AS default sync interval, and CSI-2/GMSL rates are marked to be verified. A vendor cycle time is not written as a specification constant |
| Graph / skill layer | — | — | `graph/` (118 entities / 112 edges), `skills/` (4 skill packs), `tools/` | Relation edges stay in sync as content updates (maintenance rules below) |

**Weighted total: about 95% (body basis) / ≈99% (body + one step away via a cached specification, 71 documents (consistent with the tools/spec_fetch.sh list; binaries are not stored in the repository), including extracted text for grep)**

## Scoring method

1. Denominator = the public specification-knowledge set of the "USB + related wireless" domain (bounded by USB-IF / Bluetooth SIG / Microsoft public documents);
2. Numerator = the part the knowledge-tree body covers at the granularity of "structure + mechanism + must-memorize numbers + specification-level quick tables"; isolated points below specification-appendix level need not be transcribed into the body, but must be marked "see the specification text" and the matching PDF must exist under `80-参考资料/` ("one step away");
3. Accuracy of written content is scored separately from coverage: this round required all 20 articles to extract numbers from cached specification PDFs and cite table numbers / sections, correcting several memory errors in the writing prompts (for example the FS frame of 12000 bits, tErrorRecovery of 25 ms, the ECM packet-filter request 0x43, and UAC1 selectors ending at 0x0A).

## Known residual-gap list (the last part outside 99%)

1. ~~PD specification body~~ → **resolved** (evolve endgame: the public usb.org direct link USB_PD_R3.2_V1.2_2.zip was found and cached; EPR message numbers 0x09/0x0A/0x0B were backfilled into 30/08, and timers are traced to Table 7.10);
2. ~~AVDTP standalone specification not cached~~ → **resolved** (evolve #4: AVDTP-1.3.pdf was cached; the 15-A2DP signaling-code table was checked against Table 8.6 and matches);
3. **A few USB4 v2 tables** (new v2 adapter-type rows, TMU precision) remain unsettled because PDF extraction is misaligned;
4. **The remaining IEEE 11073 specialization codes** (blood glucose / blood oxygen / heart rate);
5. GATT characteristic semantics are not expanded item by item (the GSS PDF is listed in `tools/spec_fetch.sh` and the cache index; the body still covers only high-frequency items).

## Maintenance rules (so the score does not rot)

1. Every added or modified knowledge-tree file → `bash tools/validate.sh` must pass;
2. Graph growth: a new protocol or mechanism → first land the entity in `graph/entities.yaml` → then add a `relations.yaml` edge (with evidence) → regenerate export.mmd with `bash tools/gen_graph.sh`;
3. When an official specification has a new edition → re-download by the direct-link rules in [80-参考资料/README.md](80-参考资料/README.md), and check affected chapters (especially naming specifications, PD, USB4, and BLE Core);
4. The standard method for specification-level content: extract the cached PDF with `pdftotext -layout` → grep to locate the section → mark a misaligned table "the original specification table is authoritative"; do not fill numbers from memory;
5. After each structural update, update this scorecard's date and numbers; the gap column may only gain or lose items, and the reason must be stated.
