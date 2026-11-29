---
title: Lab4 · UVC Camera + UAC Microphone
description: A teaching skeleton for the descriptors of a UVC 1.1 MJPEG camera and a UAC1 microphone, PROBE/COMMIT negotiation, and the isochronous endpoint payload header (FID/EOF). The recommended path is to bring it up first as a Linux configfs gadget, then port it to STM32H743.
level: 3
---

:::caution[Implementation depth: teaching skeleton]
Directory [labs/lab4-uvc-uac](labtree:labs/lab4-uvc-uac) · usb-labs @ `c990292`. The three source files are **descriptors + class requests + packing logic**, and they depend on a minimal platform layer (the `dcd_*` interface). The repository does not contain a project that can be flashed directly. Route A recommended by the README is a Linux configfs UVC gadget + `uvc-gadget`.
:::

## What it demonstrates

An HS composite device: **if0 video control (VC) + if1 video streaming (VS, Alt0 zero bandwidth / Alt1 isochronous IN)**, plus a UAC1 microphone of **if2 audio control + if3 audio streaming**. The target hardware is STM32H743 (OTG_HS + ULPI PHY) + OV5640 JPEG straight out.

- Video: MJPEG, two steps, 1280×720 and 640×480, both 30 fps (frame interval 333333 × 100 ns);
- Audio: two sample rates, 16 kHz / 48 kHz, topology IT1 → FU2 (mute/volume) → OT3, asynchronous source, no feedback endpoint;
- Demo VID/PID `0x1234/0x5678`.

## Architecture

```mermaid
sequenceDiagram
  participant H as Host usbvideo / uvcvideo
  participant D as Device (uvc_descriptors.c)
  participant V as mjpeg_frame_fill.c
  H->>D: GET_DESCRIPTOR (IAD + VC + VS + MJPEG format/frame)
  H->>D: GET_INFO / GET_MAX / GET_MIN (PROBE)
  H->>D: SET_CUR(PROBE) → GET_CUR(PROBE)
  H->>D: SET_CUR(COMMIT) (lock format/frame/payload budget)
  H->>D: SET_INTERFACE(VS, Alt1)
  D->>V: uvc_vs_alt_changed(1)
  loop Every microframe, 125 µs
    V-->>H: Isochronous IN: 12 B payload header (FID/EOF/PTS/SCR) + JPEG slice ≤1024 B
  end
  Note over V,H: The end-of-frame packet sets EOF; FID toggles every frame, and the host aligns frame boundaries by it
```

## Key code paths

| File | What it does | Matching concept |
|---|---|---|
| [uvc_descriptors.c · configuration](labsrc:labs/lab4-uvc-uac/firmware/src/uvc_descriptors.c#L40-L135) | IAD (Video Collection), VC header (bcdUVC 1.10, 27 MHz clock), Camera Terminal, MJPEG format and two frame descriptors; Alt1 packet size FS 512 / HS 1024 | [UVC in detail](page:20-枝干-设备类协议/Video-UVC/00-UVC详解.md) · [full table of UVC controls and formats](page:20-枝干-设备类协议/Video-UVC/01-UVC规范级-控制与格式全表.md) |
| [uvc_descriptors.c · PROBE/COMMIT](labsrc:labs/lab4-uvc-uac/firmware/src/uvc_descriptors.c#L140-L195) | A 26-byte probe structure, the host negotiation flow, `uvc_class_request()` handling VS_PROBE / VS_COMMIT | [UVC in detail · negotiation](page:20-枝干-设备类协议/Video-UVC/00-UVC详解.md) |
| [mjpeg_frame_fill.c · payload header](labsrc:labs/lab4-uvc-uac/firmware/src/mjpeg_frame_fill.c#L20-L45) | Payload budget 1024 B; a full header is 12 B (including 4 B PTS + 6 B SCR), and the header bits are FID / EOF / PTS / SCR / ERR / EOH | [The four transfer types · isochronous](page:10-树干-USB核心/06-四种传输类型.md) |
| [mjpeg_frame_fill.c · send a frame](labsrc:labs/lab4-uvc-uac/firmware/src/mjpeg_frame_fill.c#L64-L131) | Slice the JPEG, set EOF on the last packet of the frame, and still toggle FID when a frame is dropped | [Bandwidth and scheduling](page:10-树干-USB核心/13-总线带宽与调度计算.md) |
| [uac_mic_descriptors.c](labsrc:labs/lab4-uvc-uac/firmware/src/uac_mic_descriptors.c#L99-L160) | FU volume (−96…0 dB, 0.25 dB steps; the numeric unit is 1/256 dB) / mute requests; endpoint sample-rate control accepts only 16 k / 48 k | [UAC 1.0 in detail](page:20-枝干-设备类协议/Audio-UAC/01-UAC1.0详解.md) |

## Why the frame rate is not high (this is expected, not a bug)

An HS single-transaction isochronous endpoint is 1024 B per microframe → 8000 × 1024 × 8 ≈ **8.19 Mbit/s**. One frame of 720p MJPEG is commonly 60–150 KB, so 720p actually gets only single digits to the teens of fps, and 640×480 is the “most stable” step of this skeleton. A commercial 720p30 needs 3 transactions per microframe (`wMaxPacketSize = 0x1400`) or USB 3.x; the source comments give the encoding method.

## Build and run

**Route A (bring this up first)**: any Linux board that supports USB OTG (Raspberry Pi 4/Zero 2 W, i.MX, and others) assembles `uvc` + `uac1` functions with configfs, and user space runs `uvc-gadget` fed by vivid or a real sensor. Details are in [firmware/README](labsrc:labs/lab4-uvc-uac/firmware/README.md).

**Route B (MCU port)**: connect the three source files to the platform layer `dcd_init / dcd_ep0_send / dcd_iso_video_send / dcd_iso_audio_send`, and callback the `SET_INTERFACE` and class-request events to `uvc_vs_alt_changed()` / `uvc_class_request()` / `uac_class_request()`.

Host-side tuning and verification are in [host/preview and tuning.md](labsrc:labs/lab4-uvc-uac/host/预览与调参.md) (`v4l2-ctl --list-formats-ext`, ffplay, the Windows Camera app).

## Production-test plan

[host/autotest.yaml](labsrc:labs/lab4-uvc-uac/host/autotest.yaml): UVC interface count ≥ 2 → capture 30 frames. There is also a `uac_record_level` handler that can measure the recording level.
