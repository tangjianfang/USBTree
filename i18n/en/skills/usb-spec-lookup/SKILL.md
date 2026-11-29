---
name: usb-spec-lookup
description: "Look up USB/BLE specification-level facts (field encodings, request codes, timing parameters, class codes, specification clauses). Use it when the user asks \"how a bRequest/wValue is encoded\", \"what a field’s values mean\", or \"which chapter of the specification states what\", or when the knowledge-tree body is marked \"see the specification text\" and needs to be traced. Search order: local cheat sheets → knowledge-tree chapters → locally cached official specification PDFs → official sources on the network."
---

# Looking up USB/BLE specification facts

## Search order (from fast to authoritative, escalating step by step)

> 🛠 Extract cached specification text in one step: `bash tools/spec_extract.sh <cache file> [search term]` (automatically unzip → pdftotext → grep).

1. **[The full cheat-sheet collection](../../90-附录/02-速查表大全.md)** — 12 high-frequency tables (descriptor type codes, standard requests, PID, maximum packet size, class codes, key values, GATT UUIDs, PD levels, timing parameters, naming cross-reference). 80% of encoding questions stop here;
2. **[Glossary](../../90-附录/01-术语表.md)** — abbreviation expansions and a one-sentence definition;
3. **Knowledge-tree chapters** — go straight there by the “topic → chapter” map below;
4. **The local official-specification cache (`80-参考资料/`, the final authority)** — open the PDF by the “topic → cache file” map below;
5. If none of them has it → an official source on the network (the usb.org document library / bluetooth.com specifications), and backfill the new fact into the knowledge tree.

## Topic → knowledge-tree chapter → locally cached specification

