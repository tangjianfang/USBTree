---
title: "A2DP Codecs and AVDTP Parameters (SBC/AAC bit fields, vendor codecs, delay reporting)"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/15-A2DP编解码与AVDTP参数.md
---
# A2DP Codecs and AVDTP Parameters (SBC/AAC bit fields, vendor codecs, delay reporting)

> 🌳 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [15 A2DP codecs and AVDTP parameters]
> This page is the specification-level deepening of chapter 5 (A2DP) of [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md): it covers only "how the signaling goes, and how the parameter bits are filled".
> Cached specification text: [../../80-参考资料/bluetooth/A2DP-1.4.1.pdf](../../80-参考资料/bluetooth/A2DP-1.4.1.pdf) (2025-06-30 edition, including the full SBC/MPEG/AAC codec interoperability tables); the codec information-element format is also in AVDTP specification §8.21.5, and the text is in [../../80-参考资料/bluetooth/AVDTP-1.3.pdf](../../80-参考资料/bluetooth/AVDTP-1.3.pdf). Cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)
> Upstream foundation: [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md), [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md)

## 1. AVDTP: three channels and one signaling set

AVDTP (Audio/Video Distribution Transport Protocol, L2CAP PSM **0x0019**) runs at most three kinds of L2CAP channel between the SRC (source, the phone) and the SNK (sink, the headphones):

| Channel | PSM | Use |
|---|---|---|
| Signaling channel | 0x0019 (fixed) | Every command-response pair of Discover / configuration / starting and stopping the stream; one pair of devices has only one |
| Media channel | Dynamically allocated | Established after OPEN; carries RTP-style media packets (version / sequence number / timestamp / SSRC header + coded payload) |
| Recovery / reporting channel | Dynamically allocated (optional) | Recovery (lost-packet retransmission, needs a capability negotiation) / Reporting (timestamp reports); Content Protection (SCMS-T content protection) is also hung on the media channel as capabilities are negotiated |

The signaling command set (Signal Identifier, command/response pairs; values from AVDTP 1.3 Table 8.6, cached AVDTP-1.3.pdf):

| Code | Command | Role |
|---|---|---|
| 0x01 | DISCOVER | List every SEP (Stream Endpoint) on the peer |
| 0x02 / 0x0C | GET_CAPABILITIES / GET_ALL_CAPABILITIES | Fetch a SEP's service capabilities (the latter includes vendor-extended capabilities) |
| 0x03 | SET_CONFIGURATION | Select a SEP and fill in the codec parameters (Codec Specific Information Elements) → enter Configured |
| 0x04 | GET_CONFIGURATION | Read back the current configuration |
| 0x05 | RECONFIGURE | Change only the codec parameters in the middle of a stream (for example lower the bitpool; do not touch the transport channel) |
| 0x06 / 0x08 | OPEN / CLOSE | Establish / tear down the media (and recovery, reporting) channels |
| 0x07 / 0x09 | START / SUSPEND | Start/stop the stream (the RTP stream still exists, but packet sending pauses) |
| 0x0A | ABORT | Force a return to IDLE from any state |
| 0x0B | SECURITY_CONTROL | Exchange the authentication payload of content protection (SCMS-T) |
| 0x0D | DELAY_REPORT | The SNK reports link delay (from AVDTP 1.3; see section 8) |

```mermaid
sequenceDiagram
    autonumber
    participant S as SRC (phone)
    participant K as SNK (headphones)
    Note over S,K: After the ACL is up, the SRC initiates L2CAP → PSM 0x0019 (signaling channel)
    S->>K: DISCOVER
    K-->>S: SEP list (SEP_ID + media type audio + TSEP=SNK)
    S->>K: GET_ALL_CAPABILITIES(SEP#35;1)
    K-->>S: Service capabilities: Media Codec (SBC 44.1/48k,<br/>JS, bitpool 2–53…) + Delay Reporting
    S->>K: SET_CONFIGURATION(SEP#35;1): Media Codec (SBC, 44.1k, JS, 8sub,<br/>blk16, Loudness, min2/max53) + Media Transport + Delay Reporting
    K-->>S: OK → SEP enters Configured
    S->>K: OPEN
    K-->>S: OK (a dynamic-PSM media channel is established)
    S->>K: START
    S->>K: Media channel: RTP header + SBC frame stream (128 samples per frame)
    Note over S,K: Low battery / track change: SUSPEND ↔ START; change bitrate: RECONFIGURE (the stream need not be torn down)
    S->>K: CLOSE / ABORT
```

