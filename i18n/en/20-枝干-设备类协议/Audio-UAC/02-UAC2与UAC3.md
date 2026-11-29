---
title: "UAC 2.0 and UAC 3.0"
layer: 枝干/设备类协议
section: Audio-UAC
doc-path: 20-枝干-设备类协议/Audio-UAC/02-UAC2与UAC3.md
---
# UAC 2.0 and UAC 3.0

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [UAC] → Leaf
> ⬆️ Parent: [00-UAC Overview](00-UAC概述.md)

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("UAC 2.0 and UAC 3.0"))
    UAC 2.0: entities and high-speed
      The clock-entity trio
      Request-system differences
      Descriptor changes
      Capability table that high-speed brings
    UAC 3.0: born for mobile<br/>rewritten for power saving
    Three-generation comparison
    Selection and implementation shortcuts
```

## 1. UAC 2.0: entities and high-speed (2009)

The two fundamental changes in UAC2:

1. **The clock becomes a first-class entity** — Clock Source/Selector/Multiplier stand alone as entities, and sample-rate control is promoted from "an attribute attached to an endpoint" to "an attribute of a clock entity";
2. **Aimed at high-speed bandwidth** — 24-bit/192 kHz, many channels, and parallel streams become possible.

### 1.1 The clock-entity trio

| Entity | CS_INTERFACE subtype | Duty |
|---|---|---|
| Clock Source | 0x0A | One real clock source (internal PLL / SPDIF input / …), with sample-rate control and validity/lock status |
| Clock Selector | 0x0B | Pick one of several clock sources (for example "internal crystal or external word clock") |
| Clock Multiplier | 0x0C | Clock multiplication (integer/fraction) |

### 1.2 Request-system differences (memorize against UAC1)

| | UAC 1.0 | UAC 2.0 |
|---|---|---|
| Read/write the current value | GET_CUR=**0x81** / SET_CUR=0x01 (evolve #37 erratum per Table A-9) | CUR: 0x01 (SET)/0x01 (GET, distinguished by bit7? — in 2.0 the request code CUR=0x01, RANGE=0x02, and direction is distinguished by bmRequestType) |
| Range query | GET_MIN/GET_MAX/GET_RES (0x84–0x86) | **RANGE (0x02)** returns the [Min, Max, Res] list in one shot |
| Where sample rate hangs | Isochronous endpoint (SAMPLING_FREQ_CONTROL) | **Clock Source entity** (CS_SAM_FREQ_CONTROL=0x01) |
| Addressing | wValue/wIndex, simple | wValue=(control selector<<8)\|channel number, wIndex=(entity ID<<8)\|interface — **every control goes through an entity ID** |
| Control bitmap | 8 bits | 16 bits (supports more control types) |

UAC2 GET_INFO returns capability bits (bit0 = readable, bit1 = writable). The driver asks first, then adjusts, and the exchange is stricter.

### 1.3 Descriptor changes

- New CS_INTERFACE subtypes: CLOCK_SOURCE 0x0A, CLOCK_SELECTOR 0x0B, CLOCK_MULTIPLIER 0x0C, SAMPLE_RATE_CONVERTER 0x0D;
- A Terminal entity gains a **bCSourceID** field — it directly declares "which clock source drives me", so the entity graph now contains the clock topology;
- The Type I format descriptor of an AS interface supports high-bandwidth isochronous endpoints (HS microframe ×2/×3 transactions; [transfer types](../../10-树干-USB核心/06-四种传输类型.md));
- The numeric format of the feedback endpoint follows **bus speed** (USB 2.0 §5.12.4.2): UAC2 often runs at high-speed, and on HS it is 4-byte **16.16** (samples/microframe); if a UAC2 device runs at full-speed, it is still 3-byte 10.14 — the UAC2 spec itself did not change the format.

### 1.4 Capability table that high-speed brings

| Metric | UAC1 (FS) | UAC2 (HS) |
|---|---|---|
| Typical ceiling | 16-bit/48 kHz stereo is comfortable | 24-bit/192 kHz × 8 channels is feasible |
| Many devices on one bus | 2–3 already crowd it | Dozens, with no pressure |
| DSD/DoP, professional multitrack | Not feasible | Standard equipment on flagship DACs |

### 1.5 Driver-support status

Linux snd-usb-audio supports it fully; macOS has it built in; **Windows did not build in UAC2 until Windows 10 1703+** (a vendor driver was required before that) — this is why UAC2 spread later than the technology matured, and it is the practical reason old devices stick with UAC1.

## 2. UAC 3.0: born for mobile, rewritten for power saving (2016)

The motive for UAC3: **standby power** of USB audio in the phone/tablet OTG ecosystem. The core changes:

- **Power-first architecture**: on suspend the audio path can be nearly powered off; wake and standby are driven by BOS plus the new protocol;
- **The entity model is rebuilt again**: Cluster/GPI/GPIO/Interrupt entities are introduced, and the control path is decoupled further from the data path;
- **BADD** (Basic Audio Device Definition): several standard topologies are predefined (for example "Type I headset" and "Type II docking station"). The device declares against a template and the host parses against the template — flexibility is traded for consistency;
- Audio data still travels on isochronous endpoints. The control plane switches to "Interrupt Message" reported through an interrupt endpoint (control events become push).

**Real standing**: the spec is complete and the ecosystem is cold — phone vendors mostly use their own protocols or vendor drivers, and PC ecosystem support is limited. Selection advice: **new consumer devices → UAC2; embedded compatibility first → UAC1; UAC3, wait and see for now**.

## 3. Three-generation comparison

| | UAC 1.0 (1998) | UAC 2.0 (2009) | UAC 3.0 (2016) |
|---|---|---|---|
| Target rate | Full-speed FS | High-speed HS | HS (power optimized) |
| Clock model | Endpoint attribute | **Clock Source entity** | Clock Source entity + power state |
| Range query | Three requests, MIN/MAX/RES | RANGE in one shot | RANGE |
| Typical use | Embedded sound cards / microphones | DACs / professional audio / conference devices | Mobile accessories (few) |
| Host driverless | All platforms | Win10 1703+ / Linux / macOS | Some platforms |
| Firmware complexity | Low | Medium | High |

## 4. Selection and implementation shortcuts

- Building a microphone / cheap sound card / firmware is tight on resources → **UAC1** (stacks such as TinyUSB support it most maturely; see [firmware stacks](../../60-枝干-主机侧与实现/03-设备端固件栈.md));
- Building a high-resolution DAC / multi-channel conference speaker → **UAC2**, and do the Clock Source entity seriously (it can offer two clock sources: internal + external SPDIF);
- The feedback endpoint must be real (report the rate measured from the local clock). Fake feedback = a jitter killer;
- Capturing to locate an audio problem: see whether the actual per-microframe packet-length jitter on the isochronous endpoint moves reasonably together with the feedback value ([capture](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)).

## Related nodes

- Previous leaf: [00-UAC Overview](00-UAC概述.md) · [01-UAC 1.0 in Detail](01-UAC1.0详解.md)
- Trunk: [Power management and suspend/resume](../../10-树干-USB核心/10-电源管理与挂起唤醒.md) (the background of UAC3)
- Adjacent: [Bluetooth LE Audio comparison](../../50-枝干-无线关联/BLE-低功耗蓝牙/08-经典蓝牙与BLE对比.md) (the other wireless route for audio)
