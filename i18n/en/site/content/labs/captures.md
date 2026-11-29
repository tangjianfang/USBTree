---
title: Capture Teaching Samples
description: "Six packet-by-packet annotations reconstructed from the official specifications: full-speed enumeration, the three stages of a control transfer, interrupt IN polling, a BOT sector read, an isochronous stream and feedback, and PD negotiation. CRC is computed for real and rechecked automatically by a script; three ways to obtain a real capture are attached."
level: 2
---

:::caution[Read this first]
Directory [captures/](labtree:captures) · usb-labs @ `c990292`. These frame sequences are **teaching samples reconstructed from the official specifications, not captures of a real device**. They answer “what the specification’s bytes should look like”. They cannot replace the timing jitter, retries, bit stuffing, and device quirks of a real trace. Content bytes such as device identity (VID/PID, strings), sampled data, and frame numbers are all marked as “illustrative values”.
:::

## The six samples

| Sample | What to look at | Matching concept |
|---|---|---|
| [00 · full-speed enumeration, packet by packet](labsrc:captures/00-全速枚举逐包标注.md) | Reset → GET_DESCRIPTOR(8) → SET_ADDRESS → the full descriptors → configuration | [Enumeration flow and standard requests](page:10-树干-USB核心/08-枚举流程与标准请求.md) |
| [01 · the three stages of a control transfer](labsrc:captures/01-控制传输三阶段.md) | SETUP / DATA / STATUS and the DATA0/DATA1 rule | [Packet format and transactions](page:10-树干-USB核心/05-包格式与事务.md) |
| [02 · interrupt IN polling](labsrc:captures/02-中断IN轮询.md) | An HID mouse report and the NAK cadence | [The four transfer types](page:10-树干-USB核心/06-四种传输类型.md) · [mouse in detail](page:20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md) |
| [03 · a bulk BOT sector read](labsrc:captures/03-批量BOT读扇区.md) | CBW → DATA 512 → CSW, and the error cases | [MSC and BOT](page:20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| [04 · an isochronous stream and feedback](labsrc:captures/04-同步流与反馈.md) | The feedback endpoint of UAC asynchronous playback | [UAC 1.0 in detail](page:20-枝干-设备类协议/Audio-UAC/01-UAC1.0详解.md) |
| [05 · a PD negotiation sequence](labsrc:captures/05-PD协商序列.md) | Source_Capabilities → Request → Accept → PS_RDY, annotated at message level | [USB PD protocol](page:30-枝干-接口与供电/04-USBPD协议.md) |

## How the bytes are guaranteed correct

- Structural fields (PID, requests, descriptors, CBW/CSW, Sense, PD Header/PDO/RDO) take values strictly from the specification;
- CRC5 / CRC16 are computed for real by [tools/_usbcalc.py](labsrc:tools/_usbcalc.py) per USB 2.0 §8.3.5 (the script embeds a double assertion of the specification residues `01100B` / `1000000000001101B` and the CRC-16/USB catalog check value `0xB4C8`);
- [tools/_verify_captures.py](labsrc:tools/_verify_captures.py) automatically rechecks every packet byte in each md. **Result of this re-run: DATA 44 passed / 0 failed (3 ellipses skipped), TOKEN 14 passed / 0 failed.**

```bash
python tools/_verify_captures.py
```

## Where a real capture comes from

From low cost to high (details in [captures/README](labsrc:captures/README.md)):

1. **Download one that already exists**: USB pcaps on Wireshark’s official SampleCaptures page, and demo files from analyzer vendors;
2. **Capture in software**: Linux `usbmon` ([usbmon_howto.md](labsrc:tools/usbmon_howto.md)), Windows USBPcap, together with the [Wireshark filter quick reference](labsrc:tools/wireshark_filters.md);
3. **A hardware analyzer**: required when you need the electrical layer, exact timing, and bit stuffing. The counterpart in the knowledge tree: [protocol analyzers and capture](page:70-枝干-调试测试与安全/01-协议分析仪与抓包.md).