| Topic | Knowledge-tree chapter | Local cache (80-参考资料/) |
|---|---|---|
| USB 2.0 electrical / packets / transfers / enumeration / hubs | The matching article under [10-trunk](../../10-树干-USB核心/01-概述与版本演进.md) | `usb-core/USB2.0-Specification.zip` (PDF after unzip; chapters 5/8/9 are the core) |
| USB 3.x link layer / LTSSM / Header | [USB3x packet format and LTSSM](../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md) | `usb-core/USB3.2-Specification-2018.zip` |
| USB4 routing / tunnels / configuration space | [USB4 in depth](../../40-枝干-高速演进/05-USB4深入-路由隧道与配置.md) | `usb-core/USB4-Specification-v2-2025-11.zip` |
| Type-C pins / CC / Rp / Rd | [Type-C in detail](../../30-枝干-接口与供电/02-USBType-C详解.md) | `usb-core/USB-TypeC-Spec-2.5-2026.zip` (latest) or `USB-TypeC-Spec-R2.0.pdf` |
| PD messages / PDO / RDO / state machines | [PD in depth](../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md) · [full message table](../../30-枝干-接口与供电/08-USBPD消息全表.md) | `usb-core/USB-PD-3.2-V1.2.zip` (the public R3.2 V1.2 package, cached by EP-1); kernel cross-check: [pd.h](https://github.com/torvalds/linux/blob/master/include/linux/usb/pd.h) |
| OTG / SRP / HNP | [OTG and role switch](../../30-枝干-接口与供电/06-OTG与角色切换-HNP-SRP.md) | The USB2.0 zip contains the OTG supplement chapters |
| HID descriptors / Item / class requests | [HID branch](../../20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md) | `device-classes/HID-1.11.pdf`; look up Usage IDs in `HID-UsageTables-1.3.pdf` |
| CDC / ACM / ECM / NCM | [CDC branch](../../20-枝干-设备类协议/CDC-通信设备类/00-CDC概述.md) | `device-classes/CDC-1.2.zip` (includes the PSTN sub-specification) |
| MSC / BOT / UFI / UASP | [MSC branch](../../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) | `MSC-BOT-1.0.pdf`, `MSC-UFI-1.0.pdf`, `UASP-1.0.zip` |
| Audio UAC1/2 | [Audio branch](../../20-枝干-设备类协议/Audio-UAC/00-UAC概述.md) | `UAC-1.0.pdf` (+Formats/Terminals), `UAC-2.0-Errata-2025.pdf` (the recommended reading edition) |
| Video UVC | [UVC in detail](../../20-枝干-设备类协议/Video-UVC/00-UVC详解.md) | `device-classes/UVC-1.5.zip` |
| DFU state machine / requests | [DFU](../../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) | `device-classes/DFU-1.1.pdf` |
| CCID messages | [CCID](../../20-枝干-设备类协议/其他设备类/02-CCID智能卡.md) | `device-classes/CCID-1.1.pdf` |
| USBTMC / USB488 | [USBTMC](../../20-枝干-设备类协议/其他设备类/08-USBTMC测试测量类.md) | `device-classes/USBTMC-USB488-1.0.zip` |
| Billboard | [Long-tail device classes](../../20-枝干-设备类协议/其他设备类/09-长尾设备类-AV-Billboard-Healthcare-I3C.md) | `device-classes/Billboard-1.2.2.zip` |
| AV device class | [AV in detail](../../20-枝干-设备类协议/其他设备类/10-AV设备类详解.md) | `device-classes/AV-1.0.zip`, `AV-BDP-1.0.pdf` |
| PHDC | [PHDC health device class](../../20-枝干-设备类协议/其他设备类/11-PHDC健康医疗类.md) | `device-classes/PHDC-1.0.zip` |
| BLE link layer / GATT / SMP / HOGP | [BLE subtree](../../50-枝干-无线关联/BLE-低功耗蓝牙/00-BLE概述.md) | `bluetooth/Bluetooth-Core-6.0.pdf` (Vol 6=BLE, Vol 3=Host); the HOGP standalone `HOGP-1.0.pdf` |
| Classic Bluetooth profiles (HID/HFP/AVRCP) | [Classic profiles in detail](../../50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md) | `bluetooth/Bluetooth-HID-Profile-1.1.1.pdf`, `HFP-1.10.pdf`, `AVRCP-1.6.3.pdf` |
| A2DP/AVDTP codecs and signaling | [A2DP codecs and AVDTP parameters](../../50-枝干-无线关联/BLE-低功耗蓝牙/15-A2DP编解码与AVDTP参数.md) | `bluetooth/A2DP-1.4.1.pdf` (MANUAL, see spec_fetch), `bluetooth/AVDTP-1.3.pdf` (Table 8.6 signaling codes) |
| GATT characteristic fields / standard UUIDs | [ATT and GATT](../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) · [full standard UUID table](../../50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md) | `bluetooth/GATT_Specification_Supplement.pdf` (EP-2; UUID numbers follow the full table) |
| Compliance test (eye diagram / TestMode / USBCV) | [Compliance-test practice](../../70-枝干-调试测试与安全/05-合规测试实操.md) | `usb-core/USB2-Electrical-Compliance-v1.08.pdf` |
| Class-code master table | [Device-class index](../../20-枝干-设备类协议/00-设备类索引.md) | On the network: [USB-IF defined-class-codes](https://www.usb.org/defined-class-codes) |

## Hints for opening a cached PDF

- Several `.zip` files contain a PDF. Unzip to a temporary directory before searching (`python -m zipfile -e`, or a file manager);
- In a large PDF, `Ctrl+F` for the English term (such as `bInterval`, `Chirp`, `CBW`); the specifications have no Chinese;
- Where a knowledge-tree article’s “related nodes” already cite a specification chapter number, jump by that chapter number first.

## Honesty rule

- When the knowledge tree conflicts with the specification text, **the specification text wins**, and a correction is proposed at the matching knowledge-tree file;
- For an encoding detail that cannot be found, answer “not fixed by the specification / needs measurement”. Never invent a number.
