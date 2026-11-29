---
title: "USB AI Accelerators and AI Peripherals"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/06-USB-AI加速器与AI外设.md
---
# USB AI Accelerators and AI Peripherals

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part B · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Related: [DFU firmware update](../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) · [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)

"Plug in a stick and it runs AI" is the biggest selling point of a USB inference accelerator. This article uses official material and open-source driver source to see what this kind of device actually looks like on USB, how to choose one, and where the pitfalls are.

<!-- overview -->
**Structure of this article at a glance (mind map)**

```mermaid
mindmap
  root(("USB AI<br/>accelerators and AI peripherals"))
    Google Coral<br/>USB Accelerator
    Intel Neural Compute<br/>Stick 2: discontinued
    Hailo: the main form is<br/>PCIe, not USB
    AI cameras and other AI peripherals
    Selection checklist
```

## 1. Google Coral USB Accelerator

**[Fact]** Official technical parameters ([product page](https://gweb-coral-full.uc.r.appspot.com/products/accelerator/), [getting-started document](https://gweb-coral-full.uc.r.appspot.com/docs/accelerator/get-started/)):

| Item | Vendor's stated figure |
|---|---|
| Accelerator | Google Edge TPU coprocessor, 4 TOPS (int8), 2 TOPS/W (0.5 W per TOPS) |
| Interface | USB 3.0 Type-C (data and power); compatible with USB 2.0, but inference is slower |
| Host systems | Debian-family Linux (including Raspberry Pi), macOS, Windows 10 |
| Models | A TensorFlow Lite model runs after it is compiled by the Edge TPU Compiler |
| Operating frequency | The standard runtime `libedgetpu1-std` runs at a reduced frequency; `libedgetpu1-max` runs at full frequency, faster but higher power, and the vendor warns that the metal case can burn |

> Note: as of this writing (2026-11), the `coral.ai` home page has changed to introduce the new Coral platform (a RISC-V NPU architecture). The USB Accelerator's product page and documentation are still reachable at the addresses above.

**[Fact] What it actually does on USB — it enumerates twice.** The open-source runtime's [USB driver in libedgetpu](https://github.com/google-coral/libedgetpu/blob/master/driver/usb/usb_driver.cc) defines two sets of IDs: DFU mode `1A6E:089A`, application mode `18D1:9302`. When the device is opened, if it is in DFU mode the runtime first does a DFU download with a built-in or specified firmware image; if it is already in application mode it can send DFU Detach. That is, **after power-on the device first appears as a DFU device, and after the host-side runtime downloads firmware it re-enumerates with another VID:PID.**

**[Experience]** Several practical points follow:

- **udev rules, VM USB passthrough, and container device mappings must cover both sets of IDs.** If you allow only `18D1:9302`, the device stays in DFU mode forever; if you allow only `1A6E:089A`, the VM "loses" the device after the firmware download and re-enumeration.
- Seeing "the device disconnects and appears again with a new ID" in Wireshark is the normal flow, not a drop.
- When an Agent automates the test, write "wait for re-enumeration" into the flow, and set the timeout long (in the source the retry interval is 1 s, and it retries at most 25 times after reset).

**[Calculation] Power budget.** By the vendor's stated figure, 4 TOPS × 0.5 W/TOPS = 2 W (this is the inference core estimated from the vendor's efficiency ratio, not a measurement of the whole device). Compare that with the default port power in the USB specification: a USB 2.0 high-power port is 500 mA × 5 V = 2.5 W (USB 2.0 §7.2.1), and USB 3.x is 900 mA × 5 V = 4.5 W. **[Experience]** Running at full frequency on a USB 2.0 port or an unpowered hub leaves very little margin. When a board such as a Raspberry Pi has a camera and an accelerator stick attached at the same time, prefer a powered hub or a Type-C power port.

## 2. Intel Neural Compute Stick 2: discontinued

**[Fact]** Intel has discontinued the NCS2 ([discontinuance notice](https://www.intel.com/content/www/us/en/support/articles/000093181/boards-and-kits.html), [PCN 118636](https://www.intel.com/content/www/us/en/content-details/807455/intel-r-neural-compute-stick-2-pcn-118636-01-product-discontinuance-product-end-of-life-reason-for-revision-updates-on-recommended-replacement-product.html)):

| Milestone | Date |
|---|---|
| Last order | 2022-02-28 |
| Last shipment | 2022-06-30 |
| End of technical support | 2023-06-30 |
| End of warranty | 2024-06-30 |
| Software | OpenVINO support through 2022.3; after that, maintenance only on the 2022.3.x LTS line |

**[Opinion]** Do not choose the NCS2 for a new project. If you still have devices in stock and want to keep using them, pin OpenVINO 2022.3.x LTS and do not follow the mainline upgrades. Many tutorials on the web still treat the NCS2 as "the beginner's first choice." That is typical outdated information, and it is also the outdated advice an AI assistant is likely to give.

## 3. Hailo: the main form is PCIe, not USB

**[Fact]** Hailo's official accelerator product page ([AI Accelerators](https://hailo.ai/products/ai-accelerators/)) lists these forms: Hailo-8 M.2 (26 TOPS), Hailo-8L M.2 (13 TOPS), Hailo-8R mPCIe (13 TOPS), Hailo-8 Century PCIe card (up to 208 TOPS), Hailo-10H M.2 (generative AI). The official page does not list a USB form. The official Raspberry Pi AI Kit / AI HAT+ likewise connects the Hailo chip over PCIe ([Raspberry Pi documentation](https://www.raspberrypi.com/documentation/accessories/ai-kit.html)).

**[Opinion]** This reflects a trend: once compute reaches the tens of TOPS, the bandwidth and latency of USB 2.0/3.x, and port power, start to become the bottleneck, and vendors lean toward M.2/PCIe. To use this kind of module on a host that has only USB ports, you go through the PCIe tunnel of USB4/Thunderbolt (see [article 08](08-USB4雷电外接GPU与AI设备供电.md)), rather than looking for a "USB version."

## 4. AI cameras and other AI peripherals

**[Fact]** The UVC specification provides an Extension Unit (XU), which lets a vendor define private controls inside the standard video-control interface (see [UVC in detail](../20-枝干-设备类协议/Video-UVC/00-UVC详解.md)). When a larger data channel is needed, a composite device can carry an additional vendor-defined interface (see [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)).

**[Opinion]** A smart camera with an onboard NPU generally has three ways to hand the "inference result" to the host:

| Method | Advantage | Disadvantage |
|---|---|---|
| Overlay on the video stream (the result is drawn on the picture) | Zero driver on the host | The host does not get structured data |
| UVC XU control + a standard video stream | Driverless video; structured metadata travels on control transfers | Control-transfer bandwidth is small, and polling is required |
| Composite device: UVC + a vendor bulk interface/CDC | Metadata bandwidth is large, and it can push | The host needs dedicated software; on Windows you configure WinUSB/MS OS descriptors |

## 5. Selection checklist

- [ ] Is the vendor still shipping and maintaining it? When was the last runtime/SDK release? (the NCS2 lesson)
- [ ] Does the device enumerate more than once (DFU → application)? Do passthrough and permission rules cover every ID? (the Coral lesson)
- [ ] Does the stated performance require USB 3.x? Are the host port and the cable actually USB 3.x?
- [ ] Is port power enough? What is the worst-case (full frequency) power? Is a powered hub required?
- [ ] Are the host system and the Python/framework versions on the official support list? (the Coral getting-started document states Python 3.6–3.9)
- [ ] How do inference results come back? Is a dedicated driver required?

## Related nodes

- [Feeding models with UVC and UAC: bandwidth and latency calculations](07-UVC与UAC喂给模型-带宽与延迟计算.md) · [USB4/Thunderbolt external GPUs and powering AI devices](08-USB4雷电外接GPU与AI设备供电.md)
- [Power management, suspend, and resume](../10-树干-USB核心/10-电源管理与挂起唤醒.md) · [Lessons and pitfalls](12-经验与坑.md)
