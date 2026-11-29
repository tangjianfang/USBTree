---
title: "UVC in Detail: USB Video Class"
layer: 枝干/设备类协议
section: Video-UVC
doc-path: 20-枝干-设备类协议/Video-UVC/00-UVC详解.md
---
# UVC in Detail: USB Video Class

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [UVC] → Leaf
> ⬆️ Up one level: [00-Device Class Index](../00-设备类索引.md) · Trunk basics: [Four Transfer Types](../../10-树干-USB核心/06-四种传输类型.md)

## 1. UVC's place in the field

USB Video Class (UVC) turns a "camera" into a driverless peripheral: as long as it conforms to UVC, Windows/Linux/macOS/Android are plug-and-play on every platform. Webcams, capture cards (HDMI→USB), conference all-in-ones, industrial cameras (some), and dashcams (some) are all UVC. Spec generations: 1.0a → 1.1 (+H.264 hardware-encode notification) → **1.5** (current, 2012, +H.264 payload, more flexible frame intervals).

Interface signature: bInterfaceClass=0x0E; subclass 0x01 = Video Control (VC), 0x02 = Video Streaming (VS). Isomorphic with [UAC](../Audio-UAC/00-UAC概述.md): **control plane (VC interface, entity graph) + data plane (VS interface, isochronous/bulk endpoints)**.

## 2. Entity graph: everything a camera can adjust

Inside the VC interface, entity descriptors draw the graph (the same philosophy as UAC):

```mermaid
flowchart LR
    SENSOR["Sensor"] --> CAM["Camera Terminal<br/>ID=1 type=0x0201<br/>exposure/zoom/focus"]
    CAM --> PU["Processing Unit<br/>ID=2<br/>brightness/contrast/white balance"]
    PU --> OT["Output Terminal<br/>ID=3 type=0x0101<br/>USB stream"]
    OT --> VS["VS interface<br/>isochronous/bulk endpoint"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class SENSOR,CAM,PU,OT,VS state
```

| Entity | Common controls | Example |
|---|---|---|
| Camera Terminal (0x0201) | Auto-exposure mode (0x02), absolute exposure time (0x04), iris (0x0A), zoom (0x0B), pan/tilt (0x0D/0x0E) | PTZ control of a conference camera |
| Processing Unit | Brightness (0x02), contrast (0x03), gain (0x04), power-line anti-flicker (0x05), hue (0x06), saturation (0x07), white balance | "50 Hz banding" is anti-flicker not set correctly |
| Selector Unit | Pick one of several sources | Front/rear camera switching |
| Extension Unit (0xFF) | Vendor-private | Factory calibration, a back door for ISP tuning |

The complete control-selector encoding table is in Appendix A of the UVC spec — only the most common ones are fixed here (the values in the table above are reliable); look up the rest in the spec text.

## 3. The control-request system

UVC class request codes have a distinctive feature: **read-class requests are encoded directly with bit7=1**:

| bRequest | Name | Use |
|---|---|---|
| 0x01 | SET_CUR | Write a setting |
| 0x81 | GET_CUR | Read the current value |
| 0x82 / 0x83 / 0x84 | GET_MIN / GET_MAX / GET_RES | Range negotiation |
| 0x85 / 0x87 | GET_LEN / GET_DEF | Length / default value |
| 0x86 | GET_INFO | Capability bits (readable? writable? auto mode?) |

Addressing: wValue = control selector, wIndex = (entity ID<<8)|interface. Dragging the "brightness" slider in a host camera app lands on the bus as one `SET_CUR → Processing Unit (0x02 selector)`.

## 4. Video streaming: the VS interface and bandwidth gear changes

### 4.1 Alternate Setting = the gears of the pipeline

A VS interface always has **Alt0 = zero endpoints (zero bandwidth)**; each working gear (a resolution/frame-rate/format combination) is one of Alt1..N:

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Camera
    H->>D: SET_INTERFACE(VS, Alt0)  ← stop stream
    H->>D: PROBE negotiation (GET_INFO→GET_MIN/<br/>MAX→SET_CUR→GET_CUR)
    H->>D: COMMIT (SET_CUR → VS_COMMIT_CONTROL)
    H->>D: SET_INTERFACE(VS, Alt1)  ← real bandwidth reservation
    D-->>H: isochronous/bulk endpoint starts emitting frames
