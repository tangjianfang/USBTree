---
title: "USB MIDI Class (Device Class Definition for MIDI Devices 1.0 / 2.0)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/07-MIDI类.md
---
# USB MIDI Class (Device Class Definition for MIDI Devices 1.0 / 2.0)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [MIDI]
> ⬆️ Parent: Branch [Device class]; the MIDI class belongs to the Audio device-class family and shares an origin with the [../Audio-UAC/](../Audio-UAC/) sub-branch; it often coexists with [../HID-人机接口设备/00-HID概述与定位.md] as a composite device

## 1. Position

The USB MIDI device class specification (Universal Serial Bus Device Class Definition for MIDI Devices, Version 1.0, published in 1999) moves traditional MIDI 1.0 (Musical Instrument Digital Interface, 5-pin DIN, 31250 bps serial) onto USB. Architecturally it **belongs to the Audio Device Class family**, implemented as "audio class + a MIDIStreaming interface" — the Audio Interface is responsible for the clock and capability declaration, and the MIDIStreaming interface is responsible for the event stream.

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0x01 | Audio |
| bInterfaceSubClass | 0x03 | MIDIStreaming |
| bInterfaceProtocol | 0x00 | Compatible with the audio class 1.0 protocol convention |

The physical layer of traditional DIN MIDI is a 31.25 kbps current-loop serial port; USB-MIDI switches to USB bulk pipes, so bandwidth and the ability to gang ports rise sharply, while the message body is still the classic MIDI byte stream. To an application, therefore, a "USB MIDI keyboard" is equivalent to a traditional MIDI device.

## 2. Endpoint composition

| Endpoint | Type | Direction | Use |
|---|---|---|---|
| Bulk IN | Bulk | Device → host | USB-MIDI event packets (performance data / system messages uploaded) |
| Bulk OUT | Bulk | Host → device | USB-MIDI event packets (sequences/control sent down) |

The MIDI 1.0 class **uses only bulk transfers** and does not need isochronous endpoints — MIDI data is essentially a low-rate event stream and does not need the clock-synchronization framework of an audio stream (the audio itself is carried by the AudioStreaming interface 0x02 in the same device; see [../Audio-UAC/](../Audio-UAC/)).

## 3. The core: the USB-MIDI Event Packet

The smallest unit on the bulk pipe is an event packet of a **fixed 4 bytes**:

| Byte | Contents | Description |
|---|---|---|
| Byte 0 | High 4 bits = Cable Number (cable number CN, 0–15) | The virtual MIDI cable number inside the device (used by multi-track / multi-port devices) |
| Byte 0 | Low 4 bits = Code Index Number (CIN) | Declares the meaning and length of the following bytes |
| Bytes 1–3 | MIDI_1 / MIDI_2 / MIDI_3 | The MIDI message body; if it is shorter than 3 bytes, pad with 0 |

### Common CIN values

The key regularity: **the CIN of a channel voice message is exactly the high 4 bits of its MIDI status byte**, readable at a glance.

| CIN | Length | Meaning |
|---|---|---|
| 0x8 | 2 data bytes | Note Off |
| 0x9 | 2 data bytes | Note On |
| 0xA | 2 data bytes | Poly KeyPress |
| 0xB | 2 data bytes | Control Change |
| 0xC | 1 data byte | Program Change |
| 0xD | 1 data byte | Channel Pressure |
| 0xE | 2 data bytes | Pitch Bend |
| 0x2 | 2 data bytes | Two-byte system common message (such as MTC quarter frame 0xF1) |
| 0x3 | 3 data bytes | Three-byte system common message (such as song position pointer 0xF2) |
| 0xF | 1 byte | Single-byte system message (real-time messages, Tune Request, and so on; may be inserted into the data stream) |
| 0x4 | 3 data bytes | SysEx start or continue (all 3 bytes valid) |
| 0x5 | 1 byte | SysEx end (containing 1 byte) |
| 0x6 | 2 data bytes | SysEx end (containing 2 bytes) |
| 0x7 | 3 data bytes | SysEx end (containing 3 bytes) |
| 0x0 / 0x1 | — | Reserved (miscellaneous/cable-event extension, reserved by the spec) |

