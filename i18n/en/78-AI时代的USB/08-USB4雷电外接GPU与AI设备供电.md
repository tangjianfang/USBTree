---
title: "USB4/Thunderbolt External GPUs and Powering AI Devices"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/08-USB4雷电外接GPU与AI设备供电.md
---
# USB4/Thunderbolt External GPUs and Powering AI Devices

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part B · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [USB4 and Thunderbolt brought together](../40-枝干-高速演进/02-USB4与雷电整合.md) · [The USB PD protocol](../30-枝干-接口与供电/04-USBPD协议.md)

A laptop connected to an external graphics enclosure to run a local large model, and one Type-C cable delivering more than 100 watts to an edge AI box — both rest on the PCIe tunnel of USB4/Thunderbolt and on USB PD. This article answers only two questions that can be quantified: **how wide the link is**, and **whether the power is enough**.

<!-- overview -->
**Structure of this article at a glance (mind map)**

```mermaid
mindmap
  root(("USB4/Thunderbolt external<br/>GPUs and powering AI devices"))
    An external GPU<br/>travels a PCIe tunnel
    Link width vs a desktop slot
    USB PD powering an AI<br/>edge device
    AI PC: the official requirements<br/>of a Copilot+ PC
    Security: a PCIe<br/>tunnel = a DMA path
```

## 1. An external GPU travels a PCIe tunnel

**[Fact]** USB4 carries USB3, DisplayPort, and PCIe on the same link by tunneling (see [USB4 in depth: routing, tunnels, and configuration](../40-枝干-高速演进/05-USB4深入-路由隧道与配置.md)). An external GPU enclosure (eGPU/eGFX) uses the PCIe tunnel.

**[Fact]** Intel's official Thunderbolt material ([Thunderbolt 5 Technology Brief](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2023-09/thunderbolt-5-technology-brief.pdf), [Thunderbolt overview page](https://www.intel.com/content/www/us/en/architecture-and-technology/thunderbolt/overview.html)) gives these minimum requirements on the computer side:

| Item | Thunderbolt 5 | Thunderbolt 4 | USB4 (as stated in Intel's comparison table) |
|---|---|---|---|
| Link rate | 80 Gbps bidirectional; Bandwidth Boost transmit up to 120 Gbps (receive 40 Gbps) | 40 Gbps | 20 Gbps |
| PCIe data | **64 Gbps** | **32 Gbps** | No minimum requirement listed |
| Charging on a computer port | At least one port must support 140 W, optionally up to 240 W | Must be 100 W, optionally up to 140 W | — |
| DMA protection | Must support DMA protection based on Intel VT-d | Must | — |
| Specification | Must conform to the USB4 specification | Must | — |

**[Fact]** Bandwidth Boost is based on the asymmetric mode in the USB4 Version 2.0 specification (the same technology brief). The USB4 v2.0 specification is available in the [USB-IF document library](https://www.usb.org/document-library/usb4r-specification-v20). The PCIe configuration of the Intel JHL9580 Thunderbolt 5 controller is x4 Gen 4 ([Intel product specifications](https://www.intel.com/content/www/us/en/products/sku/225921/intel-jhl9580-thunderbolt-5-controller/specifications.html)).

**[Opinion]** A "USB4 port" does not mean "it can take a graphics card": in Intel's comparison table the USB4 column has no PCIe minimum, while Thunderbolt 4/5 have a hard requirement on PCIe. When buying a laptop, look for whether the vendor explicitly marks PCIe-tunnel support or Thunderbolt certification.

## 2. Link width vs a desktop slot

From PCIe 3.0 on, the encoding is 128b/130b. Effective rate per lane = transfer rate × 128/130.

| Link | Formula | Effective bandwidth (one direction) |
|---|---|---|
| PCIe 3.0 ×4 (≈ the 32 Gbps PCIe of Thunderbolt 4) | 8 GT/s × 4 × 128/130 | 31.5 Gbit/s ≈ 3.94 GB/s |
| PCIe 4.0 ×4 (≈ the 64 Gbps PCIe of Thunderbolt 5) | 16 GT/s × 4 × 128/130 | 63.0 Gbit/s ≈ 7.88 GB/s |
| PCIe 4.0 ×16 (a desktop slot) | 16 GT/s × 16 × 128/130 | 252 Gbit/s ≈ 31.5 GB/s |
| PCIe 5.0 ×16 (a desktop slot) | 32 GT/s × 16 × 128/130 | 504 Gbit/s ≈ 63.0 GB/s |

**[Fact]** Taking the RTX 5080 as an example, NVIDIA's official specification is 16 GB GDDR7, a 256-bit memory bus, and PCI Express Gen 5 support ([NVIDIA product page](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5080/)).

**[Calculation]** A theoretical lower bound for loading 16 GB of weights from memory into video memory: Thunderbolt 4 (3.94 GB/s) about 4.1 s, Thunderbolt 5 (7.88 GB/s) about 2.0 s, PCIe 5.0 ×16 (63 GB/s) about 0.25 s. Protocol overhead and storage read time are on top of that, so the real time is only longer.

**[Opinion]** For local large-model inference, the effect of link width depends on whether data has to cross the link over and over:

| Scenario | Does each token cross the link in volume? | Does an external Thunderbolt/USB4 link clearly lose? |
|---|---|---|
| The model fits entirely in video memory, single-GPU inference | No (only a small amount of data, such as input tokens and output logits) | Mainly affects load time |
| Video memory is not enough, and the framework moves weights from memory into video memory layer by layer | Yes, every forward pass has to move them | Clearly; link bandwidth directly limits speed |
| Video memory is not enough, and offloaded layers are computed on the CPU (for example partial offload in llama.cpp) | Only activations cross the link | A smaller effect; the bottleneck is the CPU and memory |
| Multi-GPU tensor parallelism | Yes, frequent synchronization between layers | Clearly; doing it across a Thunderbolt link is not recommended |
| Training/fine-tuning (large batches of data) | Yes | Clearly |

## 3. USB PD powering an AI edge device

**[Fact]** USB PD 3.1 introduces the Extended Power Range (EPR), adding 28/36/48 V fixed voltages, up to 48 V × 5 A = 240 W. EPR requires an EPR cable that supports 5 A (with an E-marker), and it enters EPR mode through a dedicated procedure (see this library's [USB PD protocol](../30-枝干-接口与供电/04-USBPD协议.md); the specification is in the [USB-IF PD document library](https://www.usb.org/document-library/usb-power-delivery)).

| Step | Voltage × current | Power | Range |
|---|---|---|---|
| Default Type-C current | 5 V × 1.5 A / 3 A | 7.5 / 15 W | Type-C current advertisement |
| SPR | 9 V × 3 A | 27 W | SPR |
| SPR | 15 V × 3 A | 45 W | SPR |
| SPR | 20 V × 3 A | 60 W | SPR (3 A cable) |
| SPR | 20 V × 5 A | 100 W | SPR (a 5 A cable is required) |
| EPR | 28 V × 5 A | 140 W | EPR |
| EPR | 36 V × 5 A | 180 W | EPR |
| EPR | 48 V × 5 A | 240 W | EPR ceiling |

**[Opinion]** A few principles when designing power for an edge AI device:

1. **Budget for the peak, not the average.** NPU/GPU inference power jumps with the load. What PD negotiates is a ceiling, and when the contract power is exceeded the supply may protect itself by shutting off.
2. **Leave a fallback path.** When it is plugged into a charger that gives only 15 W or 27 W, the device should drop frequency, keep working, and tell the user, rather than reboot over and over. PD Source Capabilities let the firmware know, during negotiation, how much power it can get (the message structure is in [USB PD message tables](../30-枝干-接口与供电/08-USBPD消息全表.md)).
3. **EPR is not there just because you plugged in**: the cable, the charger, and the device all have to support it. If any one of them does not, you stay in SPR (100 W maximum). The product description has to say so clearly.
4. **A device that "supplies power and carries data at the same time"** (for example an AI dock with a USB4 upstream port) must also count the budget for power the port gives to downstream devices (Thunderbolt requires a minimum of 15 W per port for an accessory; see the source of the table above).

## 4. AI PC: the official requirements of a Copilot+ PC

**[Fact]** The minimum hardware requirements Microsoft published for a Copilot+ PC ([Windows 11 specifications page](https://www.microsoft.com/en-us/windows/windows-11-specifications)): NPU compute of 40+ TOPS (currently including the AMD Ryzen AI 300/400 series, the Intel Core Ultra 200V/300V series, and the Snapdragon X series), 16 GB of DDR5/LPDDR5 memory, 256 GB of SSD/UFS storage, plus the basic requirements of Windows 11. As of this writing, this official requirement **does not list a USB4 or Thunderbolt port requirement**.

**[Opinion]** So "an AI PC necessarily has USB4/Thunderbolt" does not hold. If your use depends on an external graphics card, high-speed external storage, or an 80 Gbps dock, check that model's port specification on its own. You cannot infer it from the "Copilot+ PC" label.

## 5. Security: a PCIe tunnel = a DMA path

**[Fact]** An external PCIe device can initiate DMA. Thunderbolt 4/5 both require the computer to support DMA protection based on VT-d (see the Intel technology brief above). The corresponding mechanism on Windows is "Kernel DMA Protection" ([Kernel DMA Protection](https://learn.microsoft.com/en-us/windows/security/hardware-security/kernel-dma-protection-for-thunderbolt)), which stops an external device that does not support DMA remapping from starting DMA before the user logs in or while the screen is locked.

**[Opinion]** An external AI accelerator box is, in essence, a PCIe card plugged in on the outside. In an enterprise environment it should be treated the same as an external graphics card: confirm that the IOMMU/Kernel DMA Protection is on before allowing it to connect. More is in [article 10](10-AI可穿戴语音遥控与AI设备USB安全.md).

## Related nodes

- [USB4 specification level: configuration space and tunnels](../40-枝干-高速演进/07-USB4规范级-配置空间与隧道.md) · [Alternate Mode and E-markers](../30-枝干-接口与供电/05-AlternateMode与E-marker.md)
- [USB AI accelerators and AI peripherals](06-USB-AI加速器与AI外设.md) · [A local-model USB assistant workflow](13-本地模型USB助手工作流.md)
