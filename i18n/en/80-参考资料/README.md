# Reference-Cache Index

> 📎 This directory is the **cached download of the official specification texts** the knowledge tree depends on, stored in directories by branch. Download date: 2026-09-05. On 2026-11-28 the current editions on usb.org / bluetooth.com / intel.com were rechecked in full and filled in (new entries are marked "added 2026-11" in each table).
> Legal note: USB-IF specifications are distributed under their Adopters Agreement, and Bluetooth specifications are distributed under the SIG license — the cache here is only for personal study and engineering reference. For commercial use or redistribution, read the license terms that accompany each specification.

## 1. usb-core/ — core specifications

| Local file | Specification | Official source | Knowledge-tree mapping |
|---|---|---|---|
| USB2.0-Specification.zip | USB 2.0 Specification (the 2025-06-03 revision; the zip contains the PDF) | [usb.org document library](https://www.usb.org/documents?search=USB+2.0) | all of [10-trunk](../10-树干-USB核心/01-概述与版本演进.md) |
| USB3.2-Specification-2018.zip | USB 3.2 Specification rev 1.0 (2018-09-12, including the historical merge of 3.0/3.1) | [usb.org](https://www.usb.org/sites/default/files/documents/usb_32_20180912.zip) | [High-speed evolution](../40-枝干-高速演进/01-USB3x与SuperSpeed.md), [Packet format and LTSSM](../40-枝干-高速演进/04-USB3x包格式与LTSSM.md) |
| USB4-Specification-v2-2025-11.zip | USB4 Specification Version 2.0 (2025-11) | [usb.org document library](https://www.usb.org/documents) | [USB4 in depth](../40-枝干-高速演进/05-USB4深入-路由隧道与配置.md) |
| USB-TypeC-Spec-2.5-2026.zip | USB Type-C Cable and Connector Release 2.5 (2026-03, **current latest**) | [usb.org](https://www.usb.org/sites/default/files/USB%20Type-C%202.5%20Release%20202603.zip) | [Type-C in detail](../30-枝干-接口与供电/02-USBType-C详解.md) |
| USB3.2-Rev1.1-2022-06.zip | USB 3.2 Specification **Revision 1.1** (2022-06, **current latest**, including the redline against R1.0; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/usb-32-revision-11-june-2022) | same as the USB 3.2 row |
| USB-PD-3.3-V1.0.zip | USB Power Delivery **Rev 3.3 Ver 1.0** (2026-10-16, **current latest**; contains the Reorganization Guide, the previous R3.2 V1.2 edition, and the redline; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/usb-power-delivery) | [PD protocol](../30-枝干-接口与供电/04-USBPD协议.md), [Timing-parameter tables §4](../90-附录/03-时序参数全表.md) |
| UCSI-3.2.zip | UCSI Revision 3.2 (2026-09, **current latest**, including ECNs; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/usb-type-cr-connector-system-software-interface-ucsi-specification) | same as the UCSI 3.1 row |
| BC-1.2.zip | Battery Charging v1.2 (including the 2012-03-15 errata; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/battery-charging-v12-spec-and-adopters-agreement) | [BC1.2 and proprietary fast charge](../30-枝干-接口与供电/03-BC1.2与专有快充.md) |
| eUSB2-PHY-Supplement-1.2.zip | eUSB2 physical-layer supplement Rev 1.2 (added 2026-11) | [usb.org document library](https://www.usb.org/document-library/embedded-usb2-eusb2-physical-layer-supplement-usb-revision-20-specification-rev-12) | 10-trunk physical layer |
| USB-Authentication-1.0-2019.zip | USB Type-C Authentication 1.0 (ECN/errata through 2019-01-07; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/usb-authentication-specification-rev-10-ecn-and-errata-through-january-7-2019) | 70-branch security |
| USB-TypeC-Spec-R2.0.pdf | Type-C Release 2.0 (2019-08, a readable single PDF, historical reference) | [usb.org](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf) | same as above |
| UCSI-3.1.zip | USB Type-C Connector System Software Interface (UCSI) 3.1 | [usb.org](https://www.usb.org/sites/default/files/USB%20Type-C%20Connector%20System%20Software%20Interface%20UCSI%20Revision_3.1.zip) | [PD in depth](../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md) (the OS-side interface) |
| USB-PD-3.2-V1.2.zip | **USB Power Delivery Specification Rev 3.2 Ver 1.2** (public package `USB_PD_R3.2_V1.2_2.zip`, containing the historical R3.2 V1.1/R2.0 editions and the accompanying PDUSB specification — **EP-1 material unlocked**. The document library has a newer package as well; when changing editions, edit `tools/spec_fetch.sh` and recheck 30/08) | [usb.org direct link](https://www.usb.org/sites/default/files/USB_PD_R3.2_V1.2_2.zip) · [document library](https://www.usb.org/document-library/usb-power-delivery) | [PD in depth](../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md), [PD message tables](../30-枝干-接口与供电/08-USBPD消息全表.md) |
| USB2-Electrical-Compliance-v1.08.pdf | USB2 electrical compliance test specification v1.08 (2026-04) | [usb.org](https://www.usb.org/sites/default/files/USB2%20Electrical%20Compliance%20Specification%20v1.08.pdf) | [Hands-on compliance testing](../70-枝干-调试测试与安全/05-合规测试实操.md) |

## 2. device-classes/ — device-class specifications

| Local file | Specification | Official source | Knowledge-tree mapping |
|---|---|---|---|
| HID-1.11.pdf | Device Class Definition for HID 1.11 | [usb.org](https://www.usb.org/sites/default/files/hid1_11.pdf) | [HID subtree](../20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md) |
| HID-UsageTables-1.3.pdf | HID Usage Tables 1.3 | [usb.org](https://www.usb.org/sites/default/files/hut1_3_0.pdf) | [Usage system](../20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md) (note: from v1.4/1.5 the official site publishes only docx; get the latest from the [document library](https://www.usb.org/documents?search=usage+tables) as needed) |
| HID-UsageTables-1.7.pdf | HID Usage Tables **1.7** (**current latest**; adds the 0x11 SoC page and others; added 2026-11) | [usb.org document library](https://www.usb.org/document-library/hid-usage-tables-17) | [HID specification-level appendix](../20-枝干-设备类协议/HID-人机接口设备/12-HID规范级附录.md) |
| HID-PowerDevices-1.1.pdf / HID-PID-1.01.pdf | HID Power Devices usage table 1.1 / PID 1.01 (added 2026-11) | [usb.org](https://usb.org/sites/default/files/pdcv11.pdf) · [PID](https://www.usb.org/sites/default/files/pid1_01_0.pdf) | HID subtree |
| CDC-NCM-1.1.zip / CDC-NCM-1.0.zip / CDC-EEM-1.0.pdf / CDC-MBIM-1.0-Errata1.zip / CDC-1.2-WMC-1.1-Errata-2013.zip | NCM 1.1 (2026-02-05, including Errata 1), NCM 1.0, EEM 1.0, MBIM 1.0 Errata-1, CDC 1.2 errata package (added 2026-11) | [usb.org NCM 1.1](https://www.usb.org/document-library/usb-communications-class-subclass-specifications-network-control-model-devices-v11) | [CDC network subclasses](../20-枝干-设备类协议/CDC-通信设备类/02-网络子类ECM-NCM-RNDIS.md) |
| MSC-Overview-1.4.pdf / MSC-Bootability-1.0.pdf | MSC specification overview 1.4, MSC bootability 1.0 (added 2026-11) | [usb.org](https://www.usb.org/document-library/mass-storage-class-specification-overview-14) | MSC subtree |
| UAC-2.0-Errata-2026-09.pdf / UAC-3.0.zip / UAC-4.0-current.zip / MIDI-2.0.pdf | UAC 2.0 including errata/ECN through **2026-09-14** (the currently recommended reading edition), UAC 3.0, the current UAC 4.0 package, USB MIDI 2.0 (added 2026-11) | [usb.org document library](https://www.usb.org/document-library/usb-device-class-definition-audio-devices-release-20-errata-and-ecn-through) | [UAC subtree](../20-枝干-设备类协议/Audio-UAC/02-UAC2与UAC3.md) |
| Printer-1.1.pdf / IPP-USB-1.0.zip / MTP-1.1.zip / StillImage-1.0.zip / ICCD-1.0.pdf / I3C-1.1.pdf | Printer class 1.1, IPP over USB 1.0, MTP 1.1, still image 1.0, ICCD 1.0, I3C class 1.1 (added 2026-11) | [usb.org document library](https://www.usb.org/documents) | other device-class subtree |
| CDC-1.2.zip | Class Definitions for Communication Devices 1.2 (including sub-specifications such as PSTN/WMC) | [usb.org](https://www.usb.org/sites/default/files/CDC1.2_WMC1.1_012011_0.zip) | [CDC branch](../20-枝干-设备类协议/CDC-通信设备类/00-CDC概述.md) |
| MSC-BOT-1.0.pdf | MSC Bulk-Only Transport 1.0 | [usb.org](https://www.usb.org/sites/default/files/usbmassbulk_10.pdf) | [BOT](../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| MSC-UFI-1.0.pdf | MSC UFI 1.0 (floppy command subset) | [usb.org](https://www.usb.org/sites/default/files/usbmass-ufi10.pdf) | [SCSI and UFI](../20-枝干-设备类协议/MSC-大容量存储/01-SCSI命令与UFI.md) |
| UASP-1.0.zip | USB Attached SCSI Protocol (UASP) 1.0 | [usb.org](https://www.usb.org/document-library/usb-attached-scsi-protocol-uasp-v10-and-adopters-agreement) | same as above (the UAS section) |
| UAC-1.0.pdf / -Formats.pdf / -Terminals.pdf | USB Audio Class 1.0 + data formats + terminal types, the set of three | [usb.org](https://www.usb.org/sites/default/files/audio10.pdf) | [UAC1.0 in detail](../20-枝干-设备类协议/Audio-UAC/01-UAC1.0详解.md) |
| UAC-2.0-final.zip | USB Audio Class 2.0 original release package | [usb.org](https://www.usb.org/document-library/audio-devices-rev-20-and-adopters-agreement) | [UAC2 and UAC3](../20-枝干-设备类协议/Audio-UAC/02-UAC2与UAC3.md) |
| UAC-2.0-Errata-2025.pdf | UAC 2.0 including errata and ECNs (through 2025-04-02, **recommended reading edition**) | [usb.org document library](https://www.usb.org/documents?search=audio) | same as above |
| UAC-4.0.zip | USB Audio Class Release 4.0 (2025, including ECNs through 2025-10-31) | [usb.org](https://www.usb.org/document-library/usb-audio-devices-release-40-and-adopters-agreement) | same as above (4.0 is the latest generation; this library does not yet give it a chapter of its own) |
| UVC-1.5.zip | USB Video Class 1.5 (including payload/protocol/electronic supplement documents) | [usb.org](https://www.usb.org/sites/default/files/USB_Video_Class_1_5.zip) | [UVC in detail](../20-枝干-设备类协议/Video-UVC/00-UVC详解.md) |
| DFU-1.1.pdf | Device Firmware Upgrade 1.1 | [usb.org](https://www.usb.org/sites/default/files/DFU_1.1.pdf) | [DFU](../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) |
| CCID-1.1.pdf | ICCD/CCID smart-card class 1.1 | [usb.org](https://www.usb.org/sites/default/files/DWG_Smart-Card_CCID_Rev110.pdf) | [CCID](../20-枝干-设备类协议/其他设备类/02-CCID智能卡.md) |
| USBTMC-USB488-1.0.zip | USB Test & Measurement Class 1.0 (including the USB488 subclass) | [usb.org](https://www.usb.org/document-library/test-measurement-class-specification) | [USBTMC](../20-枝干-设备类协议/其他设备类/08-USBTMC测试测量类.md) |
| Billboard-1.2.2.zip | USB Billboard Device Class 1.2.2 | [usb.org](https://www.usb.org/document-library/billboard-device-class-spec-revision-122-and-adopters-agreement) | [Long-tail device classes](../20-枝干-设备类协议/其他设备类/09-长尾设备类-AV-Billboard-Healthcare-I3C.md) |
| AV-1.0.zip | USB Audio/Video Devices 1.0 (AVFunction/AVFormat1–3) | [usb.org direct link](https://www.usb.org/sites/default/files/USB_AV_Specification_Rev_1.0.zip) | [AV device class in detail](../20-枝干-设备类协议/其他设备类/10-AV设备类详解.md) |
| AV-BDP-1.0.pdf | USB AV Basic Device Profile 1.0 | [usb.org direct link](https://www.usb.org/sites/default/files/AV_BDP_v1.0.pdf) | same as above |
| PHDC-1.0.zip | Personal Healthcare Devices 1.0 (including errata) | [usb.org direct link](https://www.usb.org/sites/default/files/Personal_Healthcare_1.zip) | [PHDC healthcare class](../20-枝干-设备类协议/其他设备类/11-PHDC健康医疗类.md) |
| *Note* | Some zips in the table above ship a `*.txt` (text extracted with pdftotext, for grep) | — | — |

## 3. bluetooth/ — Bluetooth SIG specifications

| Local file | Specification | Official source | Knowledge-tree mapping |
|---|---|---|---|
| Bluetooth-Core-6.0.pdf | Bluetooth Core Specification 6.0 (2024, all 6 volumes) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/core-specification-6-0/) | all of the [BLE subtree](../50-枝干-无线关联/BLE-低功耗蓝牙/00-BLE概述.md) |
| Bluetooth-Core-6.0-Errata-List.pdf | Core 6.0 errata list | **MANUAL**: DocMan `doc_id=588930` now redirects to the [Bluetooth.org login page](https://www.bluetooth.com/specifications/specs/core-specification-6-0/). After logging in, download it and save it under that filename (it must be `%PDF`) | same as above |
| HOGP-1.0.pdf | HID over GATT Profile (HOGP) 1.0 | [bluetooth.com](https://www.bluetooth.com/specifications/specs/hid-over-gatt-profile-1-0/) | [HOGP](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) |
| HID-Service-1.1.pdf | HID Service (GATT) 1.1 | [bluetooth.com](https://www.bluetooth.com/specifications/specs/hid-service-specification/) | same as above |
| Bluetooth-HID-Profile-1.1.1.pdf | Human Interface Device Profile 1.1.1 (classic Bluetooth HID) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/human-interface-device-profile-1-1-1/) | [Classic Bluetooth profiles in detail](../50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md) |
| A2DP-1.4.1.pdf | Advanced Audio Distribution Profile 1.4.1 (2025-06-30; a 2026-11 recheck still requires a browser download) | **MANUAL**: download in a browser from the [bluetooth.com specification page](https://www.bluetooth.com/specifications/specs/a2dp-1-4-1/) and save it under that filename | [A2DP codecs and AVDTP parameters](../50-枝干-无线关联/BLE-低功耗蓝牙/15-A2DP编解码与AVDTP参数.md) |
| AVDTP-1.3.pdf | A/V Distribution Transport Protocol 1.3 (Table 8.6 signaling codes / §8.21 codec capability) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/a-v-distribution-transport-protocol-1-3/) · DocMan `doc_id=260860` | same as above |
| AVRCP-1.6.3.pdf | A/V Remote Control Profile 1.6.3 (absolute volume / browsing) | **MANUAL (from 2026-11)**: files.bluetooth.com now returns an HTML download page rather than a PDF. Download it in a browser from the [bluetooth.com specification page](https://www.bluetooth.com/specifications/specs/a-v-remote-control-profile1-6-3/) | [Classic profiles in detail · AVRCP](../50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md) |
| HFP-1.10.pdf | Hands-Free Profile 1.10 (current latest, AT commands / eSCO) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/hands-free-profile-1-10/) | [Classic profiles in detail · HFP](../50-枝干-无线关联/BLE-低功耗蓝牙/11-经典蓝牙Profile详解.md) |
| Bluetooth-Core-7.0.pdf | Bluetooth Core Specification **7.0** (published on bluetooth.com on 2026-11-03, **current latest**; LLCP adds 0x3D–0x4A; added 2026-11) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/core-specification-7-0/) | BLE subtree (the body still uses 6.0 as the citation baseline, and differences are marked item by item) |
| HOGP-latest.pdf | HID over GATT Profile **1.1** (adopted 2025-08-05, adds HID ISO; added 2026-11) | [bluetooth.com](https://www.bluetooth.com/specifications/specs/hid-over-gatt-profile/) | [HOGP](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) |
| BAS-latest.pdf / DIS-latest.pdf | Battery Service 1.1 (2022-12-20) / Device Information Service 1.2 (added 2026-11) | [BAS](https://www.bluetooth.com/specifications/specs/battery-service/) · [DIS](https://www.bluetooth.com/specifications/specs/device-information-service/) | services required by HOGP |
| Assigned_Numbers.pdf | Bluetooth Assigned Numbers (the authoritative source of numbers such as UUID/AD Type/company ID; added 2026-11) | [bluetooth.com](https://www.bluetooth.com/specifications/assigned-numbers/) | [Standard UUID tables](../50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md) |
| GATT_Specification_Supplement.pdf | GATT Specification Supplement (the current GSS; the body does not contain UUID numbers, which are in Assigned Numbers) | [Azure blob direct link](https://btprodspecificationrefs.blob.core.windows.net/gatt-specification-supplement/GATT_Specification_Supplement.pdf) | [Standard UUID tables](../50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md), [ATT and GATT](../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) |
| *Note* | A new `files.bluetooth.com` link needs a nonce direct link taken from an intermediate page (see [docs/lessons.md](../docs/lessons.md) L7). `tools/spec_fetch.sh` accepts only a file header of `%PDF` or `PK`. An HTML login page is judged a failure and deleted. An entry marked `MANUAL:` does not create a directory; save it by hand at the path in the log | — | — |

## 4. Specifications that could not be downloaded directly (gated/paid), and official online substitutes

USB PD 3.2 already has a public direct link. See `USB-PD-3.2-V1.2.zip` in section 1 and `bash tools/spec_fetch.sh`. Message numbers are also cross-checked against [Linux kernel pd.h](https://github.com/torvalds/linux/blob/master/include/linux/usb/pd.h).

| Specification | Status | How to obtain it |
|---|---|---|
| xHCI 1.2 / EHCI 1.0 | **Erratum: Intel's official site offers a free public download**. It is not member-only. Cached as `host-controllers/xHCI-1.2.pdf` (Revision 1.2, 2019-05) and `host-controllers/EHCI-1.0.pdf` | [xHCI 1.2](https://www.intel.com/content/dam/www/public/us/en/documents/technical-specifications/extensible-host-controler-interface-usb-xhci.pdf) · [EHCI 1.0](https://www.intel.com/content/dam/www/public/us/en/documents/technical-specifications/ehci-specification-for-usb.pdf) |
| PTP (ISO 15740) | An ISO paid standard | The free approximation is PTP-IP, that is [CIPA DC-005-2005](https://www.cipa.jp/std/documents/download_e.html?CIPA_DC-005-2005) (on the [CIPA standards list](https://www.cipa.jp/e/std/std-sec.html), click the title to download; the old direct link `DC-009_E.pdf` is already 404, and DC-009 is the DCF camera file rule, not PTP-IP). White-paper direct link: [CIPA DC-005 White Paper](https://www.cipa.jp/std/documents/e/CIPA_DC-005_Whitepaper_ENG.pdf). See also [Microsoft MTP documentation](https://learn.microsoft.com/windows/win32/wmdm/) |
| HID over I2C | A Microsoft specification, in online-document form | [HID over I2C Guide](https://learn.microsoft.com/windows-hardware/drivers/hid/hid-over-i2c-guide) |
| Microsoft OS 2.0 Descriptors | Online-document form | [Microsoft OS descriptors](https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-os-2-0-descriptors-specification) |
| WinUSB / UDE / MS OS 1.0 descriptors | Microsoft online documentation | [WinUSB access](https://learn.microsoft.com/windows-hardware/drivers/usbcon/using-winusb-api-to-communicate-with-a-usb-device) · [UDE virtual USB](https://learn.microsoft.com/windows-hardware/drivers/usbcon/developing-windows-drivers-for-emulated-usb-host-controllers-and-devices) · [MS OS 1.0](https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-defined-usb-descriptors) |
| Linux Gadget ConfigFS / FunctionFS / Raw Gadget / USB/IP | kernel.org online documentation (a reference for implementing a virtual USB device) | [gadget_configfs](https://docs.kernel.org/usb/gadget_configfs.html) · [functionfs](https://docs.kernel.org/usb/functionfs.html) · [raw-gadget](https://docs.kernel.org/usb/raw-gadget.html) · [usbip_protocol](https://docs.kernel.org/usb/usbip_protocol.html) |
| WebUSB | A WICG draft (online) | [webusb spec](https://wicg.github.io/webusb/) |
| Wireless USB / MA-USB (historical) | Downloadable from the document library, but of limited significance | [document-library search](https://www.usb.org/documents?search=wireless+usb); this library's explanation is in [Wireless USB history](../50-枝干-无线关联/99-WirelessUSB与MA-USB历史.md) |

Billboard, AV-1.0, AV-BDP, and PHDC are all cached. Direct links are in section 2 and `bash tools/spec_fetch.sh`. The class-code master table is at [defined-class-codes](https://www.usb.org/defined-class-codes).

## 5. Official tools and code bases (online resources)

| Tool | Use | Link |
|---|---|---|
| Wireshark + USBPcap | USB software-layer capture | [wireshark.org](https://www.wireshark.org/) / [USBPcap](https://desowin.org/usbpcap/) |
| TinyUSB | Cross-platform device/host firmware stack | [github.com/hathach/tinyusb](https://github.com/hathach/tinyusb) |
| libusb 1.0 | Cross-platform user-space USB access | [libusb.info](https://libusb.info/) |
| usbipd-win | USB/IP service on the Windows side | [github.com/dorssel/usbipd-win](https://github.com/dorssel/usbipd-win) |
| dfu-util | DFU upgrade tool | [dfu-util.sourceforge.net](https://dfu-util.sourceforge.net/) |
| USBTreeView | Windows descriptor-tree viewer | [uwe-sieber.de](https://www.uwe-sieber.de/usbtreeview_e.html) |
| USBHSET / USBCV | USB-IF Hub/Chapter 9 test tools | search the [usb.org document library](https://www.usb.org/documents?search=HSET) |
| USB-IF defined class-code table | Official Class/SubClass/Protocol codes | [defined-class-codes](https://www.usb.org/defined-class-codes) |
| Bluetooth GATT specification catalog | All GATT Service/Characteristic UUIDs | [bluetooth.com specifications](https://www.bluetooth.com/specifications/specs/) |

## 6. How to update the cache

```bash
# Rebuild every directly linked cache entry from the tools/spec_fetch.sh list (fake PDFs/ZIPs are rejected and deleted)
bash tools/spec_fetch.sh
# Fetch only one, for example USB4
bash tools/spec_fetch.sh USB4
```

Note: usb.org direct-link names change with the version (for example USB 2.0 changed from `usb2.0.pdf` to `usb_20_YYYYMMDD.zip`). When a link fails, the [document library](https://www.usb.org/documents) page is authoritative. The Bluetooth specification direct-link format is `bluetooth.org/DocMan/handlers/DownloadDoc.ashx?doc_id=NNNNN`, which can be obtained from each specification's landing page.