### Byte-level example

Press the C4 key (Note On, channel 0, velocity 0x40): the MIDI message is `90 3C 40`, and the event packet is:

```
09 90 3C 40
│  │  │  └─velocity 0x40
│  │  └─note C4=60=0x3C
│  └─status byte 0x90 (channel 0 Note On)
└─0x09: CN=0, CIN=9(Note On)
```

One SysEx `F0 7E 7F 09 01 F7` (6 bytes) must be split into two event packets:

```
Packet 1: 04 F0 7E 7F   ; CIN=0x4 SysEx start, carries 3 bytes
Packet 2: 07 09 01 F7   ; CIN=0x7 SysEx end, carries 3 bytes
```

## 4. Descriptor model: Jack and Element

The MIDI class uses a "Jack" to describe the data path, similar to audio-class topology modeling:

| Descriptor (under the MIDIStreaming interface) | Subtype code | Description |
|---|---|---|
| MS interface header (MS_HEADER) | 0x01 | bcdADC, wTotalLength (total length of the topology description) |
| MIDI IN Jack | 0x02 | The source of MIDI data flowing into USB: **Embedded** (embedded = supplied by a USB endpoint / output to an endpoint, type code 0x01) or **External** (external = a physical DIN port and the like, type code 0x02) |
| MIDI OUT Jack | 0x03 | The destination of MIDI data flowing out of USB, likewise split into Embedded/External |
| Element | 0x04 | A signal-processing unit inside the device (such as a synthesizer engine or a router), with several Pin inputs and outputs |

After the endpoint descriptor there is also a **class-specific endpoint descriptor** (subtype 0x01), declaring the embedded Jack list associated with that endpoint (bNumEmbMIDIJack + each JackID). From this the host connects "Cable Number ↔ Jack ↔ physical port" into a routing table. The complete field tables of Jack/Element are in the spec text (background on the overall descriptor structure is in [../../10-树干-USB核心/07-描述符详解.md]).

```mermaid
flowchart LR
    subgraph DEVICE["USB MIDI device"]
        DIN["Physical MIDI IN port"] -->|"External IN Jack"| E1["Element router"]
        E1 -->|"Embedded OUT Jack"| BOUT["Bulk OUT endpoint"]
        BIN["Bulk IN endpoint"] -->|"Embedded IN Jack"| E2["Element synthesizer"]
        E2 -->|"External OUT Jack"| DOUT["Physical MIDI OUT port"]
        SYN["Internal sound source"] <--> E2
    end
    HOST["Host MIDI application"] -->|"event packet 4B"| BOUT
    BIN -->|"event packet 4B"| HOST
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class HOST host
    class DIN,E1,BOUT,BIN,E2,DOUT,SYN device
```

### 4.1 Descriptor-chain layout (inside the MIDIStreaming interface)

```
Standard interface descriptor        bInterfaceClass=0x01, SubClass=0x03
└─Class-specific MS interface header   subtype 0x01: bcdADC=0x0100, wTotalLength=total length of the topology description
   ├─MIDI IN Jack 1   subtype 0x02: type=Embedded(0x01), JackID=1
   ├─MIDI OUT Jack 2  subtype 0x03: type=External(0x02), JackID=2, input Pin=1
   └─Bulk endpoint descriptor
      └─Class-specific endpoint descriptor  subtype 0x01: bNumEmbMIDIJack=1, baAssocJackID=[1]
```

Byte-level example (MS interface header, 7 bytes in all):

```
07 24 01 00 00 42 00
│  │  │  └─bcdADC=0x0100
│  │  └─subtype 0x01 (MS_HEADER)
│  └─bDescriptorType=0x24 (CS_INTERFACE)
└─bLength           └─wTotalLength low byte=0x42 (example value)
```

## 5. Host-side drivers: driverless on every platform

