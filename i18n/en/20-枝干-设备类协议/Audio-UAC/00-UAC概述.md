---
title: "UAC Overview: USB Audio Class"
layer: 枝干/设备类协议
section: Audio-UAC
doc-path: 20-枝干-设备类协议/Audio-UAC/00-UAC概述.md
---
# UAC Overview: USB Audio Class

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [UAC] → Leaf
> ⬆️ Up one level: [00-Device Class Index](../00-设备类索引.md) · Trunk basics: [Four Transfer Types](../../10-树干-USB核心/06-四种传输类型.md)

## 1. What UAC solves on the tree

USB Audio Class (UAC) standardizes two things: **how audio data is carried** (isochronous endpoints + a clock closed loop) and **how controls such as volume and mute are adjusted** (an entity graph + class requests). Generations: UAC 1.0 (1998, the full-speed era, the de facto standard for embedded sound cards) → UAC 2.0 (2009, high-speed, clocks made into entities) → UAC 3.0 (2016, mobile and low-power, low adoption).

Interface signature: bInterfaceClass=0x01; subclass 0x01 = Audio Control (AC), 0x02 = Audio Streaming (AS), 0x03 = MIDI Streaming (see [MIDI class](../其他设备类/07-MIDI类.md)).

## 2. Entity graph: UAC's worldview

UAC does not describe a device with a fixed structure. It draws a **signal-flow graph**: each Entity has a unique ID, and entities connect by referencing those IDs:

```mermaid
flowchart TB
    MIC["Microphone"] --> IT["Input Terminal<br/>ID=1, type=0x0201"]
    IT --> FU["Feature Unit<br/>ID=2: mute/volume"]
    FU --> OT["Output Terminal<br/>ID=3, type=0x0101 USB stream"]
    OT -->|"isochronous endpoint"| HOST(("Host"))
    HOST -->|"isochronous endpoint"| OT2["Input Terminal<br/>USB stream"]
    OT2 --> FU2["Feature Unit volume"]
    FU2 --> OT3["Output Terminal speaker"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class MIC,IT,FU,OT,HOST,OT2,FU2,OT3 state
```

| Entity | Subtype | Duty |
|---|---|---|
| Input/Output Terminal | 0x02/0x03 | The "port" where the signal enters or leaves the device (USB stream / analog interface) |
| Mixer Unit | 0x04 | Multi-channel mix (volume matrix) |
| Selector Unit | 0x05 | Pick one of several inputs (for example, front/rear panel switching) |
| **Feature Unit** | 0x06 | Volume/mute/bass/treble — 90% of devices have only this |
| Processing Unit | 0x07 | Equalizer, AGC, delay, and similar |
| Extension Unit | 0x08 | Vendor-private extension |
| Clock Source (UAC2+ only) | 0x0A | Clock entity (see [UAC2](02-UAC2与UAC3.md)) |

The host mixer maps the entity graph directly onto system volume controls — **the system volume you adjust is a SET_CUR request aimed at the Feature Unit**.

## 3. How interfaces and endpoints are built

A complete audio function (bundled by an IAD):

```
IAD
├── Interface 0: Audio Control AC (0x01/0x01/0x00)
│   ├── Class-specific AC header + entity-graph descriptors
│   └── (optional) interrupt IN endpoint: volume-change/mute status reported by the device
├── Interface 1: Audio Streaming AS (0x01/0x02/0x00)
│   ├── Alt0: zero bandwidth (no endpoints) ← used to suspend/stop the stream
│   ├── Alt1: 48 kHz/16-bit stereo + isochronous endpoint
│   └── Alt2: 96 kHz/24-bit ... (bandwidth step)
└── (optional) synchronization feedback endpoint: attached to the AS interface
```

Three key points:

1. **Isochronous** endpoints carry the audio data, and bandwidth is reserved at configuration time ([transfer types](../../10-树干-USB核心/06-四种传输类型.md));
2. **Alternate Setting gear changes**: stop playback → the host switches to Alt0 (releases bandwidth); start playback → switch to Alt1; switching sample rate or bit depth is switching an Alt Setting, or changing the clock dynamically (UAC2);
3. **Feedback endpoint**: the clock closed loop for asynchronous playback, below.

## 4. Three clock-synchronization modes (the watershed of audio quality)

| Mode | Where the master clock is | Mechanism | Quality |
|---|---|---|---|
| Synchronous | Host (SOF) | The device locks to SOF and derives the sample clock | Poor: SOF jitter goes straight into the audio |
| Adaptive | Host data stream | The device locks to the **data arrival rate** and recovers the clock | Medium |
| **Asynchronous** | **Device** (local crystal / DAC) | The device has its own high-precision clock and uses a **feedback endpoint** to tell the host "my real consumption rate"; the host fine-tunes how much it sends | **Best** (the USB clock domain is isolated from the audio clock domain) |

Feedback-endpoint mechanism: for asynchronous **playback** (host → device), an isochronous IN endpoint hangs beside the device's isochronous OUT endpoint and periodically reports the sample-frequency ratio (the format is decided by **bus speed**, not by UAC version: full-speed FS is a 3-byte **10.14** fixed-point value, unit "samples per 1 ms frame"; high-speed HS is a 4-byte **16.16** fixed-point value, unit "samples per 125 µs microframe"; see USB 2.0 §5.12.4.2). At 48 kHz, FS is 48×2¹⁴ = **0x0C0000**, and HS is 6×2¹⁶ = **0x00060000** (measured values trim around that value by ±100 ppm). From this the host adds or removes 1–2 sample frames per millisecond — **this is the protocol basis advertised by "asynchronous USB DACs"**.

## 5. Control plane: the unified format of class requests

Every control is sent to an entity: `SET_CUR/GET_CUR` (UAC1: bRequest 0x01/0x02; UAC2: 0x01/0x02 + RANGE 0x02), `wValue = (control selector<<8) | channel number`, `wIndex = (entity ID<<8) | interface number`:

- Feature Unit channel 0 = master volume (all channels ganged), channels 1/2 = left/right;
- Volume selectors: MUTE=0x01, VOLUME=0x02;
- Sample-rate control hangs on the **isochronous endpoint** in UAC1 (SAMPLING_FREQ_CONTROL) and on the **Clock Source entity** in UAC2 — the generational watershed ([UAC2 and UAC3](02-UAC2与UAC3.md)).

## 6. Host drivers

Linux `snd-usb-audio` (full UAC1/2/3 support), macOS CoreAudio built in, Windows usbaudio.sys (UAC1 is driverless; UAC2 is supported from Win10). **Driverless operation plus adaptation to any sample rate** makes UAC one of the most successful device classes; the "driver disc" from a sound-card vendor installs only a control panel, not a protocol driver.

## Related nodes

- Next leaf: [01-UAC 1.0 in Detail.md](01-UAC1.0详解.md) · [02-UAC2 and UAC3.md](02-UAC2与UAC3.md)
- Trunk: [Isochronous transfer](../../10-树干-USB核心/06-四种传输类型.md) · [Error handling (isochronous does not tolerate retransmission)](../../10-树干-USB核心/11-错误处理与可靠性.md)
- Adjacent: [MIDI class](../其他设备类/07-MIDI类.md) (class 0x01, subclass 0x03)