## 2. SEP and TSEP: the "socket" of a codec instance

- **SEP (Stream Endpoint)**: a configurable stream endpoint a device exposes to the peer. One codec instance corresponds to one SEP; each SEP returned by `DISCOVER` carries a SEP_ID (6 bits). A codec such as ATRAC that is "one SEP per version" (A2DP 1.4.1 §4.6.2.1) needs several SEPs if several versions are supported.
- **TSEP (Type of SEP, from AVDTP 1.3)**: 0x00=SRC (can send a stream), 0x01=SNK (can receive a stream) — a dual-mode/relay device's SEP table marks the direction explicitly, the prototype of "role discovery" before LE Audio.
- Stream state machine: IDLE → Configured → Open → Streaming (SUSPEND/START go back and forth; CLOSE/ABORT fall back).
- When the Multiplexing capability is not enabled, one pair of devices has only one transport session at a time (one set of media channels). Concurrent dual codecs require the multiplexing capability — real devices almost never turn it on.

## 3. Service-capability categories (what GET_ALL_CAPABILITIES returns)

| Category code | Name | Contents |
|---|---|---|
| 0x01 | Media Transport | Basic transport capability (almost always present) |
| 0x02 | Reporting | Reporting channel |
| 0x03 | Recovery | Lost-packet recovery window parameters |
| 0x04 | Content Protection | For example SCMS-T (a DRM flag) |
| 0x05 | Header Compression | RTP header compression |
| 0x06 | Multiplexing | Multi-session multiplexing |
| 0x07 | Media Codec | Media type + **Audio Codec Type** + codec information elements (the subject of this page) |
| 0x08 | Delay Reporting | Added in AVDTP 1.3; only an SNK declares it |

Audio Codec Type values (Bluetooth Assigned Numbers): **0x00 SBC, 0x01 MPEG-1,2 Audio, 0x02 MPEG-2,4 AAC, 0x03 ATRAC family, 0xFF vendor specific**. A capability query may set several bits (a one-hot bitmap); `SET_CONFIGURATION` **allows only one bit** in each field (A2DP 1.4.1 §4.3.2 states this plainly).

## 4. SBC bit-level table (the mandatory codec, A2DP 1.4.1 §4.3 + Figure 4.1)

The codec information element is **4 bytes**:

| Position | Field | Values |
|---|---|---|
| Octet0 b7..b4 | Sampling frequency | b7=16k, b6=32k, b5=**44.1k**, b4=**48k** (SNK mandatory 44.1/48; SRC at least one of them) |
| Octet0 b3..b0 | Channel mode | b3=MONO, b2=DUAL, b1=STEREO, b0=**JOINT STEREO** (all mandatory for an SNK) |
| Octet1 b7..b4 | Block length | b7=4, b6=8, b5=12, b4=**16** (all mandatory on both sides) |
| Octet1 b3..b2 | Number of subbands | b3=4, b2=**8** (an SRC must support 8) |
| Octet1 b1..b0 | Allocation method | b1=SNR, b0=**LOUDNESS** (an SRC supports at least Loudness) |
| Octet2 | Minimum bitpool | Independent 8-bit UiMsbf: **legal range 2–250** |
| Octet3 | Maximum bitpool | Same as above; an SNK must support at least 2 up to the "High Quality bitpool" (the table below); a capability query means "the allowed interval", a configuration means "the value the INT wants to use" |

The most common SBC configuration on the live network is `21 15 02 35` (the BlueZ default) — read back byte by byte: 0x21=44.1k+Joint Stereo, 0x15=block 16+8 subbands+Loudness, min bitpool=2, max bitpool=53.

Key rules (A2DP 1.4.1 §4.3.2.7/§4.3.4): bitrate ceilings **320 kb/s mono, 512 kb/s two-channel**; the bitpool may be changed dynamically during a stream (no SUSPEND required); other parameter changes go through RECONFIGURE / the GAVDP flow.