```

**Probe/Commit in two stages** is UVC's signature: the host first tries parameters repeatedly inside the PROBE control (bFormatIndex/bFrameIndex/dwFrameInterval), and after both sides settle them, COMMIT takes effect. The Probe structure is ≥26 bytes (version-dependent). Key fields: format index, frame index, frame interval, dwMaxVideoFrameSize, dwMaxPayloadTransferSize (maximum payload per packet — the host receives packets according to it).

### 4.2 Format and frame descriptors

The class-specific descriptors of the VS interface list every capability:

- **Format descriptors**: uncompressed (defined by GUID, such as YUY2/NV12), MJPEG, H.264, Frame-Based, DV; each is followed by a list of **frame descriptors**;
- **Frame descriptors**: wWidth/wHeight, dwMinBitRate/dwMaxBitRate, dwDefaultFrameInterval, bFrameIntervalType + **the dwFrameInterval[] array (unit 100 ns**, for example 333333=30 fps, 166666=60 fps); a variable frame interval uses a Min/Max/Step triple;
- Color-matching descriptor (color-space metadata).

The "640×480@30 / 1280×720@30 / 1920×1080@30" list enumerated by a host camera is read out of these descriptors.

## 5. Payload transport: packet-structure details

Each packet is prefixed by a **payload header** (first byte = header length, second byte = flag bitmap): frame start/end bit (FID), presentation-time bit, source-clock bit, error bit. FID flipping marks the start of a new frame — **dropped-frame detection relies on the FID sequence**.

| Transport choice | Scene | Traits |
|---|---|---|
| Isochronous endpoint | Constant-rate stream | Bandwidth reserved, zero-copy friendly; between frames, switch to Alt0 to release bandwidth |
| Bulk endpoint | Capture cards / high-bandwidth devices | Best-effort throughput, no gear change needed; common under HS |

Error handling: an isochronous stream has no retransmission ([isochronous fault-tolerance philosophy](../../10-树干-USB核心/11-错误处理与可靠性.md)); the payload-header error bit plus upper-layer frame drop; MJPEG streams commonly have a **missing DHT** (the encoder omits the Huffman table, and the decoder must have a built-in default table) — the classic root cause of "the capture-card picture is garbled, but some software is fine".

## 6. Drivers and debugging

- Linux `uvcvideo`: `v4l2-ctl --list-formats-ext` lines up directly against descriptor capabilities; `--set-ctrl=brightness=` goes through the Processing Unit;
- Windows: built-in UVC driver (1.1/1.5 depending on the OS version); the "Camera" app is the bring-up check;
- How to read a capture: SET_INTERFACE changes gear → isochronous IN data stream → split frames by FID → check whether dwMaxPayloadTransferSize matches the actual packet length ([capture](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md));
- A common failure: the negotiated resolution actually emits too low a frame rate → usually USB bandwidth is occupied by other isochronous endpoints ([bandwidth budget](../../10-树干-USB核心/06-四种传输类型.md)), or the hub is short of bandwidth — plug straight into a host port to verify.

## 7. The boundary with "non-UVC cameras"

Vendor-private UVC (an Extension Unit that deeply customizes the ISP), an Android phone used as a camera (custom AOA/vendor protocol, not UVC), and MIPI CSI wired straight to an SoC (no USB involved) — all three go around UVC; cross-platform compatibility is naturally worlds apart. When building a product: **use UVC if you can**, and leave a private protocol only for the enhancement channel of an Extension Unit.

## Related nodes

- Spec-level full tables: [01-UVC spec-level control and format tables](01-UVC规范级-控制与格式全表.md)
- Sister sub-branch: [UAC Overview](../Audio-UAC/00-UAC概述.md) (the control-plane/data-plane architecture has the same origin; a microphone-plus-camera conference device is often a composite device)
- Trunk: [Descriptors in detail](../../10-树干-USB核心/07-描述符详解.md) · [IAD](../../10-树干-USB核心/07-描述符详解.md)
- Application: [Enumeration-failure troubleshooting handbook](../../70-枝干-调试测试与安全/02-枚举失败排查手册.md)
