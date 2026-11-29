# USBTree · A USB/BLE Domain Knowledge System

[![validate](https://github.com/tangjianfang/USBTree/actions/workflows/validate.yml/badge.svg)](https://github.com/tangjianfang/USBTree/actions/workflows/validate.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Content](https://img.shields.io/badge/%E5%86%85%E5%AE%B9-167%20%E7%AF%87%C2%B729901%E8%A1%8C-blue)
<!-- usbtree-stats: articles=167 lines=29901 entities=104 edges=102 specs=71 checks=15 -->

> **Knowledge tree × relation graph × executable skills × official specification cache**
>
> 🌐 Read online (searchable, phone-friendly): <https://usbtree.gumuhub.com> · How it is built: [site/README.md](site/README.md)
>
> English TL;DR — A Chinese knowledge system for USB & Bluetooth LE: a hierarchical
> knowledge tree (167 in-depth articles from the USB core to HID/CDC/MSC/UAC/UVC,
> Type-C/PD, USB4 and BLE), a typed knowledge graph (104 entities / 102 relations),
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
| 🍃 Sub-branch → leaf | HID report descriptors, BOT transfers, PD negotiation, GATT services… down to a single field / command / resistor value | Files and sections inside each branch |

## 📂 Directory structure

```
USBTree/
├── README.md · 00-知识树总图.md
├── 10-树干-USB核心/                  ← 一切的基础 (13 篇)
│   ├── 01 概述与版本演进   02 体系架构与分层模型
│   ├── 03 物理层与电气特性 04 信号编码与比特流
│   ├── 05 包格式与事务     06 四种传输类型
│   ├── 07 描述符详解       08 枚举流程与标准请求
│   ├── 09 集线器与连接管理 10 电源管理与挂起唤醒
│   ├── 11 错误处理与可靠性 12 TestMode与调试模式
│   └── 13 总线带宽与调度计算
├── 20-枝干-设备类协议/
│   ├── 00-设备类索引.md
│   ├── HID-人机接口设备/      (13 篇: 描述符/报告/Usage/键鼠/触摸/跨传输 + 规范级附录)
│   ├── CDC-通信设备类/        (4 篇: 概述/ACM 虚拟串口/ECM-NCM-RNDIS/请求通知全表)
│   ├── MSC-大容量存储/        (3 篇: BOT/SCSI 与 UFI/操作码与 Sense 全表)
│   ├── Audio-UAC/             (4 篇: 概述/UAC1/UAC2-3/实体与请求全表)
│   ├── Video-UVC/             (2 篇: UVC 详解/控制与格式全表)
│   └── 其他设备类/            (11 篇: DFU/CCID/PTP-MTP/打印机/蓝牙控制器/WebUSB/MIDI/USBTMC/长尾类/AV/PHDC)
├── 30-枝干-接口与供电/        (9 篇 + 00-索引: 接口形态/Type-C/BC1.2/USB PD/AltMode/OTG与HNP/PD深入/PD消息全表/TypeC状态机)
├── 40-枝干-高速演进/          (9 篇 + 00-索引: USB3.x/USB4 与雷电/版本对比/USB3x包格式与LTSSM/USB4深入/USB3x规范级/USB4规范级/DROM/CM指南)
├── 50-枝干-无线关联/
│   ├── 00-无线概览与USB交汇.md · 99-WirelessUSB与MA-USB历史.md
│   └── BLE-低功耗蓝牙/        (17 篇: 架构HCI/链路层/广播/ATT-GATT/GAP/SMP/HOGP/对比/LEAudio/Mesh/经典Profile/LLCP全表/测向与信道探测/RF参数全表/A2DP参数/标准UUID全表)
├── 60-枝干-主机侧与实现/      (9 篇 + 00-索引: 主机控制器栈/操作系统/固件栈/libusb/实战TinyUSB/实战libusb/实战Gadget与usbip/Windows驱动开发/macOS与Linux主机开发；子分枝 固件开发入门/ 10 篇 + 索引)
├── 65-枝干-框架与API/          (12 篇 + 00-索引: 浏览器API与安全模型/WebUSB/WebHID/WebSerial与WebBluetooth/网页配置器与VIA/Node.js/libusb与hidapi/OS原生API/多语言绑定/WebUSB固件桥接/对比选型/实战七例)
├── 70-枝干-调试测试与安全/    (5 篇 + 00-索引: 抓包/排查手册/合规认证/USB 安全与 BadUSB/合规测试实操)
│   └── 工具与分析仪/          (19 篇: 抓包原理/商用分析仪/PD与电气仪器/开源工具/对比选型/软件抓包/设备信息/仿真虚拟化 + 10 个实战案例)
├── 78-AI时代的USB/            (13 篇 + 00-索引: AI 读规范与幻觉陷阱/描述符生成审查/抓包与 MCP/驱动固件与模糊测试/Agent 硬件在环/AI 加速器/UVC-UAC 带宽/USB4 eGPU 与 PD/机器人/可穿戴与安全/提示词模板/经验与坑/本地助手)
├── 80-参考资料/               (官方规范原文缓存: 71 份（清单 tools/spec_fetch.sh，二进制不入库） + 索引 README + 提取文本)
├── 90-附录/                   (3 篇: 术语表/速查表大全/时序参数全表)
├── ai-kb/                     (给 AI 参考的技术文档: index.md · 38 个主题 · llms-full.md；python3 tools/ai-kb/build_kb.py 重建)
├── tech-doc/                  (官方规范可追溯的结构化知识库 + HTML 阅读版: 00–12 共 13 篇 .md/.html · llms-full.md · build/；见 tech-doc/README.md)
├── docs/                      (epics · evolve-log · lessons)
├── graph/                     (entities.yaml · relations.yaml · naming.yaml · export.mmd)
├── scripts/                   (retired/ 历史驱动脚本)
├── skills/                    (Agent 技能包: 枚举排查/抓包分析/规范检索/设备构建)
├── tools/                     (validate.sh · gen_graph.sh · gen_naming.py · gen_stats.py · inject_frontmatter.sh · spec_extract.sh · spec_fetch.sh · check_orphans.py · check_learn.py · ai-kb/build_kb.py)
└── COVERAGE.md                (覆盖率记分卡: 分领域百分比与维护规则)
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

## 🎯 Three reading paths

1. **Driver / kernel**: trunk → [host-controller stack](60-枝干-主机侧与实现/01-主机控制器栈全景.md) → [capture](70-枝干-调试测试与安全/01-协议分析仪与抓包.md)
2. **Embedded firmware**: trunk 06/07/08 → the target device class → [firmware stack](60-枝干-主机侧与实现/03-设备端固件栈.md) → [troubleshooting handbook](70-枝干-调试测试与安全/02-枚举失败排查手册.md)
3. **Hardware / power**: trunk 03/10 → [interface and power](30-枝干-接口与供电/01-接口形态演进.md) → [high-speed evolution](40-枝干-高速演进/01-USB3x与SuperSpeed.md)

## 📌 Where the two trunks meet

- **BLE does not depend on USB**. The real meeting points are: a USB Bluetooth adapter (HCI over USB), HID report descriptors reused across transports (HOGP), and a 2.4 GHz proprietary wireless dongle. See the [wireless overview](50-枝干-无线关联/00-无线概览与USB交汇.md).
- **Type-C ≠ USB rate**: connector form, data rate, and the power protocol are three decoupled things. See [Type-C in detail](30-枝干-接口与供电/02-USBType-C详解.md).

## 🤖 Agent guide (Graph + Skill, two engines)

- **Graph answers "what is known"**: `graph/entities.yaml` (104 entities: protocols / classes / mechanisms, with class codes and a primary document) + `graph/relations.yaml` (102 typed relation edges: carries/reuses/supersedes/tunnels/enables…, each edge carrying evidence that points at the body). Example query: "HOGP reuses HID-ReportDescriptor" — reuse across transports, generational replacement (BOT→UAS, ECM→NCM, OTG→DRP), and tunnel carriage (USB4→USB3/PCIe/DP) are all structured and queryable. The panorama is `graph/export.mmd`.
- **Skill answers "how to do it"**: four skill packs under `skills/`, each with a trigger condition, step-by-step actions, a verification command, and a fallback path —
  1. [usb-enum-troubleshoot](skills/usb-enum-troubleshoot/SKILL.md): stage-by-stage troubleshooting of enumeration failure;
  2. [usb-capture-analysis](skills/usb-capture-analysis/SKILL.md): trace-analysis method and an anomaly-signature table;
  3. [usb-spec-lookup](skills/usb-spec-lookup/SKILL.md): a four-level lookup strategy from quick tables → knowledge tree → cached specification PDF;
  4. [build-usb-device](skills/build-usb-device/SKILL.md): routing among TinyUSB / libusb / gadget engineering templates.
- **How to activate**: copy `skills/<name>/` into the skill directory of the Agent platform you use (for example ZCode's skills directory), or cite SKILL.md directly as part of the system prompt.
- **A derived library for AI retrieval**: `ai-kb/` collects the body into topic files with frontmatter (purpose and how to rebuild: [ai-kb/README.md](ai-kb/README.md)). It is generated and is not counted in the article totals above. After changing the trunk or a branch, run `python3 tools/ai-kb/build_kb.py` from the repository root.
- **USB in the AI era**: [78-AI时代的USB/](78-AI时代的USB/00-索引.md) explains how to let an Agent use this knowledge base and USB hardware safely — RAG citation discipline, a minimal read-only MCP tool (usbmon/tshark), a human-confirmation guardrail for flash-class operations, and how to stand up a local-model assistant.
- **A specification-traceable knowledge base**: `tech-doc/` is organized from official specifications and platform documents with the [tech-doc skill](https://github.com/tangjianfang/tech-doc), and ships an HTML reading edition under the same names (how it divides work with the body and `ai-kb/`, and how to rebuild it, is in [tech-doc/README.md](tech-doc/README.md)). It is not counted in the article totals above.
- **Consistency guarantee**: `bash tools/validate.sh` (15 checks in all: links / fences / graph references / frontmatter / edge endpoints / titles / export / unique H1 / naming blocks / orphan pages / statistics / learning-center question bank / tool-library data / narration audio / home-page version marker). `bash tools/gen_graph.sh` regenerates the panorama after the relation tables change. Numbers follow `python3 tools/gen_stats.py`. `ai-kb/` and `tech-doc/` do not take part in content-page checks or article counts.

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
