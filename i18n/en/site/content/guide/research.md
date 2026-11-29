---
title: "Research Path: Virtual USB · Drivers · Firmware"
description: "A reading and hands-on path for the research direction “virtual USB / driver development / firmware development”: four tracks, the must-read documents on each track, exercises you can do, and the matching usb-labs implementation."
topic: guide
level: 3
---

This path is for readers who already know the USB protocol core (stages 1–3 of the [learning path](page:guide/learning-paths)) and want to go deeper into **virtual USB, drivers, and firmware**. The four tracks can run in parallel. Each one gives “what to read first → what to do hands-on → which implementation to compare against”.

:::tip[One-sentence conclusion]
Only the Linux family (including Android and ARM boards) opens **device mode** to developers: ConfigFS / FunctionFS / Raw Gadget is the preferred platform for virtual-USB research; the Windows counterpart is UDE (UdeCx), and macOS/iOS have no public equivalent interface (see [cross-platform comparison](page:tech-doc/12-cross-platform-comparison.md)).
:::

```mermaid
flowchart LR
  A["Protocol core<br/>descriptors · enumeration · transfers"] --> B["Track A<br/>virtual USB device"]
  A --> C["Track B<br/>host-side drivers"]
  A --> D["Track C<br/>device firmware"]
  B --> E["Track D<br/>simulation and toolchain"]
  C --> E
  D --> E
  B -. "Gadget ↔ driver bring-up" .- C
  D -. "the same descriptor" .- B
```

## Track A · Virtual USB device (Linux first)

| Step | Read | Do |
|---|---|---|
| 1 | [Linux virtual USB: USB/IP, ConfigFS, FunctionFS, Raw Gadget](page:tech-doc/06-linux-virtual-usb.md) | Sort out which layer each of the four mechanisms “builds a device” in, and who writes the descriptors |
| 2 | [Practice: Linux USB Gadget (configfs) and usbip](page:60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) | Assemble an HID/ACM composite gadget with configfs; export the device to another host with usbip |
| 3 | [Linux USB stack](page:tech-doc/07-linux-usb-stack.md) · [ARM embedded USB](page:tech-doc/08-arm-embedded-usb.md) | Understand the UDC driver, `dr_mode` in the device tree, and role switching |
| 4 | [USB security and BadUSB](page:70-枝干-调试测试与安全/04-USB安全与BadUSB.md) | Understand the attack surface and the defenses that come with “it can impersonate any device” |

Matching implementation: [usbsim protocol simulator](page:labs/usbsim) (software-only virtual host ↔ virtual device, packet-level encode/decode and CRC computed for real).

## Track B · Host-side drivers

| Step | Read | Do |
|---|---|---|
| 1 | [Host-controller stack panorama](page:60-枝干-主机侧与实现/01-主机控制器栈全景.md) · [Operating-system USB support](page:60-枝干-主机侧与实现/02-操作系统USB支持.md) | Draw the call chain xHCI → hub driver → composite-device driver → class driver |
| 2 | [Windows USB driver development](page:60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) | Decide from the decision tree: is driverless WinUSB enough, and when to write KMDF |
| 3 | [libusb and user-space access](page:60-枝干-主机侧与实现/04-libusb与用户态访问.md) · [Practice: a libusb host program](page:60-枝干-主机侧与实现/06-实战-libusb主机程序.md) | Send and receive control/bulk transfers directly from user space |
| 4 | [macOS USB (IOKit / DriverKit)](page:tech-doc/09-macos-usb.md) · [Android USB](page:tech-doc/11-android-usb.md) · [iOS/iPadOS](page:tech-doc/10-ios-ipados-usb.md) | Carry Windows experience across: which layer the driver runs in, who signs it, who authorizes it |
| 5 | [Cross-platform USB stack similarities and differences](page:tech-doc/12-cross-platform-comparison.md) | Make your own comparison table of “how the same requirement is implemented on five platforms” |

Matching implementation: [USB DevStudio native host application](page:labs/devstudio) (Win32 + C++20: SetupDi / HidD / WinUSB / SCSI pass-through, four kinds of channel).

## Track C · Device firmware

| Step | Read | Do |
|---|---|---|
| 1 | [Device-side firmware stacks](page:60-枝干-主机侧与实现/03-设备端固件栈.md) | Compare TinyUSB with other open-source stacks; the IAD composite-device skeleton and ZLP semantics |
| 2 | [Practice: TinyUSB composite-device firmware](page:60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md) | Bring up HID + CDC on RP2040 / STM32 |
| 3 | [HID report descriptors and Item encoding](page:20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md) · [DFU firmware upgrade](page:20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) | Write a report descriptor by hand; design the bootloader partition and the jump |
| 4 | [USB PD in depth: state machines and the full message table](page:30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md) | Understand the PE_SNK state machine, then look at the TCPC driver skeleton |

Matching implementations: [Lab1 HID](page:labs/lab1-hid-composite) · [Lab2 CDC+DFU](page:labs/lab2-cdc-dfu) · [Lab3 MSC](page:labs/lab3-msc) · [Lab5 PD](page:labs/lab5-pd-charger).

## Track D · Simulation, capture, and the test toolchain

| Step | Read | Do |
|---|---|---|
| 1 | [Protocol analyzers and capture](page:70-枝干-调试测试与安全/01-协议分析仪与抓包.md) | Capture one complete enumeration with usbmon / USBPcap + Wireshark |
| 2 | [Enumeration-failure troubleshooting manual](page:70-枝干-调试测试与安全/02-枚举失败排查手册.md) | Reproduce “wrong descriptor length / STALL / timeout” with error injection |
| 3 | [Compliance-test practice](page:70-枝干-调试测试与安全/05-合规测试实操.md) | Turn the checklist into automated production-test steps |

Matching implementations: [usbtest production-test framework](page:labs/usbtest) · [capture teaching samples](page:labs/captures) · [usbsim](page:labs/usbsim).

## Specification sources

When research has to go back to the original text, look first at the [specification close-readings](page:tech-doc/README.md) (every fact marked with a chapter or table number) and the [specification index](page:reference/specs) (official download addresses). The authoritative sources for the platform-driver parts are the vendors’ official documents (Microsoft Learn, docs.kernel.org, developer.apple.com, source.android.com), not a standards-body specification.
