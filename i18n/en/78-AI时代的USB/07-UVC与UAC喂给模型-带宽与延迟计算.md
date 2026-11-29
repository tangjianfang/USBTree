---
title: "Feeding Models with UVC and UAC: Bandwidth and Latency Calculations"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/07-UVC与UAC喂给模型-带宽与延迟计算.md
---
# Feeding Models with UVC and UAC: Bandwidth and Latency Calculations

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part B · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [Bus bandwidth and scheduling calculations](../10-树干-USB核心/13-总线带宽与调度计算.md) · [UVC in detail](../20-枝干-设备类协议/Video-UVC/00-UVC详解.md) · [UAC overview](../20-枝干-设备类协议/Audio-UAC/00-UAC概述.md)

The "eyes" and "ears" of an on-device vision or speech model are mostly a USB camera (UVC) and a USB microphone array (UAC). This article turns "can this resolution at this frame rate travel this bus" into formulas you can recompute. **Every number in this article is a [Calculation]. The parameters come from the specification, not from a measured benchmark.**

## 1. On the bus side: how much one isochronous endpoint can get

| Bus | Per-endpoint isochronous ceiling | Formula | Source |
|---|---|---|---|
| USB 2.0 full speed | 1,023 B/frame = 8.184 Mbit/s | 1023 × 1000 × 8 | USB 2.0 §5.6.3 |
| USB 2.0 high speed (high-bandwidth endpoint) | 3,072 B/microframe = **196.608 Mbit/s** | 3 × 1024 × 8000 × 8 | USB 2.0 §5.9; see [bandwidth calculations](../10-树干-USB核心/13-总线带宽与调度计算.md) |
| USB 3.x Gen 1 (SuperSpeed) | 49,152 B/service interval = **3,145.728 Mbit/s** (393.216 MB/s) | (bMaxBurst 16) × (Mult 3) × 1024 × 8000 × 8 | USB 3.2 §9.6.7, SuperSpeed Endpoint Companion Descriptor |

Notes:

- At high speed, all periodic transfers together (isochronous + interrupt) must not exceed 80% of a microframe (USB 2.0 §5.6.4, §5.7.4). When several cameras share one controller, this limit is hit first.
- Gen 2 and above can declare a larger byte count per interval with the SuperSpeedPlus Isochronous Endpoint Companion Descriptor. This article does not expand on that.
- Each UVC payload also carries a 2–12 byte payload header (UVC 1.5 §2.4.3.3). The table below does not count it; in magnitude it can be ignored.

## 2. On the device side: how much uncompressed video needs

Uncompressed data rate = width × height × bits per pixel × frame rate. YUY2 (4:2:2) is 16 bits per pixel, and NV12 (4:2:0) is 12 bits per pixel (both are formats defined by the UVC 1.5 uncompressed-payload specification).

| Resolution | Format | 30 fps | 60 fps | Highest frame rate one high-speed isochronous endpoint can sustain | Can one Gen 1 isochronous endpoint carry 30 fps? |
|---|---|---|---|---|---|
| 640×480 | YUY2 | 147.5 Mbit/s | 294.9 Mbit/s | 40.0 fps | Yes |
| 640×480 | NV12 | 110.6 | 221.2 | 53.3 | Yes |
| 1280×720 | YUY2 | 442.4 | 884.7 | 13.3 | Yes |
| 1280×720 | NV12 | 331.8 | 663.6 | 17.8 | Yes |
| 1920×1080 | YUY2 | 995.3 | 1,990.7 | 5.9 | Yes (60 fps too) |
| 1920×1080 | NV12 | 746.5 | 1,493.0 | 7.9 | Yes |
| 3840×2160 | YUY2 | 3,981.3 | 7,962.6 | 1.5 | **No** (exceeds 3,145.7) |
| 3840×2160 | NV12 | 2,986.0 | 5,972.0 | 2.0 | Yes (about 5% margin at 30 fps) |

How to read the table:

- **Uncompressed 720p on a USB 2.0 camera tops out at about 13 fps** (YUY2). So a USB 2.0 camera at 720p/1080p almost always depends on MJPEG or H.264 to reach 30 fps.
- **Uncompressed 1080p needs USB 3.x**; uncompressed 4K30 YUY2 does not even fit in one Gen 1 endpoint.

## 3. Compressed formats: bandwidth is saved, and latency and compute are spent instead

**[Fact]** The bitrate of a compressed format such as MJPEG is not fixed. It depends on the picture content and the encoding quality. When UVC negotiates with Probe/Commit, the device reports `dwMaxVideoFrameSize` and `dwMaxPayloadTransferSize` (UVC 1.5 §4.3.1.1), and the host chooses an alternate setting whose bandwidth fits the latter.