| Platform | Driver | Description |
|---|---|---|
| Linux | ALSA **snd-usb-audio** (the historical standalone module snd-usb-midi has been merged in) | Enumerates as a standard ALSA RawMIDI/Sequence port, managed together with the audio stream |
| Windows | Built-in **usbaudio.sys** (USB MIDI supported since Windows XP) | Enumerates as a standard MIDI port. DirectMusic/WinMM/MIDI API can be used |
| macOS | **CoreMIDI** | Driverless at system level. Wiring is visualized in Audio MIDI Setup |

Because the drivers are all built in, a USB MIDI keyboard/sound module is the model device class of "plug in and play".

## 6. MIDI 2.0 / UMP and the USB MIDI 2.0 class

In 2020 the MIDI Association published **MIDI 2.0**. Its core is **UMP** (Universal MIDI Packet):

- UMP is a packet format in four lengths, 4/8/12/16 bytes (32/64/96/128 bits). Of the first 32 bits, the **high 4 bits are the message type and the next 4 bits are the group number (Group 0–15)** — each group then contains 16 channels, so capacity expands from "16 channels" to "16 groups × 16 channels"; the concrete type encoding of each kind of message in each group is in the MIDI 2.0 spec text;
- UMP compatibly encapsulates MIDI 1.0 channel voice messages, and it also defines messages specific to MIDI 2.0 (higher-resolution control, per-note attributes, and so on);
- The **USB MIDI 2.0 class** (USB Device Class Definition for MIDI Devices 2.0) places the UMP stream on top of the **USB Audio Class 2.0 (UAC 2.0) descriptor framework**: the MIDIStreaming interface subclass is still 0x03, and data still travels on bulk endpoints, but the declared version is 2.0, and it can also provide a traditional MIDI 1.0 endpoint at the same time, so old and new hosts are both covered.

Engineering status: new keyboards/audio interfaces are starting to expose "a MIDI 1.0 port + a MIDI 2.0 port" at the same time, and host stacks (the Windows MIDI 2.0 service, Linux ALSA UMP support, the macOS CoreMIDI 2.0 API) are gradually filling in.

## 7. Typical device forms

| Device | USB form |
|---|---|
| MIDI keyboard / digital piano | MIDI class; if it has audio output it is composite with UAC; the panel often contains several Cable Numbers (multi-track) |
| Hardware synthesizer / sound module | MIDI class + AudioStreaming composite (MIDI receives commands, USB audio returns the sound) |
| DJ controller | MIDI (or HID) carries faders/platters, and UAC carries dual stereo channels; some models expose both MIDI and HID modes at once, and game/mapping software uses HID |
| MIDI interface box | 1-in, many-out DIN ports, extending CN with several Jack pairs |
| Drum machine / pad | Often a MIDI + HID composite (the pads are read directly by the DAW) |

## 8. Practical points

- Event packets are always 4-byte aligned: short messages are padded with 0, length information is read only from the CIN, and do not scan it as a byte stream.
- CN and the endpoint are two layers: one bulk endpoint can multiplex 16 CNs; routing is decided by the Jack/Element topology in the descriptors.
- A real-time message (0xF8 clock, 0xFE active sensing) can form a packet by itself in a single byte (CIN=0xF). At high rate, watch the latency ceiling brought by the bulk-endpoint polling interval.
- Homemade instrument firmware (such as Teensy, RP2040, ESP32-S3) that implements "interface 0 = audio control + interface 1 = MIDIStreaming" is driverless on every platform, and it is the most common route for DIY audio devices.

## Related nodes

- [../Audio-UAC/](../Audio-UAC/)（the audio class itself, the source of the MIDI class's descriptor framework）
- [../../10-树干-USB核心/06-四种传输类型.md]（bulk transfer）
- [../../10-树干-USB核心/07-描述符详解.md]（class-specific descriptors and the idea of topology modeling）
- [../HID-人机接口设备/00-HID概述与定位.md]（the sibling interface in composite devices such as a DJ controller）
- [06-WebUSB与厂商自定义类.md]（discussion of the alternative path for accessing MIDI inside a browser）
