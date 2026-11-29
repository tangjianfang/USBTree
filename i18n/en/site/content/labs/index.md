---
title: Labs Overview
description: "A panorama of the usb-labs companion implementation repository: seven full-stack experiments (HID, CDC+DFU, MSC, UVC+UAC, PD, BLE dual-mode, dock) plus the simulator, the production-test framework, and the native host application, and the USBTree concepts they correspond to."
topic: labs
tableOfContents: false
---

[usb-labs](https://github.com/tangjianfang/usb-labs) is the companion implementation repository for USBTree: **USBTree explains “why / what”, and usb-labs explains “how”**. This section summarizes its experiments and tools one by one — what they demonstrate, how they are built, where the key code is, how to run them, and which knowledge-tree concepts they match.

:::note[Implementation snapshot]
The summaries are based on usb-labs commit [`c990292`](https://github.com/tangjianfang/usb-labs/tree/c99029204b73ce5b38f9feedf1997b143c766ca8) (2026-09-12). Source links in the pages are pinned to this commit, so line numbers do not drift with main.
:::

## Structure

```mermaid
flowchart TB
  subgraph labs["labs/lab1…7 · device side (DUT)"]
    fw["Firmware<br/>RP2040 · STM32F103 · STM32H743 · nRF52 · FUSB302/CH224"]
    plan["host/autotest.yaml<br/>production-test plan"]
  end
  subgraph tools["tools/ · host-side Python"]
    usbtest["usbtest<br/>YAML plan → backend → report JSON"]
  end
  subgraph sim["simulator/usbsim"]
    vsim["virtual host ↔ virtual bus ↔ virtual device<br/>CRC computed · state machine · error injection"]
  end
  subgraph apps["apps/ · native host application"]
    win["USB DevStudio (Win32 + C++20)"]
    mac["USBTestStudio (Swift + IOKit)"]
  end
  plan --> usbtest
  plan --> win
  usbtest -. "MSC backend wired end to end" .-> vsim
  usbtest -- "hidapi / pyusb / pyserial / bleak" --> os["operating-system USB stack"]
  win -- "SetupDi / HidD / WinUSB / SCSI pass-through / serial" --> os
  mac -- "IOKit / IOHIDManager" --> os
  os --> fw
  mes["MES production-line system"] -- "exit code 0/1 + report JSON (same fields on all three ends)" --- usbtest
```

The three ends (the Python reference implementation, Windows, and macOS) share one **frozen contract**: test-plan fields, report JSON fields, PD telemetry key names, and the MSC CDB layout — the same plan can be swapped among the three ends, and a report can go straight into an MES.

## Seven full-stack experiments

| Experiment | Protocol family | Platform / stack | Implementation depth | Matching knowledge tree |
|---|---|---|---|---|
| [Lab1 · HID composite device](page:labs/lab1-hid-composite) | HID | RP2040 · pico-sdk + TinyUSB | Complete firmware + host monitor | [HID](page:20-枝干-设备类协议/HID-人机接口设备) · [descriptors](page:10-树干-USB核心/07-描述符详解.md) |
| [Lab2 · CDC + DFU](page:labs/lab2-cdc-dfu) | CDC-ACM · DFU 1.1 | STM32F103 · TinyUSB | Complete firmware + serial tool | [virtual serial port ACM](page:20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md) · [DFU](page:20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) |
| [Lab3 · MSC mass storage](page:labs/lab3-msc) | MSC BOT · SCSI | RP2040 · TinyUSB | Complete firmware (Flash disk / SD card) | [MSC and BOT](page:20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| [Lab4 · UVC + UAC](page:labs/lab4-uvc-uac) | UVC 1.1 · UAC 1.0 | STM32H743 skeleton / Linux gadget | Teaching skeleton | [UVC](page:20-枝干-设备类协议/Video-UVC/00-UVC详解.md) · [UAC](page:20-枝干-设备类协议/Audio-UAC/00-UAC概述.md) |
| [Lab5 · USB PD power](page:labs/lab5-pd-charger) | Type-C · PD | FUSB302 TCPC / CH224 | PE_SNK skeleton + telemetry contract | [USB PD](page:30-枝干-接口与供电/04-USBPD协议.md) |
| [Lab6 · BLE dual-mode keyboard and mouse](page:labs/lab6-ble-hid-dongle) | HOGP · HID · ESB | nRF52 · nRF Connect SDK | Integration points and a skeleton | [HOGP](page:50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) |
| [Lab7 · Dock](page:labs/lab7-dock-altmode) | Alt Mode · USB4 · Hub | Solution level | Outline (an architecture map) | [Alt Mode](page:30-枝干-接口与供电/05-AlternateMode与E-marker.md) · [USB4](page:40-枝干-高速演进/02-USB4与雷电整合.md) |

## Toolchain

| Tool | What it is | Language | Status (as the repository states it, and as rechecked this time) |
|---|---|---|---|
| [usbsim](page:labs/usbsim) | A software-only USB/BLE/PD protocol simulator | Python | Self-tests all green (re-run and passed on Linux this time) |
| [usbtest](page:labs/usbtest) | A production-test framework driven by a YAML plan | Python | The plans of all 7 experiments are green under mock; 34 of 35 offline backend self-tests passed on Linux (1 GBK-decoding case depends on a Windows environment) |
| [USB DevStudio](page:labs/devstudio) | A Windows native host application / USB workstation | C++20 · Win32 | MSVC compile + offline self-tests on CI; the repository states “not run and verified on real hardware” |
| [Capture teaching samples](page:labs/captures) | 6 packet-by-packet annotations reconstructed from the specifications | Markdown + a Python check | The byte-check script was re-run this time: DATA 44 / TOKEN 14 all passed |

## Honest boundaries

The limits usb-labs states itself are restated here as written:

- The frame sequences in `captures/` and in each experiment’s `capture/` are **teaching samples reconstructed from the official specifications**, not captures of a real device; CRC is computed with the specification algorithm.
- The firmware of Lab4 (UVC/UAC), Lab5 (PD), and Lab6 (BLE) is a **teaching skeleton / integration point**. A production implementation should use an already-certified stack such as Linux TCPM or the Nordic NCS official samples; Lab7 only goes as far as an architecture map.
- Real-device acceptance and lab bring-up have not been run (no USB drive / serial fixture / Bluetooth adapter / USB sound card / dock), and the macOS end has not been compiled and verified.
