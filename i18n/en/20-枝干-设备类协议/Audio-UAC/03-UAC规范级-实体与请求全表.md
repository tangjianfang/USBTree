---
title: "UAC Spec-Level Appendix: Full Tables of Entities, Requests, and Selectors"
layer: 枝干/设备类协议
section: Audio-UAC
doc-path: 20-枝干-设备类协议/Audio-UAC/03-UAC规范级-实体与请求全表.md
---
# UAC Spec-Level Appendix: Full Tables of Entities, Requests, and Selectors

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [UAC] → Appendix [spec-level quick reference]
> ⬆️ Parent: [00-UAC Overview.md](00-UAC概述.md)
> 📖 Data extracted from **UAC 1.0** (including Frmts10 audio data formats and Termt10 terminal types) and **UAC 2.0** (Audio20 final). The cache is at [../../80-参考资料/README.md](../../80-参考资料/README.md). Architecture narrative is in [01-UAC 1.0 in Detail.md](01-UAC1.0详解.md) / [02-UAC2 and UAC3.md](02-UAC2与UAC3.md); this article only holds numbers and fields.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  %% size: large — expanded from every second-level heading in this article
  root(("UAC spec-level appendix:<br/>entities<br/>full tables of requests and selectors"))
    Class-code crib
    UAC1 class-specific request-code table
    UAC1 control selectors
    UAC1 complete terminal-type table
    UAC1 preset format-type table
    UAC1 GET_STAT interrupt mechanism
    UAC2 CS_INTERFACE<br/>descriptor subtype table
    UAC2 class-specific request codes and addressing
    UAC2 entity control-selector table
    UAC2 other type codes
    UAC2 interrupt data messages
