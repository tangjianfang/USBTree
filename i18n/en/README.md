# USBTree · A USB/BLE Domain Knowledge System

[![validate](https://github.com/tangjianfang/USBTree/actions/workflows/validate.yml/badge.svg)](https://github.com/tangjianfang/USBTree/actions/workflows/validate.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Content](https://img.shields.io/badge/%E5%86%85%E5%AE%B9-173%20%E7%AF%87%C2%B730477%E8%A1%8C-blue)
<!-- usbtree-stats: articles=173 lines=30477 entities=118 edges=112 specs=71 checks=17 -->

> **Knowledge tree × relation graph × executable skills × official specification cache**
>
> 🌐 Read online (searchable, phone-friendly): <https://usbtree.gumuhub.com> · How it is built: [site/README.md](site/README.md)
>
> English TL;DR — A Chinese knowledge system for USB & Bluetooth LE: a hierarchical
> knowledge tree (173 in-depth articles from the USB core to HID/CDC/MSC/UAC/UVC,
> Type-C/PD, USB4 and BLE), a typed knowledge graph (118 entities / 112 relations),
> executable agent skills, and an index of 71 cached official specifications.
> Content is MIT-licensed; third-party specification binaries are not
> redistributed — fetch them via [80-参考资料/README.md](80-参考资料/README.md)
> or `bash tools/spec_fetch.sh`.

With **USB** as the trunk, every protocol that depends on or is associated with USB (HID, CDC, MSC, UAC, UVC, Type-C/PD, USB4, BLE…) is a branch, descending layer by layer to sub-branches and leaf knowledge points. This is a Chinese knowledge system. The four forms each do their own job: the body knowledge tree is for people to study, the `graph/` relation graph is for machines to query, the `skills/` skill packs are for an Agent to execute, and the `80-参考资料/` official specification cache is the final referee. `tools/validate.sh` checks the whole library's consistency in one command, and `COVERAGE.md` records coverage.

## 🌳 The tree metaphor

| Part | Contents | Location |
|---|---|---|
| 🌱 Root | Overview and map | This file, [knowledge tree map](00-知识树总图.md) |
| 🌳 Trunk | USB core protocol (13 articles) | [10-树干-USB核心/](10-树干-USB核心/01-概述与版本演进.md) |
| 🌿 Main branches | Seven branches: device classes / interface and power / high-speed evolution / wireless association / host-side implementation / frameworks and APIs / debug and security | Directories `20–70` (including `65`) |
| 🤖 New branch | USB in the AI era: how AI helps USB engineering (specification RAG, descriptors, capture MCP, fuzzing, hardware-in-the-loop) + USB's role in AI hardware (accelerators, UVC/UAC, USB4 eGPU, PD power, robots, security) | [78-AI时代的USB/](78-AI时代的USB/00-索引.md) |
| 🦾 Joints and body | Embodied-robot communication: EtherCAT, CAN/CANopen/CiA 402, ROS 2 (DDS/RTPS), TSN, RS-485/Modbus, and where camera links sit in the overview | [72-枝干-具身机器人协议/](72-枝干-具身机器人协议/00-索引.md) |
| 🍃 Sub-branch → leaf | HID report descriptors, BOT transfers, PD negotiation, GATT services… down to a single field / command / resistor value | Files and sections inside each branch |

## 📂 Directory structure

```
USBTree/
├── README.md · 00-知识树总图.md
├── 10-树干-USB核心/                  ← the foundation of everything (13 articles)
│   ├── 01 Overview and Version Evolution          02 Architecture and the Layered Model
│   ├── 03 Physical Layer and Electrical Characteristics  04 Signal Encoding and the Bitstream
│   ├── 05 Packet Formats and Transactions         06 The Four Transfer Types
│   ├── 07 Descriptors in Detail                   08 Enumeration and Standard Requests
│   ├── 09 Hubs and Connection Management          10 Power Management, Suspend, and Wakeup
│   ├── 11 Error Handling and Reliability          12 Test Mode and Debug Mode
│   └── 13 Bus Bandwidth and Scheduling Calculations
├── 20-枝干-设备类协议/
│   ├── 00-设备类索引.md
│   ├── HID-人机接口设备/      (13 articles: descriptors / reports / Usage / keyboard and mouse / touch / cross-transport + spec-level appendix)
│   ├── CDC-通信设备类/        (4 articles: overview / ACM virtual serial port / ECM-NCM-RNDIS / full request and notification table)
│   ├── MSC-大容量存储/        (3 articles: BOT / SCSI and UFI / full opcode and Sense table)
│   ├── Audio-UAC/             (4 articles: overview / UAC1 / UAC2–3 / full entity and request table)
│   ├── Video-UVC/             (2 articles: UVC in detail / full control and format table)
│   └── 其他设备类/            (11 articles: DFU / CCID / PTP-MTP / printer / Bluetooth controller / WebUSB / MIDI / USBTMC / long-tail classes / AV / PHDC)
├── 30-枝干-接口与供电/        (9 articles + 00-index: connector form / Type-C / BC1.2 / USB PD / Alt Mode / OTG and HNP / PD in depth / full PD message table / Type-C state machine)
├── 40-枝干-高速演进/          (9 articles + 00-index: USB3.x / USB4 and Thunderbolt / version comparison / USB3x packet format and LTSSM / USB4 in depth / USB3x at spec level / USB4 at spec level / DROM / CM guide)
├── 50-枝干-无线关联/
│   ├── 00-无线概览与USB交汇.md · 99-WirelessUSB与MA-USB历史.md
│   └── BLE-低功耗蓝牙/        (17 articles: architecture and HCI / link layer / advertising / ATT-GATT / GAP / SMP / HOGP / comparison / LE Audio / Mesh / classic profiles / full LLCP table / direction finding and channel sounding / full RF-parameter table / A2DP parameters / full standard UUID table)
├── 60-枝干-主机侧与实现/      (9 articles + 00-index: host-controller stack / operating systems / firmware stack / libusb / hands-on TinyUSB / hands-on libusb / hands-on Gadget and usbip / Windows driver development / macOS and Linux host development; sub-branch 固件开发入门/ 10 articles + index)
├── 65-枝干-框架与API/          (12 articles + 00-index: browser APIs and the security model / WebUSB / WebHID / WebSerial and WebBluetooth / web configurator and VIA / Node.js / libusb and hidapi / OS-native APIs / language bindings / WebUSB firmware bridge / comparison and selection / seven hands-on examples)
├── 70-枝干-调试测试与安全/    (5 articles + 00-index: capture / troubleshooting handbook / compliance certification / USB security and BadUSB / hands-on compliance testing)
├── 72-枝干-具身机器人协议/    (5 articles + 00-index: bus-selection overview / EtherCAT / CAN, CANopen, and CiA 402 / ROS 2 and DDS / TSN / RS-485 and Modbus)
│   └── 工具与分析仪/          (19 articles: capture principles / commercial analyzers / PD and electrical instruments / open-source tools / comparison and selection / software capture / device information / simulation and virtualization + 10 hands-on cases)
├── 78-AI时代的USB/            (13 articles + 00-index: AI reading specifications and the hallucination trap / descriptor generation and review / capture and MCP / drivers, firmware, and fuzzing / agent hardware-in-the-loop / AI accelerators / UVC-UAC bandwidth / USB4 eGPU and PD / robots / wearables and security / prompt templates / lessons and pitfalls / local assistant)
├── 80-参考资料/               (official-specification original cache: 71 files (the list is tools/spec_fetch.sh; binaries are not committed) + index README + extracted text)
├── 90-附录/                   (3 articles: glossary / full cheat-sheet collection / full timing-parameter table)
├── ai-kb/                     (technical documents for AI reference: index.md · 38 topics · llms-full.md; rebuild with python3 tools/ai-kb/build_kb.py)
├── tech-doc/                  (a structured knowledge base traceable to official specifications + an HTML reading edition: 00–12, 13 articles in all, .md/.html · llms-full.md · build/; see tech-doc/README.md)
├── docs/                      (epics · evolve-log · iterate-log · lessons)
├── graph/                     (entities.yaml · relations.yaml · naming.yaml · export.mmd)
├── scripts/                   (retired/ historical driver scripts)
├── skills/                    (Agent skill packs: enumeration troubleshooting / capture analysis / specification lookup / device building / visible Chinese in English mode / audio course / internal iteration)
├── tools/                     (validate.sh · gen_graph.sh · gen_naming.py · gen_stats.py · inject_frontmatter.sh · spec_extract.sh · spec_fetch.sh · check_orphans.py · check_learn.py · ai-kb/build_kb.py)
└── COVERAGE.md                (coverage scorecard: per-area percentages and maintenance rules)
```

## 🧭 Quick navigation

**I want to…**

- Learn USB from zero → [Overview and Version History](10-树干-USB核心/01-概述与版本演进.md), then read the trunk in number order
- Build keyboard / mouse / gamepad firmware → [HID overview](20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md)
- Build a virtual serial port → [CDC-ACM](20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md)
- Understand a USB drive / card reader → [MSC and BOT](20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md)
- Build a sound card / microphone → [UAC overview](20-枝干-设备类协议/Audio-UAC/00-UAC概述.md)
- Build a camera / capture card → [UVC in detail](20-枝干-设备类协议/Video-UVC/00-UVC详解.md)
- Work on chargers / fast charge / cables → [Interface and power index](30-枝干-接口与供电/00-索引.md) → [Type-C](30-枝干-接口与供电/02-USBType-C详解.md) → [USB PD](30-枝干-接口与供电/04-USBPD协议.md)
- Look at USB 3 / USB4 / DROM / the connection manager → [High-speed evolution index](40-枝干-高速演进/00-索引.md)
- Write a host driver (including Windows / macOS / Linux) → [Host-side index](60-枝干-主机侧与实现/00-索引.md)
- Control a peripheral with WebHID / WebUSB / Node.js / hidapi / Python and similar frameworks → [Frameworks and APIs index](65-枝干-框架与API/00-索引.md) → [selection guide](65-枝干-框架与API/11-框架横向对比与选型指南.md)
- Build a web peripheral configurator (change DPI, remap keys) → [WebHID in detail](65-枝干-框架与API/03-WebHID详解.md) → [web configurator case](65-枝干-框架与API/05-网页配置器案例-WebHID与VIA.md)
- Troubleshoot, compliance, and security → [Debug, Test, and Security index](70-枝干-调试测试与安全/00-索引.md)
- Work on Bluetooth / BLE → [Wireless overview: where USB and BLE meet](50-枝干-无线关联/00-无线概览与USB交汇.md) → [BLE subtree](50-枝干-无线关联/BLE-低功耗蓝牙/00-BLE概述.md)
- A device will not enumerate → [Enumeration-Failure Troubleshooting Handbook](70-枝干-调试测试与安全/02-枚举失败排查手册.md)
- Capture USB packets → [Protocol Analyzers and Capture](70-枝干-调试测试与安全/01-协议分析仪与抓包.md)
- Choose / use a USB analyzer and tools, and see hands-on capture cases → [Tools and Analyzers index](70-枝干-调试测试与安全/工具与分析仪/00-工具与分析仪索引.md) → [analyzer comparison and selection](70-枝干-调试测试与安全/工具与分析仪/05-分析仪对比与选型指南.md)
- Write a host program that operates a device → [libusb and userspace access](60-枝干-主机侧与实现/04-libusb与用户态访问.md)
- Look up the official specification text → [80-参考资料/README.md](80-参考资料/README.md) (local cache of official specifications + direct-link index; the count follows the cache index page)
- Go deep on the USB PD state machine / message tables → [USB PD in depth](30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- Go deep on USB 3 signaling and the LTSSM → [USB3x packet format and LTSSM](40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- Learn LE Audio / Auracast → [LE Audio and LC3](50-枝干-无线关联/BLE-低功耗蓝牙/09-LEAudio与LC3.md)
- Talk to instruments / oscilloscopes → [USBTMC](20-枝干-设备类协议/其他设备类/08-USBTMC测试测量类.md)
- Write USB device firmware for the first time (architecture diagrams, flowcharts, an introduction) → [Firmware development introduction](60-枝干-主机侧与实现/固件开发入门/00-固件开发入门索引.md)
- Bring firmware / a host program up from zero → [Hands-on TinyUSB](60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md) · [Hands-on libusb](60-枝干-主机侧与实现/06-实战-libusb主机程序.md)
- Look up an abbreviation / encoding → [Glossary](90-附录/01-术语表.md) · [Quick-reference compendium](90-附录/02-速查表大全.md)
- Use AI to read a specification / review a descriptor / read a capture → [USB in the AI era index](78-AI时代的USB/00-索引.md) → [prompt templates and checklists](78-AI时代的USB/11-提示词模板与检查清单.md)
- Build AI hardware (accelerator stick / camera / eGPU / robot) → [UVC and UAC bandwidth calculation](78-AI时代的USB/07-UVC与UAC喂给模型-带宽与延迟计算.md) · [USB4 eGPU and PD power](78-AI时代的USB/08-USB4雷电外接GPU与AI设备供电.md)
- See the buses on a humanoid or legged robot (EtherCAT, CAN, ROS 2, TSN, Modbus) → [Embodied-robot communication protocols](72-枝干-具身机器人协议/00-索引.md)

## 🎯 Three reading paths

1. **Driver / kernel**: trunk → [host-controller stack](60-枝干-主机侧与实现/01-主机控制器栈全景.md) → [capture](70-枝干-调试测试与安全/01-协议分析仪与抓包.md)
2. **Embedded firmware**: trunk 06/07/08 → the target device class → [firmware stack](60-枝干-主机侧与实现/03-设备端固件栈.md) → [troubleshooting handbook](70-枝干-调试测试与安全/02-枚举失败排查手册.md)
3. **Hardware / power**: trunk 03/10 → [interface and power](30-枝干-接口与供电/01-接口形态演进.md) → [high-speed evolution](40-枝干-高速演进/01-USB3x与SuperSpeed.md)

## 📌 Where the two trunks meet

- **BLE does not depend on USB**. The real meeting points are: a USB Bluetooth adapter (HCI over USB), HID report descriptors reused across transports (HOGP), and a 2.4 GHz proprietary wireless dongle. See the [wireless overview](50-枝干-无线关联/00-无线概览与USB交汇.md).
- **Type-C ≠ USB rate**: connector form, data rate, and the power protocol are three decoupled things. See [Type-C in detail](30-枝干-接口与供电/02-USBType-C详解.md).

## 🤖 Agent guide (Graph + Skill, two engines)

- **Graph answers "what is known"**: `graph/entities.yaml` (118 entities: protocols / classes / mechanisms, with class codes and a primary document) + `graph/relations.yaml` (112 typed relation edges: carries/reuses/supersedes/tunnels/enables…, each edge carrying evidence that points at the body). Example query: "HOGP reuses HID-ReportDescriptor" — reuse across transports, generational replacement (BOT→UAS, ECM→NCM, OTG→DRP), and tunnel carriage (USB4→USB3/PCIe/DP) are all structured and queryable. The panorama is `graph/export.mmd`.
- **Skill answers "how to do it"**: seven skill packs under `skills/`, each with a trigger condition, step-by-step actions, a verification step, and a fallback —
  1. [usb-enum-troubleshoot](skills/usb-enum-troubleshoot/SKILL.md): stage-by-stage troubleshooting of enumeration failure;
  2. [usb-capture-analysis](skills/usb-capture-analysis/SKILL.md): trace-analysis method and an anomaly-signature table;
  3. [usb-spec-lookup](skills/usb-spec-lookup/SKILL.md): a four-level lookup strategy from quick tables → knowledge tree → cached specification PDF;
  4. [build-usb-device](skills/build-usb-device/SKILL.md): routing among TinyUSB / libusb / gadget engineering templates;
  5. [en-locale-visible-zh](skills/en-locale-visible-zh/SKILL.md): keep visible Chinese out of English mode;
  6. [usb-audio-course](skills/usb-audio-course/SKILL.md): spoken-course script, covers, and player data, with no automatic upload and no voice change;
  7. [usbtree-iterate](skills/usbtree-iterate/SKILL.md): one small verified batch across the product; the coordinator deploys only after an independent check.
- **How to activate**: copy `skills/<name>/` into the skill directory of the Agent platform you use (for example ZCode's skills directory), or cite SKILL.md directly as part of the system prompt.
- **A derived library for AI retrieval**: `ai-kb/` collects the body into topic files with frontmatter (purpose and how to rebuild: [ai-kb/README.md](ai-kb/README.md)). It is generated and is not counted in the article totals above. After changing the trunk or a branch, run `python3 tools/ai-kb/build_kb.py` from the repository root.
- **USB in the AI era**: [78-AI时代的USB/](78-AI时代的USB/00-索引.md) explains how to let an Agent use this knowledge base and USB hardware safely — RAG citation discipline, a minimal read-only MCP tool (usbmon/tshark), a human-confirmation guardrail for flash-class operations, and how to stand up a local-model assistant.
- **A specification-traceable knowledge base**: `tech-doc/` is organized from official specifications and platform documents with the [tech-doc skill](https://github.com/tangjianfang/tech-doc), and ships an HTML reading edition under the same names (how it divides work with the body and `ai-kb/`, and how to rebuild it, is in [tech-doc/README.md](tech-doc/README.md)). It is not counted in the article totals above.
- **Consistency guarantee**: `bash tools/validate.sh` (17 checks in all: links / fences / graph references / frontmatter / edge endpoints / titles / export / unique H1 / naming blocks / orphan pages / statistics / learning-center question bank / tool-library data / narration audio / home-page version marker / visible Chinese in English mode / audio course). `bash tools/gen_graph.sh` regenerates the panorama after the relation tables change. Numbers follow `python3 tools/gen_stats.py`. `ai-kb/` and `tech-doc/` do not take part in content-page checks or article counts.

## 🧾 Statement

Organized from the public specifications of USB-IF / Bluetooth SIG, for study and quick lookup. The specification text (usb.org, bluetooth.com) is the only authority. A mark of "see the specification text" means this library has not frozen an encoding detail that is uncertain.

## 🔧 How to extend this tree

Rules for a new node:
1. Judge the layer: a core mechanism → the trunk; a protocol family → a new branch directory; a submodule inside a protocol family → a subdirectory; a single-point fact → a section inside a file;
2. At the start of the file, mark the knowledge-tree location and the parent-node link in the unified format, and hang "Related nodes" at the end;
3. Update the mindmap in the [00 knowledge tree map](00-知识树总图.md) and the directory tree in this README.

## 🧪 Companion hands-on repository

[USB-Labs](https://github.com/tangjianfang/usb-labs) — the **full-stack hands-on companion** of this knowledge base: seven labs covering HID / CDC+DFU / MSC / UVC+UAC / PD / BLE dual-mode / a dock, from hardware circuit design, firmware, and host drivers through to the application layer and production-test tools, at a commercial grade ("how to do it" is there; "why" is in this library).

## 📄 License and specification copyright

- Original content of this library (body, graph, skill packs, tool scripts) is provided under the [MIT License](LICENSE);
- Official specification PDF/ZIP files under `80-参考资料/` (copyright USB-IF / Bluetooth SIG) are **not distributed with this repository** (excluded in .gitignore; a local cache is unaffected). Download them yourself from the official direct links in the [cache index](80-参考资料/README.md), and follow the license terms attached to each specification.