**[Fact]** On Linux, when periodic bandwidth cannot be allocated, submitting an isochronous URB returns `-ENOSPC` ("would overcommit the bandwidth reserved for periodic transfers"; see the kernel document [USB error codes](https://docs.kernel.org/driver-api/usb/error-codes.html)). The uvcvideo driver provides the `UVC_QUIRK_FIX_BANDWIDTH` quirk for cameras that request bandwidth at the maximum (see the kernel source `drivers/media/usb/uvc/`).

**[Opinion]** When feeding a model, the format choice is a three-way tradeoff:

| Choice | Bus | Host CPU/GPU | Latency | Image quality (for the model) |
|---|---|---|---|---|
| Uncompressed YUY2/NV12 | Most expensive | Cheapest (can be turned into a tensor directly) | Lowest | No compression artifacts |
| MJPEG | Saves bus | Needs decode (a hardware decoder can be used) | Adds decode time | Has blocking; small-object detection may be affected |
| H.264/H.265 (UVC 1.5) | Cheapest | Needs decode, and depends on hardware decode | Has GOP/buffering latency | Artifacts in motion |

## 4. Latency: one frame from the sensor to a tensor

**[Calculation]** The frame interval is 33.3 ms at 30 fps and 16.7 ms at 60 fps. An isochronous transfer sends data **at a steady rate** according to the bandwidth it was allocated: if the allocated bandwidth is just enough for this frame rate, one frame of data takes about one frame interval to finish sending. For example, one 1080p YUY2 frame is 4,147,200 bytes. Even if it exclusively holds the Gen 1 isochronous per-endpoint ceiling of 393.216 MB/s, it still needs about 10.5 ms. One 4K NV12 frame is 12,441,600 bytes and needs about 31.6 ms.

```mermaid
flowchart TB
    S["Sensor exposure<br/>+ ISP"] --> U["USB transfer<br/>(about one frame interval, at the allocated bandwidth)"]
    U --> D["Host driver assembles the frame<br/>(uvcvideo / usbvideo.sys)"]
    D --> C["Decode / color conversion<br/>(compressed formats only)"]
    C --> T["Scale to the model's input size<br/>→ tensor"]
    T --> M["Model inference"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class S,U,D,C,T,M state
```

**[Opinion]** USB is only one segment of the end-to-end latency; but it is **the segment you cannot compress** — however much bandwidth you are given, that is how long one frame takes to send. To lower latency: raise the frame rate (a smaller time slice per frame), lower the resolution to the size the model actually needs, or crop/scale on the camera side. Sending a 4K picture to the host and then shrinking it to the model's input size of a few hundred pixels is the most common waste of bandwidth.

## 5. UAC: microphone arrays

Data rate = channel count × sample rate × bytes per sample.

| Configuration | Bytes per millisecond | Bytes per microframe | Data rate | Can full-speed isochronous (≤1,023 B/frame) carry it? |
|---|---|---|---|---|
| 2 channels × 48 kHz × 16 bit | 192 B | 24 B | 1.536 Mbit/s | Yes |
| 4 channels × 16 kHz × 16 bit | 128 | 16 | 1.024 | Yes |
| 8 channels × 16 kHz × 16 bit | 256 | 32 | 2.048 | Yes |
| 8 channels × 48 kHz × 24 bit (3-byte subslot) | 1,152 | 144 | 9.216 | **No**, needs high speed |
| 8 channels × 48 kHz × 32-bit subslot | 1,536 | 192 | 12.288 | No, needs high speed |
| 16 channels × 48 kHz × 32-bit subslot | 3,072 | 384 | 24.576 | No, needs high speed |

**[Fact]** High-speed and multi-channel high-resolution audio usually uses UAC 2.0. Since Windows 10 1703 there is a built-in USB Audio 2.0 class driver ([Microsoft Learn · USB Audio 2.0 Drivers](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers)). Differences among UAC versions are in [UAC2 and UAC3](../20-枝干-设备类协议/Audio-UAC/02-UAC2与UAC3.md).

**[Opinion]** Where the speech front end (beamforming, echo cancellation, wake word) sits decides what travels on the bus:

- On the microphone-array side: the USB link carries only 1–2 channels of processed audio, full-speed UAC1 is enough, and the host has the least to do;
- On the host side: every raw channel has to be sent up (for example 8 channels at 16 kHz). The host algorithm can be iterated and the model can be swapped, but the device must provide multi-channel UAC and guarantee the channels are sampled synchronously.

When building an AI speech product, the "upload the raw multi-channel audio" mode makes it possible to redo the front-end processing later with a better model. That is a decision worth settling before the hardware is frozen.

## Related nodes

- [UVC specification level: control and format tables](../20-枝干-设备类协议/Video-UVC/01-UVC规范级-控制与格式全表.md) · [UAC specification level: entity and request tables](../20-枝干-设备类协议/Audio-UAC/03-UAC规范级-实体与请求全表.md)
- [USB AI accelerators and AI peripherals](06-USB-AI加速器与AI外设.md) · [USB in robotics and embodied intelligence](09-机器人与具身智能中的USB.md)