**Recommended parameter tiers (Table 4.7, block=16, subbands=8, Loudness)** — the official source of "328/345 kbps high quality":
> 🔍 Adversarial spot-check (evolve #27): Table 4.7 bitpool 53/51 and 328/345 kb/s were compared value by value with the cached A2DP 1.4.1 text and match.


| Tier | Mode | Sample rate | bitpool | Frame length (bytes) | Bitrate |
|---|---|---|---|---|---|
| Middle Quality | Mono | 44.1k / 48k | 19 / 18 | 46 / 44 | 127 / 132 kb/s |
| Middle Quality | Joint Stereo | 44.1k / 48k | 35 / 33 | 83 / 79 | 229 / 237 kb/s |
| **High Quality** | Mono | 44.1k / 48k | 31 / 29 | 70 / 66 | 193 / 198 kb/s |
| **High Quality** | **Joint Stereo** | **44.1k** | **53** | **119** | **328 kb/s** |
| **High Quality** | **Joint Stereo** | **48k** | **51** | **115** | **345 kb/s** |

Engineering shorthand: an 8-subband JS frame length = 4 + 8 + ceil((8 + block length×bitpool)/8), and a frame contains block length×subbands=128 samples; frame length × frame rate × 8 is the bitrate. The common ceiling on real devices is bitpool 53 (many headphones advertise max bitpool as 53). The community "**SBC-XQ**" trick is to let the SRC go past 53 to a larger bitpool the peer can actually decode (for example 76 → 512 kb/s; the SNK's mandatory requirement at 512 kb/s is in the interoperability clauses of older A2DP versions) — interoperability is not guaranteed; it is a grey optimization.

## 5. AAC bit-level table (optional codec, A2DP 1.4.1 §4.5 + Figure 4.5)

The codec information element is **8 bytes**. Note: **A2DP 1.4.1 (2025) rearranged the bit fields**, while devices on the live network interoperate on the 1.3 layout — the two editions side by side (the 1.3 column is the Android/BlueZ implementation convention; specification detail is in the specification):

| Field | A2DP 1.3 (the deployed baseline) | A2DP 1.4.1 (cached specification Tables 4.14–4.20) |
|---|---|---|
| Object Type (Octet0) |
> 🔍 Adversarial spot-check (evolve #42): the Object Type bit-field description matches A2DP 1.4.1 original §4.5.2.1 (the 1.3/1.4.1 differences are shown side by side in the table).
 b7=**MPEG-2 AAC LC (mandatory)**, b6=MPEG-4 LC, b5=MPEG-4 SBR, b4=MPEG-4 LD | b7=MPEG-2 LC (mandatory), b6=MPEG-4 LC, b5=LTP, b4=scalable, b3=HE-AAC and other extensions; **b0=MPEG-D DRC** (added; may be set to 1 only when MPEG-2 LC is not supported) |
| Sampling frequency (16-bit bitmap, Octet1–2) | 0x8000=8k, …, 0x0100=44.1k, 0x0080=48k, …, 0x0010=96k | Same layout: Octet1 b7..b0=8k/11.025k/12k/16k/22.05k/24k/32k/44.1k, Octet2 b7..b4=48k/64k/88.2k/96k (SNK mandatory 44.1/48) |
| Channels (Octet2) | b1=1 channel, b0=2 channels | **Rearranged**: b3=1ch, b2=2ch, b1=5.1, b0=7.1 (multi-channel added; SNK mandatory 1/2ch) |
| VBR | The top bit of the same field as the bitrate | Octet3 b7=VBR (an SNK must support VBR) |
| Bitrate | 23-bit UiMsbf, unit b/s; CBR = average bitrate, VBR = peak bitrate per frame; 0 = unknown | Octet3 b6..b0 + Octet4 + Octet5, 23-bit UiMsbf, same meaning as the left |
| The rest | Reserved | Octet6–7 reserved |

Payload format: MPEG-4 **LATM** (muxConfigPresent=1). When sending MPEG-2 AAC LC, the SRC must first rewrite the codec information into MPEG-4 LC and then pack it (required by the text of A2DP 1.4.1 §4.5.4). The Apple ecosystem uses AAC heavily (a typical SBR+LC combination, VBR), which is the specification-level reason "AAC is clearly better than SBC on an iPhone".

An AAC configuration built on the 1.3 layout, as a teaching example: `80 01 01 04 E2 00 00 00` = MPEG-2 AAC LC (0x80) + 44.1 kHz (0x0100) + 2 channels (0x01) + CBR 320 000 b/s (0x04E200) + reserved zeros. In a capture, these 8 bytes quickly check whether the two ends agree on byte order and field layout.

## 6. MPEG-1,2 Audio (MP3) parameter outline (optional codec, A2DP 1.4.1 §4.4)

The information element is **4 bytes**:

| Position | Field | Values |
|---|---|---|
| Octet0 b7..b5 | Layer | b7=Layer I, b6=Layer II, b5=Layer III (mp3; each side at least one) |
| Octet0 b4 | CRC protection | Mandatory for an SNK, optional for an SRC |
| Octet0 b3..b0 | Channel mode | Mono/Dual/Stereo/Joint Stereo bitmap |
| Octet1 b5..b0 | Sample rate | 16k/22.05k/24k/32k/44.1k/48k (SNK mandatory 44.1/48) |
| Octet1 MPF bit | Payload format | MPF-1 mandatory; MPF-2 (Layer III error-resilient encapsulation) optional; set to 1 means supported (bit position in specification Figure 4.4) |
| Octet2 b7 | VBR | Mandatory for an SNK, optional for an SRC; when set, the bitrate-index field is ignored |
| Octet2 b6..b0 + Octet3 | Bitrate-index bitmap | One bit per MP3 frame-header bitrate index ('1111' free format is not used; MPEG-1 Layer II has "bitrate × channel" combination limits, see its specification §2.4.2.3) |

MP3 was the earliest SIG optional codec besides SBC. It has basically been replaced by AAC; seeing it in a capture means an old device.

## 7. Vendor codecs: the registration mechanism and public parameters

The mechanism (A2DP §4.2.3/§4.7): Audio Codec Type = **0xFF (Vendor Specific)**, and the codec information element starts with **Vendor ID (Bluetooth Company ID) + Vendor Codec ID**. The parameter format after that is up to the vendor. If the peer recognizes that pair of IDs in GET_ALL_CAPABILITIES, it can be selected in SET_CONFIGURATION; the media-packet format is also defined by the vendor. Common vendor-codec parameters (**all from vendor public material, not SIG specification values**):

| Codec | Vendor | Public parameters | Notes |
|---|---|---|---|
| aptX (classic) | APT/Qualcomm | 16-bit, 44.1/48 kHz, 352/384 kb/s fixed (4:1 ADPCM) | Patent licensing; latency lower than SBC |
| aptX HD | Qualcomm | 24-bit/48 kHz, 576 kb/s fixed | The high-bitrate edition of aptX |
| aptX Adaptive | Qualcomm | Up to 24-bit/96 kHz; about 279–420 kb/s, dynamically adaptive | Bitrate and quantization adjusted dynamically by RF/content; latency is dynamic too |
| LDAC | Sony | Up to 96 kHz/24-bit; three tiers 330/660/990 kb/s + adaptive | The Hi-Res Audio Wireless certification route; integrated in AOSP since Android 8 |
| LHDC (HWA alliance) | Savitech/Hi-Res alliance | Up to 96 kHz/24-bit, on the order of 900 kb/s (LHDC 3.0/4.0/5.0 raises it generation by generation) | Used by Huawei and others; the certification system is independent |
| Samsung Seamless (formerly Scalable) | Samsung | About 88.2–303 kb/s adaptive (the officially published range) | Samsung's own closed headphone/phone ecosystem |

The vendor-codec interoperability matrix is decided entirely by the license list: the codec list available on the same pair of headphones can be completely different on a Xiaomi, Sony, or Apple phone — that is the consequence of the "capability intersection" logic before SET_CONFIGURATION.

## 8. Delay reporting and absolute volume: the experience patches of the 1.3/1.4 era

```mermaid
sequenceDiagram
    autonumber
    participant S as SRC (phone, playing video)
    participant K as SNK (headphones)
    Note over S,K: The headphones find that their buffer/decode delay changed by ≥ a threshold (or when the stream starts)
    K->>S: Signaling channel: DELAY_REPORT<br/>(delay value, unit 0.1 ms, UiMsbf)
    Note over S: The phone moves the video-track sync point later, for "lip sync" (the video app + the BT stack working together)
    participant T as TG (headphone AVRCP Target)
    S->>T: AVRCP REGISTER_NOTIFICATION(VOLUME_CHANGED)
    T-->>S: VOLUME_CHANGED (absolute volume 0–127)
    S->>T: SET_ABSOLUTE_VOLUME(0x5A)
    Note over S,T: From AVRCP 1.4, absolute volume joins "headphone knob = phone volume bar"
```

- **DELAY_REPORT (AVDTP 1.3)**: only an SNK that declared the Delay Reporting capability (service category 0x08) sends it. The phone calibrates A/V sync from it — the historical leftover of Bluetooth headphones whose video lips do not match, converged by this.
- **Absolute volume (AVRCP 1.4)**: range 0x00–0x7F; it runs independently of A2DP on AVCTP (PSM 0x0017). The two stand against the bare A2DP era before 1.3, when "headphones could only do relative volume, and video was never in sync".

## 9. How a dual-mode headphone chooses an audio path

A dual-mode (BR/EDR + LE) headphone now faces two audio pipelines: classic A2DP (this page) and LE Audio (LC3 + CIS; see [09 LE Audio and LC3](09-LEAudio与LC3.md)). The choice happens between **phone-side stack policy and headphone-side capability advertising**:

| Step | Classic A2DP path | LE Audio path | Who decides |
|---|---|---|---|
| Capability discovery | SDP looks up the A2DP SNK record + AVDTP capabilities | GATT reads PACS (publishable codec capabilities) / ASCS (SEP) | Both sides |
| Codec | SBC/AAC/vendor (bit level above) | LC3 (mandatory) + vendor extensions | Capability intersection |
| Transport | ACL + AVDTP media channel (RTP) | CIS/ISO stream (can be multi-stream, left and right separated) | Topology |
| Voice | Switch to HFP eSCO (CVSD/mSBC) | TMAP call (LC3-SWB); the link is not switched | Scenario |
| Typical fallback chain | — | LE Audio unavailable/unstable → fall back to A2DP automatically | Platform policy |

Engineering-policy points: ① a call outranks media — even if an old platform is playing music over LE Audio, an incoming call still pulls up an HFP link (two links coexist and are arbitrated); ② phone platforms generally "prefer LE Audio when it is available", but the vendor-codec premium (the high bitrate of LDAC/aptX Adaptive) is still why the classic path stays; ③ the private left/right channel of TWS is often implemented on a vendor proprietary 2.4G protocol, and the phone sees only a single-ear "proxy". The A2DP bit-level parameters (especially the bitpool ceiling) are decided by the proxy earbud — that is why the SBC max bitpool captured from different TWS products differs so much.

## 10. A capture-debugging checklist (engineering)

A2DP stream-setup failures, ordered by how often they occur. Checking each one against the bit-level tables in this page locates it:

| Symptom | Common root cause |
|---|---|
| SET_CONFIGURATION is rejected | The parameters do not match the GET_CAPABILITIES intersection: some field has several bits set (a capability response may set several bits; a configuration request allows only one, the rule in section 3); or the object-type bit / sample-rate bit / channel bit is in the wrong field (AAC especially, the two layouts in section 5) |
| Connects but silent | The media-channel RTP header does not match the codec information element (for example the actual SBC bitpool does not match the advertised max); or the SNK only declared Delay Reporting and the SRC stuffed it into SET_CONFIGURATION as a required capability |
| Only one ear / stuttering | Packets are dropped because the Recovery capability was not negotiated; eSCO (HFP) and ACL contend for slots |
| AAC works on Android and not on a particular headphone | Vendors disagree on the Object Type bits (MPEG-2 LC vs MPEG-4 SBR) and the channel bits — compare the two ends' IEs with the example bytes in section 5 |
| Volume keys are not in sync | The peer's AVRCP is < 1.4, so absolute volume does not exist; fall back to a relative-volume policy |
| Video lips are badly out of sync | The SNK does not support Delay Reporting (a stack from before AVDTP 1.3); only a platform static-delay estimate is available |

On the tool side: the Configuration Object of `AVDTP_SET_CONFIGURATION_CMD` in an HCI log translates directly against the byte tables in sections 4–6. Community online tools can parse SBC/AAC information elements automatically (btcodecs-class parsers, public material).

## Related nodes

- Upstream: [11 Classic Bluetooth profiles in detail](11-经典蓝牙Profile详解.md) (overview of A2DP/AVRCP/HFP; this page deepens chapter 5), [08 Classic Bluetooth and BLE compared](08-经典蓝牙与BLE对比.md)
- Where it evolves: [09 LE Audio and LC3](09-LEAudio与LC3.md) (LC3/CIS/TMAP — the other end of the dual-mode strategy)
- The base: [01 Bluetooth architecture and HCI](01-蓝牙体系架构与HCI.md), [02 Link layer and physical layer](02-链路层与物理层.md) (ACL/eSCO/CIS channel capability)
- USB-side comparison group: [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md), [../../20 device-class protocols / other classes / 10 Audio/video device class in detail](../../20-枝干-设备类协议/其他设备类/10-AV设备类详解.md) (the other audio/video class, in the wired world)
- Cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)