```

## 1. Class-code crib
> 🔍 Adversarial spot-check (evolve #20): the UAC2 CLOCK_SOURCE subtype=0x0A matches the Audio20 source text.


| Level | UAC1 | UAC2 |
|---|---|---|
| Interface class bInterfaceClass | AUDIO=0x01 | AUDIO=0x01 |
| Subclass | AUDIOCONTROL=0x01 / AUDIOSTREAMING=0x02 / MIDISTREAMING=0x03 | Same as left (undefined subclass=0x00) |
| Audio Function level (device descriptor) | — | AUDIO_FUNCTION=0xFF, subclass 0x00, protocol AF_VERSION_02_00=0x20 |

## 2. UAC1 class-specific request-code table (UAC1 §A.9, Table A-9, 11 in all)

| bRequest | Value | bmRequestType | Direction | Role |
|---|---|---|---|---|
| SET_CUR | 0x01 | 00100001b/00100010b (0x21/0x22) | OUT | Write the control's current value |
| SET_MIN | 0x02 | same as above | OUT | Write the minimum (rarely programmable) |
| SET_MAX | 0x03 | same as above | OUT | Write the maximum |
| SET_RES | 0x04 | same as above | OUT | Write the resolution (step) |
| SET_MEM | 0x05 | same as above | OUT | Write the entity memory space |
| GET_CUR | 0x81 | 10100001b/10100010b (0xA1/0xA2) | IN | Read the current value |
| GET_MIN | 0x82 | same as above | IN | Read the minimum |
| GET_MAX | 0x83 | same as above | IN | Read the maximum |
| GET_RES | 0x84 | same as above | IN | Read the step |
| GET_MEM | 0x85 | same as above | IN | Read the entity memory |
| GET_STAT | 0xFF | 10100001b/10100010b | IN | Read entity status (interrupt placeholder; see §7) |

Addressing rules (§5.2.1): the high byte of wValue = Control Selector (CS), the low byte = Channel Number (CN) (does a Mixer use output channel OCN×16+input ICN? In fact it is MCN; Mixer controls are a single column); the low byte of wIndex = interface number/endpoint number, the high byte = entity ID (Unit/Terminal ID; 0 when addressing the interface itself). Recipient 0x01 = interface (AudioControl or AudioStreaming), 0x02 = isochronous endpoint.

## 3. UAC1 control selectors (UAC1 §A.10)

**Terminal (A.10.1)**: `0x00 TE_CONTROL_UNDEFINED`, `0x01 COPY_PROTECT_CONTROL`.

**Feature Unit (A.10.2; the bmaControls bitmap index = the control number)**:

| Control number | Name | | Control number | Name |
|---|---|---|---|---|
| 0x00 | FU_CONTROL_UNDEFINED | | 0x06 | GRAPHIC_EQUALIZER_CONTROL |
| 0x01 | **MUTE** | | 0x07 | AUTOMATIC_GAIN |
| 0x02 | **VOLUME** | | 0x08 | DELAY |
| 0x03 | BASS | | 0x09 | BASS_BOOST |
| 0x04 | MID | | 0x0A | LOUDNESS |
| 0x05 | TREBLE | | 0x0B+ | Reserved (UAC1 has no 0x0B–0x0D) |

In the FU descriptor, each channel is 1 byte of bitmap: D0 = MUTE supported, D1 = VOLUME, … (that is, bit n of bmaControls corresponds to control number n); channel 0 is the master, followed by one byte per logical channel (§3.5.5 / Table 4-7).

**Processing Unit types (A.10.3)**:

| PU type | Selectors (values) |
|---|---|
| Up/Down-mix (UD) | UD_ENABLE 0x01, UD_MODE_SELECT 0x02 |
| Dolby Prologic (DP) | DP_ENABLE 0x01, DP_MODE_SELECT 0x02 |
| 3D Stereo Extender (3D) | 3D_ENABLE 0x01, SPACIOUSNESS 0x03 |
| Reverberation (RV) | RV_ENABLE 0x01, REVERB_LEVEL 0x02, REVERB_TIME 0x03, REVERB_FEEDBACK 0x04 |
| Chorus (CH) | CH_ENABLE 0x01, CHORUS_LEVEL 0x02, CHORUS_RATE 0x03, CHORUS_DEPTH 0x04 |
| Dynamic Range Compressor (DR) | DR_ENABLE 0x01, COMPRESSION_RATE 0x02, MAXAMPL 0x03, THRESHOLD 0x04, ATTACK_TIME 0x05, RELEASE_TIME 0x06 |

(For every type, 0x00 is *_CONTROL_UNDEFINED.)

**Extension Unit (A.10.4)**: `0x00 XU_CONTROL_UNDEFINED`, `0x01 XU_ENABLE_CONTROL`; the rest is vendor-defined.
**Endpoint (A.10.5, addressing an isochronous endpoint)**: `0x00 EP_CONTROL_UNDEFINED`, `0x01 SAMPLING_FREQ_CONTROL`, `0x02 PITCH_CONTROL`.

## 4. UAC1 complete terminal-type table (Termt10 §2, wTerminalType)

**USB terminals (0x01xx, Table 2-1)**: 0x0100 USB Undefined, 0x0101 **USB streaming** (the AS interface bTerminalLink points at it), 0x01FF USB vendor specific.

**Input terminals (0x02xx, Table 2-2)**: 0x0200 Undefined, 0x0201 Microphone, 0x0202 Desktop microphone, 0x0203 Personal microphone (headset/lavalier), 0x0204 Omni-directional microphone, 0x0205 Microphone array, 0x0206 Processing microphone array.

**Output terminals (0x03xx, Table 2-3)**: 0x0300 Undefined, 0x0301 Speaker, 0x0302 Headphones, 0x0303 Head Mounted Display Audio, 0x0304 Desktop speaker, 0x0305 Room speaker, 0x0306 Communication speaker, 0x0307 Low Frequency Effects Speaker (subwoofer).

**Bidirectional terminals (0x04xx, Table 2-4; paired IT/OT cross-link through bAssocTerminal)**: 0x0400 Undefined, 0x0401 Handset, 0x0402 Headset, 0x0403 Speakerphone (no echo cancellation), 0x0404 Echo-suppressing speakerphone, 0x0405 Echo-canceling speakerphone.

**Telephony terminals (0x05xx, Table 2-5, bidirectional)**: 0x0500 Undefined, 0x0501 Phone line (PSTN/ISDN/PBX), 0x0502 Telephone, 0x0503 Down Line Phone.

**External terminals (0x06xx, Table 2-6)**: 0x0600 Undefined, 0x0601 Analog connector, 0x0602 Digital audio interface, 0x0603 Line connector, 0x0604 Legacy audio connector, 0x0605 S/PDIF interface, 0x0606 1394 DA stream, 0x0607 1394 DV stream soundtrack.

**Embedded-function terminals (0x07xx, Table 2-7)**: 0x0700 Undefined, 0x0701 Level Calibration Noise Source (O), 0x0702 Equalization Noise (O), 0x0703 CD player (I), 0x0704–0x07xx Turntable, Tape, Tuner, Satellite, and other embedded sources (the rest of Termt10 §2.7).

## 5. UAC1 preset format-type table (Frmts10 §A.1, wFormatTag)

| Type | wFormatTag | Name | Type | wFormatTag | Name |
|---|---|---|---|---|---|
| I | 0x0000 | TYPE_I_UNDEFINED | III | 0x2000 | TYPE_III_UNDEFINED |
| I | 0x0001 | **PCM** (the Type I descriptor contains bNrChannels/tSubframeSize/bBitResolution/tSamFreq[]) | III | 0x2001 | IEC1937_AC-3 (non-audio payload travels in an IEC 60958 frame) |
| I | 0x0002 | PCM8 | III | 0x2002 | IEC1937_MPEG-1_Layer1 |
| I | 0x0003 | IEEE_FLOAT | III | 0x2003 | IEC1937_MPEG-1_Layer2/3 or MPEG-2_NOEXT |
| I | 0x0004 | ALAW | III | 0x2004 | IEC1937_MPEG-2_EXT |
| I | 0x0005 | MULAW | III | 0x2005 | IEC1937_MPEG-2_Layer1_LS |
| II | 0x1000 | TYPE_II_UNDEFINED (the descriptor carries wMaxBitRate/wSamplesPerFrame) | III | 0x2006 | IEC1937_MPEG-2_Layer2/3_LS |
| II | 0x1001 | MPEG | — | — | — |
| II | 0x1002 | AC-3 | — | — | — |

FORMAT_TYPE codes (bFormatType of the AS format descriptor, Frmts10 §A.2): 0x00 undefined, 0x01 TYPE_I, 0x02 TYPE_II, 0x03 TYPE_III. MPEG/AC-3-specific AS control selectors are in Frmts10 §A.3 (for example MPEG: MP_MPEG2_LAYER and others; AC-3: AS_MODE and others — look up the source text when needed; omitted here).

> The 0x8xxx range has no official preset values; vendor-defined formats use a WAVE_FORMAT_EXTENSIBLE-style GUID (undefined in UAC1; do not write a 0x8xxx number). The essence of Type III: disguise a non-PCM compressed stream as 16-bit PCM over IEC 60958 so the old isochronous mechanism can be used (Frmts10 §2.3).

## 6. UAC1 GET_STAT interrupt mechanism (UAC1 §5.2.4.2)

- UAC1 **has no** audio-control interrupt endpoint; status is polled through `GET_STAT (0xFF)`: bmRequestType=0xA1 (interface) / 0xA2 (endpoint), wValue=0, wIndex = entity ID + interface (or endpoint), Data = status message (left blank by the spec; it should currently return an empty packet or a short packet).

## 7. UAC2 CS_INTERFACE descriptor subtype table (UAC2 §A.9/A.10)

**AudioControl (AC) interface (A.9):**

| Subtype | Value | Subtype | Value |
|---|---|---|---|
| AC_DESCRIPTOR_UNDEFINED | 0x00 | EXTENSION_UNIT | 0x09 |
| HEADER | 0x01 | CLOCK_SOURCE | 0x0A |
| INPUT_TERMINAL | 0x02 | CLOCK_SELECTOR | 0x0B |
| OUTPUT_TERMINAL | 0x03 | CLOCK_MULTIPLIER | 0x0C |
| MIXER_UNIT | 0x04 | SAMPLE_RATE_CONVERTER | 0x0D |
| SELECTOR_UNIT | 0x05 | — | — |
| FEATURE_UNIT | 0x06 | — | — |
| EFFECT_UNIT | 0x07 | — | — |
| PROCESSING_UNIT | 0x08 | — | — |

**AudioStreaming (AS) interface (A.10)**: 0x00 AS_DESCRIPTOR_UNDEFINED, 0x01 AS_GENERAL, 0x02 FORMAT_TYPE, 0x03 ENCODER, 0x04 DECODER.

## 8. UAC2 class-specific request codes (A.14) and addressing

| bRequest | Value | bmRequestType | Description |
|---|---|---|---|
| CUR | 0x01 | SET: 0x21/0x22; GET: 0xA1/0xA2 | Current value (a single value). SET faces the control/endpoint; GET faces everything |
| RANGE | 0x02 | GET: 0xA1/0xA2 | Replaces UAC1 MIN/MAX/RES: returns wNumSubRanges plus each {MIN, MAX, RES} triple |
| MEM | 0x03 | SET: 0x21; GET: 0xA1 | Entity memory space (wValue = zero-based offset) |

- wValue = CS (high byte) + CN (low byte; master CN=0); the low byte of a Mixer control is MCN.
- wIndex = interface number (low) + entity ID (high); for an endpoint control the high byte is 0.
- Byte order: multi-byte UAC2 parameters are **little-endian** (the same as UAC1, but the RANGE layout is new in 2.0).
- Entity control capability is declared by the High Capability descriptor (bBitBitmapPerChannel and so on); there is no "per-attribute probe".

**RANGE parameter-block layout (§5.2.3)**: after `wNumSubRanges (2, LE)` comes one `{MIN, MAX, RES}` triple per group, with the same width as that control's CUR value — each CS_SAM_FREQ item is 4 bytes LE (for example {44100, 44100, 0} means a single point), and each FU_VOLUME item is 2 bytes. For a single-value control (such as MUTE), RANGE usually returns one group {0, 1, 0} or STALL; the host draws the set of selectable values from this.

**UAC1 → UAC2 request-migration crib**: SET_CUR/GET_CUR are kept; the three requests MIN/MAX/RES merge into RANGE; SET_MEM/GET_MEM → MEM; GET_STAT (0xFF) → interrupt-endpoint message (§10); new SET information is predeclared by the High Capability descriptor, and there is no longer a per-attribute GET probe.

**Value-width memo**: the CUR value of UAC1 endpoint SAMPLING_FREQ_CONTROL is **3 bytes LE** (control 0x01), and the FU_VOLUME CUR is 2 bytes (positive = gain, negative = attenuation; the step is given by GET_RES); the UAC2 CS_SAM_FREQ CUR is **4 bytes LE** — the classic pitfall when the two generations of the spec are mixed.

## 9. UAC2 entity control-selector table (A.17)

**Clock Source (A.17.1)**: `0x00 UNDEFINED`, `0x01 CS_SAM_FREQ_CONTROL` (CUR+RANGE), `0x02 CS_CLOCK_VALID_CONTROL` (read-only CUR: 0 = invalid, 1 = valid).

**Clock Selector (A.17.2)**: `0x00 UNDEFINED`, `0x01 CX_CLOCK_SELECTOR_CONTROL` (CUR: the 1-based index of the currently selected clock source).

**Clock Multiplier (A.17.3)**: `0x00 UNDEFINED`, `0x01 CM_NUMERATOR_CONTROL`, `0x02 CM_DENOMINATOR_CONTROL`.

**Terminal (A.17.4, common to IT/OT)**: 0x00 UNDEFINED, 0x01 TE_COPY_PROTECT, 0x02 TE_CONNECTOR, 0x03 TE_OVERLOAD, 0x04 TE_CLUSTER, 0x05 TE_UNDERFLOW, 0x06 TE_OVERFLOW, 0x07 TE_LATENCY.

**Mixer (A.17.5)**: 0x00 UNDEFINED, 0x01 MU_MIXER, 0x02 MU_CLUSTER, 0x03 MU_UNDERFLOW, 0x04 MU_OVERFLOW, 0x05 MU_LATENCY.

**Selector (A.17.6)**: 0x00 UNDEFINED, 0x01 SU_SELECTOR, 0x02 SU_LATENCY.

**Feature Unit (A.17.7, 0x00–0x10)**:

| Control number | Name | | Control number | Name |
|---|---|---|---|---|
| 0x00 | FU_CONTROL_UNDEFINED | | 0x09 | FU_BASS_BOOST |
| 0x01 | FU_MUTE | | 0x0A | FU_LOUDNESS |
| 0x02 | FU_VOLUME | | 0x0B | FU_INPUT_GAIN |
| 0x03 | FU_BASS | | 0x0C | FU_INPUT_GAIN_PAD |
| 0x04 | FU_MID | | 0x0D | FU_PHASE_INVERTER |
| 0x05 | FU_TREBLE | | 0x0E | FU_UNDERFLOW (read-only) |
| 0x06 | FU_GRAPHIC_EQUALIZER | | 0x0F | FU_OVERFLOW (read-only) |
| 0x07 | FU_AUTOMATIC_GAIN | | 0x10 | FU_LATENCY (read-only) |
| 0x08 | FU_DELAY | | — | — |

**Effect Unit (A.17.8, tables split by effect type)**: parametric EQ (PE): ENABLE 0x01, CENTERFREQ 0x02, QFACTOR 0x03, GAIN 0x04 (+UNDERFLOW/OVERFLOW/LATENCY 0x05–0x07); reverberation (RV): TYPE 0x02, LEVEL 0x03, TIME 0x04, FEEDBACK 0x05, PREDELAY 0x06, DENSITY 0x07, HIFREQ_ROLLOFF 0x08 (0x09–0x0B status); modulation delay (MD): BALANCE 0x02, RATE 0x03, DEPTH 0x04, TIME 0x05; dynamic range compression (DR): COMPRESSION_RATE 0x02, MAXAMPL 0x03, THRESHOLD 0x04, ATTACK 0x05, RELEASE 0x06. Effect type codes are in A.11 (PARAM_EQ_SECTION 0x01, REVERBERATION 0x02, MOD_DELAY 0x03, DYN_RANGE_COMP 0x04).

**Processing Unit (A.17.9)**: three types, Up/Down-mix (UD), Dolby Prologic (DP), and Stereo Extender (ST), each with ENABLE/MODE_SELECT plus status bits (UNDERFLOW/OVERFLOW/LATENCY). The value tables are in the A.17.9 source text.

**Extension Unit (A.17.10)**: only 0x00 UNDEFINED; the rest is vendor-defined.
**AudioStreaming interface (A.17.11)**: 0x00 UNDEFINED, 0x01 AS_VALID_ALT_CONTROL, 0x02 AS_ACT_ALT_CONTROL (read-only: the current alternate setting).

## 9b. Other UAC2 type codes (A.11–A.13, A.15, A.16)

**Effect Unit effect type wEffectType (A.11)**: 0x00 EFFECT_UNDEFINED, 0x01 PARAM_EQ_SECTION_EFFECT, 0x02 REVERBERATION_EFFECT, 0x03 MOD_DELAY_EFFECT, 0x04 DYN_RANGE_COMP_EFFECT (the wEffectType field of the Effect Unit descriptor decides which selector table from A.17.8 is used).

**Processing Unit process type wProcessType (A.12)**: 0x00 PROCESS_UNDEFINED, 0x01 UP/DOWNMIX_PROCESS, 0x02 DOLBY_PROLOGIC_PROCESS, 0x03 STEREO_EXTENDER_PROCESS.

**Endpoint descriptor subtypes (A.13)**: 0x00 DESCRIPTOR_UNDEFINED, 0x01 EP_GENERAL.

**Encoder types (A.15, AS ENCODER descriptor)**: 0x00 UNDEFINED, 0x01 OTHER, 0x02 MPEG, 0x03 AC-3, 0x04 WMA, 0x05 DTS; **decoder types (A.16, AS DECODER descriptor)**: 0x00 UNDEFINED, 0x01 OTHER, 0x02 MPEG, 0x03 AC-3, 0x04 WMA, 0x05 DTS.

## 10. UAC2 interrupt data message (§6.1, Table 6-1, fixed at 6 bytes)

| Offset | Field | Value |
|---|---|---|
| 0 | bInfo | D0: 0 = class-specific / 1 = vendor-defined; D1: 0 = from an entity inside the interface / 1 = from an endpoint; D7..2 reserved |
| 1 | bAttribute | The attribute that triggered the interrupt: 0x01 CUR / 0x02 RANGE / 0x03 MEM |
| 2 | wValue | CS (high) + CN or MCN (low); for MEM it is a zero-based offset, and offset 0 means "changes in several places; look up everything" |
| 4 | wIndex | Entity ID or 0 (high) + interface number/endpoint number (low) |

Key points: edge-triggered, no host acknowledgement is needed to clear it; the interrupt only notifies, and the details are fetched back with a GET request; when no interrupt is pending the endpoint NAKs. The UAC1 counterpart is GET_STAT polling (§6); the two generations' mechanisms are completely different.

## Related nodes

- Parent sub-branch: [00-UAC Overview.md](00-UAC概述.md); implementation: [01-UAC 1.0 in Detail.md](01-UAC1.0详解.md) / [02-UAC2 and UAC3.md](02-UAC2与UAC3.md)
- Source-text cache: [../../80-参考资料/README.md](../../80-参考资料/README.md) (UAC-1.0.pdf, UAC-1.0-Formats.pdf, UAC-1.0-Terminals.pdf, UAC-2.0-final.zip)
