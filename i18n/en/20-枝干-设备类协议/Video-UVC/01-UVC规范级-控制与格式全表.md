---
title: "UVC Spec-Level Appendix: Full Tables of Control Selectors, Request Codes, and Formats"
layer: 枝干/设备类协议
section: Video-UVC
doc-path: 20-枝干-设备类协议/Video-UVC/01-UVC规范级-控制与格式全表.md
---
# UVC Spec-Level Appendix: Full Tables of Control Selectors, Request Codes, and Formats

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [UVC] → Appendix [spec-level quick reference]
> ⬆️ Parent: [00-UVC in Detail.md](00-UVC详解.md)
> 📖 Every value is extracted from the **UVC 1.5 Class specification** (Appendix A code tables, §2.4.2 status interrupts, §4 control requests) and the **UVC 1.5 Payload white papers** (Uncompressed/MJPEG/H.264/Frame-Based). The cache is at [../../80-参考资料/README.md](../../80-参考资料/README.md). The device model and enumeration narrative are in the detail article; this article only holds numbers.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  %% size: large — expanded from every second-level heading in this article
  root(("UVC spec-level appendix:<br/>control selectors<br/>full tables of request codes and formats"))
    Class codes<br/>subclasses and descriptor subtypes
    Class-specific request codes
    VC interface control selectors
    Camera Terminal<br/>full control-selector table
    Processing Unit<br/>full control-selector table
    Encoding Unit<br/>full control-selector table
    Selector / Extension<br/>Unit control framework
    VS interface full control-selector table
    Status-interrupt packet structure
    VS_STREAM_ERROR_CODE<br/>value table
    Common uncompressed-format GUID table
    Format/frame descriptor difference comparison
```

## 1. Class codes, subclasses, and descriptor subtypes (UVC 1.5 Appendix A.1–A.7)
> 🔍 Adversarial spot-check (evolve #20): VS_PROBE_CONTROL=0x01 and VS_COMMIT_CONTROL=0x02 (Table A-16) match the UVC 1.5 source text.


| Code name | Value | Use |
|---|---|---|
| CC_VIDEO | 0x0E | Interface class code (bInterfaceClass) |
| SC_UNDEFINED / SC_VIDEOCONTROL / SC_VIDEOSTREAMING / SC_VIDEO_INTERFACE_COLLECTION | 0x00 / 0x01 / 0x02 / 0x03 | Subclass codes (A.2) |
| PC_PROTOCOL_UNDEFINED / PC_PROTOCOL_15 | 0x00 / 0x01 | bInterfaceProtocol (a 1.5 device should be 0x01) (A.3) |
| CS_UNDEFINED / CS_DEVICE / CS_CONFIGURATION / CS_STRING / CS_INTERFACE / CS_ENDPOINT | 0x20 / 0x21 / 0x22 / 0x23 / 0x24 / 0x25 | Class-specific descriptor types (A.4) |

**VC interface descriptor subtypes (A.5):** `0x00 VC_DESCRIPTOR_UNDEFINED`, `0x01 VC_HEADER`, `0x02 VC_INPUT_TERMINAL`, `0x03 VC_OUTPUT_TERMINAL`, `0x04 VC_SELECTOR_UNIT`, `0x05 VC_PROCESSING_UNIT`, `0x06 VC_EXTENSION_UNIT`, `0x07 VC_ENCODING_UNIT`.

**VS interface descriptor subtypes (A.6):**

| Subtype | Value | Subtype | Value |
|---|---|---|---|
| VS_UNDEFINED | 0x00 | VS_FORMAT_DV | 0x0C |
| VS_INPUT_HEADER | 0x01 | VS_COLORFORMAT | 0x0D |
| VS_OUTPUT_HEADER | 0x02 | Reserved | 0x0E / 0x0F |
| VS_STILL_IMAGE_FRAME | 0x03 | VS_FORMAT_FRAME_BASED | 0x10 |
| VS_FORMAT_UNCOMPRESSED | 0x04 | VS_FRAME_FRAME_BASED | 0x11 |
| VS_FRAME_UNCOMPRESSED | 0x05 | VS_FORMAT_STREAM_BASED | 0x12 |
| VS_FORMAT_MJPEG | 0x06 | VS_FORMAT_H264 | 0x13 |
| VS_FRAME_MJPEG | 0x07 | VS_FRAME_H264 | 0x14 |
| Reserved | 0x08 / 0x09 | VS_FORMAT_H264_SIMULCAST | 0x15 |
| VS_FORMAT_MPEG2TS | 0x0A | VS_FORMAT_VP8 / VS_FRAME_VP8 / VS_FORMAT_VP8_SIMULCAST | 0x16 / 0x17 / 0x18 |
| Reserved | 0x0B | — | — |

**VS endpoint descriptor subtypes (A.7):** `0x00 EP_UNDEFINED`, `0x01 EP_GENERAL`, `0x02 EP_ENDPOINT`, `0x03 EP_INTERRUPT`.

## 2. Class-specific request codes (A.8; bmRequestType: SET=0x21/0x22, GET=0xA1/0xA2)

| Request code | Value | Request code | Value |
|---|---|---|---|
| RC_UNDEFINED | 0x00 | GET_CUR | 0x81 |
| SET_CUR | 0x01 | GET_MIN | 0x82 |
| SET_CUR_ALL | 0x11 | GET_MAX | 0x83 |
| — | — | GET_RES | 0x84 |
| — | — | GET_LEN | 0x85 |
| — | — | GET_INFO | 0x86 |
| — | — | GET_DEF | 0x87 |
| — | — | GET_CUR_ALL / GET_MIN_ALL / GET_MAX_ALL / GET_RES_ALL / GET_DEF_ALL | 0x91 / 0x92 / 0x93 / 0x94 / 0x97 |

Addressing rules (§4.1):

- High byte of wValue = Control Selector (CS); low byte = channel number inside the Unit/Terminal (usually 0).
- Low byte of wIndex = interface number or endpoint number; high byte = **entity ID** (bUnitID/bTerminalID; fill 0 when addressing the interface itself).
- SET supports only the CUR attribute; GET can take CUR/MIN/MAX/RES/LEN/INFO/DEF.
- bmRequestType: control interface `0x21/0xA1`; VS interface `0x21/0xA1`; VS data endpoint `0x22/0xA2`.

**GET_INFO capability bits (Table 4-3)**: D0 = supports GET, D1 = supports SET (capability bits); D2 = disabled because of auto mode, D5 = disabled because it is incompatible with the Commit state (status bits); D3 = Autoupdate control, D4 = asynchronous control (capability bits); D6–D7 reserved. A device that supports D2/D5 must have status-interrupt capability (D3=1).

## 3. VC interface control selectors (A.9.1)

| Selector | Value |
|---|---|
| VC_CONTROL_UNDEFINED | 0x00 |
| VC_VIDEO_POWER_MODE_CONTROL | 0x01 |
| VC_REQUEST_ERROR_CODE_CONTROL | 0x02 |
| Reserved | 0x03 |

`VC_REQUEST_ERROR_CODE_CONTROL` (GET_CUR, 1 byte) returns the originating unit/terminal ID of the previous failed request; it is 0 when there is no error (§4.2.1). VC_VIDEO_POWER_MODE is SET_CUR/GET_CUR only (0 = suspended, 1 = running).

## 4. Camera Terminal full control-selector table (A.9.4; high byte of wValue = CS, entity = input terminal)

| Selector | Value | Typical request set |
|---|---|---|
| CT_CONTROL_UNDEFINED | 0x00 | — |
| CT_SCANNING_MODE_CONTROL | 0x01 | GET_CUR/MIN/MAX/RES/DEF/INFO, SET_CUR |
| CT_AE_MODE_CONTROL | 0x02 | Same as above (bitmap: D0 manual, D1 aperture priority, D2 shutter priority, D3 auto) |
| CT_AE_PRIORITY_CONTROL | 0x03 | Same as above |
| CT_EXPOSURE_TIME_ABSOLUTE_CONTROL | 0x04 | Same as above (unit 100 µs) |
| CT_EXPOSURE_TIME_RELATIVE_CONTROL | 0x05 | Same as above |
| CT_FOCUS_ABSOLUTE_CONTROL | 0x06 | Same as above |
| CT_FOCUS_RELATIVE_CONTROL | 0x07 | Same as above (+ a GET_SPEED-class extension, D0–D2 direction bits) |
| CT_FOCUS_AUTO_CONTROL | 0x08 | Same as above (0/1 switch) |
| CT_IRIS_ABSOLUTE_CONTROL | 0x09 | Same as above (f-number ×100) |
| CT_IRIS_RELATIVE_CONTROL | 0x0A | Same as above |
| CT_ZOOM_ABSOLUTE_CONTROL | 0x0B | Same as above (focal length ×100 mm) |
| CT_ZOOM_RELATIVE_CONTROL | 0x0C | Same as above |
| CT_PANTILT_ABSOLUTE_CONTROL | 0x0D | Same as above (8 bytes: Pan 4B + Tilt 4B, angle ×0.1°) |
| CT_PANTILT_RELATIVE_CONTROL | 0x0E | Same as above |
| CT_ROLL_ABSOLUTE_CONTROL | 0x0F | Same as above |
| CT_ROLL_RELATIVE_CONTROL | 0x10 | Same as above |
| CT_PRIVACY_CONTROL | 0x11 | Same as above (0/1 shuttered) |
| CT_FOCUS_SIMPLE_CONTROL | 0x12 | Same as above |
| CT_WINDOW_CONTROL | 0x13 | Same as above (32-byte window structure) |
| CT_REGION_OF_INTEREST_CONTROL | 0x14 | Same as above (ROI setting) |

> The request set "same as above" is the common framework of each control in §4.2.2.1: SET_CUR + GET_CUR/MIN/MAX/RES/DEF/INFO; a few controls have extra fields (such as SPEED on a relative control). Take the §4.2.2.1 source text as authoritative.

## 5. Processing Unit full control-selector table (A.9.5, PU_* 0x00–0x13)

| Selector | Value | Selector | Value |
|---|---|---|---|
| PU_CONTROL_UNDEFINED | 0x00 | PU_WHITE_BALANCE_COMPONENT_CONTROL | 0x0C |
| PU_BACKLIGHT_COMPENSATION_CONTROL | 0x01 | PU_WHITE_BALANCE_COMPONENT_AUTO_CONTROL | 0x0D |
| PU_BRIGHTNESS_CONTROL | 0x02 | PU_DIGITAL_MULTIPLIER_CONTROL | 0x0E |
| PU_CONTRAST_CONTROL | 0x03 | PU_DIGITAL_MULTIPLIER_LIMIT_CONTROL | 0x0F |
| PU_GAIN_CONTROL | 0x04 | PU_HUE_AUTO_CONTROL | 0x10 |
| PU_POWER_LINE_FREQUENCY_CONTROL | 0x05 | PU_ANALOG_VIDEO_STANDARD_CONTROL | 0x11 |
| PU_HUE_CONTROL | 0x06 | PU_ANALOG_LOCK_STATUS_CONTROL | 0x12 |
| PU_SATURATION_CONTROL | 0x07 | PU_CONTRAST_AUTO_CONTROL | 0x13 |
| PU_SHARPNESS_CONTROL | 0x08 | — (UVC 1.5 stops at 0x13; the 0x14+ commonly seen online are unsettled values, do not cite them) | — |
| PU_GAMMA_CONTROL | 0x09 | — | — |
| PU_WHITE_BALANCE_TEMPERATURE_CONTROL | 0x0A | — | — |
| PU_WHITE_BALANCE_TEMPERATURE_AUTO_CONTROL | 0x0B | — | — |

The request framework is the same as §4: unsigned quantities (brightness and so on) may carry MIN/MAX/RES/DEF; POWER_LINE_FREQUENCY takes 0 = disabled / 1 = 50 Hz / 2 = 60 Hz; ANALOG_VIDEO_STANDARD takes 0–6 (None/NTSC/PAL/SECAM/NTSC-M/PAL-M/PAL-N combinations, §4.2.2.2).

## 6. Encoding Unit full control-selector table (A.9.6, EU_*, used by the H.264 encoder)

| Selector | Value | Selector | Value |
|---|---|---|---|
| EU_CONTROL_UNDEFINED | 0x00 | EU_AVERAGE_BITRATE_CONTROL | 0x07 |
| EU_SELECT_LAYER_CONTROL | 0x01 | EU_CPB_SIZE_CONTROL | 0x08 |
| EU_PROFILE_TOOLSET_CONTROL | 0x02 | EU_PEAK_BIT_RATE_CONTROL | 0x09 |
| EU_VIDEO_RESOLUTION_CONTROL | 0x03 | EU_QUANTIZATION_PARAMS_CONTROL | 0x0A |
| EU_MIN_FRAME_INTERVAL_CONTROL | 0x04 | EU_SYNC_REF_FRAME_CONTROL | 0x0B |
| EU_SLICE_MODE_CONTROL | 0x05 | EU_LTR_BUFFER_CONTROL / EU_LTR_PICTURE_CONTROL / EU_LTR_VALIDATION_CONTROL | 0x0C / 0x0D / 0x0E |
| EU_RATE_CONTROL_MODE_CONTROL | 0x06 | EU_LEVEL_IDC_LIMIT_CONTROL 0x0F, EU_SEI_PAYLOADTYPE_CONTROL 0x10, EU_QP_RANGE_CONTROL 0x11, EU_PRIORITY_CONTROL 0x12, EU_START_OR_STOP_LAYER_CONTROL 0x13, EU_ERROR_RESILIENCY_CONTROL 0x14 | 0x0F–0x14 |

EU controls are mostly encoder-configuration type (SET_CUR + GET_*); `EU_SELECT_LAYER` / `EU_START_OR_STOP_LAYER` are the SVC layered stream-control keys (§4.2.2.4).

## 7. Selector / Extension Unit control framework (§2.3.4 / §2.3.7 / §4.2.2.2 / §4.2.2.5)

- **Selector Unit (SU)**: only one control, `SU_INPUT_SELECT_CONTROL` (CS=0x01). SET_CUR/GET_CUR selects the upstream input pin (1-based number); there is no MIN/MAX/RES/DEF semantics.
- **Extension Unit (XU)**: vendor-defined controls. Selectors are declared by the vendor in the bControlSize/bmControls bitmap of the XU descriptor (A.9.7 defines only `XU_CONTROL_UNDEFINED=0x00`; everything else is a vendor value); the host addresses them with `bUnitID + CS`, and a GUID identifies the extension function set. Frame count, vendor switches, and the like all travel this channel.

## 8. VS interface full control-selector table (A.9.8; addresses the VS interface, no entity ID)

| Selector | Value | Request set | wLength |
|---|---|---|---|
| VS_CONTROL_UNDEFINED | 0x00 | — | — |
| VS_PROBE_CONTROL | 0x01 | SET_CUR, GET_CUR/DEF/MIN/MAX (partial)/LEN/INFO | 26 (34/48 for a 1.5 device; see below) |
| VS_COMMIT_CONTROL | 0x02 | SET_CUR, GET_CUR/INFO | 26/34/48 |
| VS_STILL_PROBE_CONTROL | 0x03 | Same as PROBE | 26/34 |
| VS_STILL_COMMIT_CONTROL | 0x04 | SET_CUR, GET_CUR/INFO | 26/34 |
| VS_STILL_IMAGE_TRIGGER_CONTROL | 0x05 | SET_CUR (0 = normal, 1 = pending trigger, 2 = Abort… §4.2.3.5), GET_CUR | 1 |
| VS_STREAM_ERROR_CODE_CONTROL | 0x06 | GET_CUR, GET_INFO | 1 |
| VS_GENERATE_KEY_FRAME_CONTROL | 0x07 | SET_CUR, GET_CUR/INFO (used by H.264) | 1 |
| VS_UPDATE_FRAME_SEGMENT_CONTROL | 0x08 | SET_CUR, GET_CUR/INFO (used by H.264) | Variable length |
| VS_SYNCH_DELAY_CONTROL | 0x09 | SET_CUR, GET_CUR/INFO (unit ms) | 2 |

> Probe/Commit parameter block: 26 bytes (base) → UVC 1.5 extends it to 34 (+bmHint extension / delay / frame count) → 48 (H.264/VP8 add fields such as dwClockFrequency); wLength follows what the device declares. The unit of dwFrameInterval is **100 ns** (for example 30 fps = 333333). The complete field layout is in the detail article and §4.3.1.1.

## 9. Status-interrupt packet structure (§2.4.2.2, Table 2-1/2-2/2-3)

**Common header:**

| Offset | Field | Value |
|---|---|---|
| 0 | bStatusType | D3..0 Originator: 0 = reserved, 1 = VideoControl interface, 2 = VideoStreaming interface; D7..4 reserved |
| 1 | bOriginator | Terminal/Unit/interface ID that reports the interrupt |

**When Originator = VC interface (Table 2-2):**

| Offset | Field | Value |
|---|---|---|
| 2 | bEvent | 0x00 = Control Change; 0x01–0xFF reserved |
| 3 | bSelector | Control Selector that triggered the interrupt |
| 4 | bAttribute | 0x00 = value change (GET_CUR), 0x01 = info change (GET_INFO), 0x02 = failure change (error code), 0x03 = MIN change, 0x04 = MAX change, 0x05–0xFF reserved |
| 5 | bValue[n] | Attribute value after the change (same length as that control's GET request) |

**When Originator = VS interface (Table 2-3):**

| Offset | Field | Value |
|---|---|---|
| 2 | bEvent | 0x00 = Button Press (hardware shutter button); 0x01–0xFF = Stream Error |
| 3 | bValue[n] | Button: n=1, 0x00 = released / 0x01 = pressed. Stream Error: n=1, bValue = bStreamErrorCode (see §10) |

Key points: after an asynchronous control (Async) or an Autoupdate control completes SET_CUR, it must send a Control Change interrupt within ≤10 ms; a hardware shutter button is reported through a VS interrupt (§2.4.2.3).

## 10. VS_STREAM_ERROR_CODE value table (§4.2.3.5, Table 4-85)

| bStreamErrorCode | Meaning |
|---|---|
| 0 | No error |
| 1 | Protected content (send only an empty packet header) |
| 2 | Input-buffer underrun (the source is not supplying enough data; send an empty packet header) |
| 3 | Data discontinuity (bad medium / encoder error) |
| 4 | Output-buffer underrun (the sink is not being supplied enough data) |
| 5 | Output-buffer overrun |
| 6 | Format change (dynamic format-change event) |
| 7 | Still-image capture error |

The error bit (bit6) in the payload header can only report "there is an error"; the specific cause must come from this control or from the interrupt packet.

## 11. Common uncompressed-format GUID table (Uncompressed Payload 1.5, Table 2-1)

| Format | GUID | Description |
|---|---|---|
| YUY2 | `32595559-0000-0010-8000-00AA00389B71` | Packed 4:2:2 |
| NV12 | `3231564E-0000-0010-8000-00AA00389B71` | Planar 4:2:0 |
| M420 | `3032344D-0000-0010-8000-00AA00389B71` | Packed 4:2:0 |
| I420 | `30323449-0000-0010-8000-00AA00389B71` | Planar 4:2:0 |
> 🔍 Adversarial spot-check (evolve #36): the four official GUIDs (YUY2/NV12/M420/I420) match the Uncompressed Payload 1.5 white paper character by character.


Rule: the first 4 bytes of the GUID = the ASCII little-endian order of the format FourCC, and the remaining 12 bytes are fixed at `0000-0010-8000-00AA00389B71` (that suffix is the DirectShow/MediaFoundation base template; Table 2-1 of the 1.5 white paper officially lists only the four YUV formats above; other GUIDs such as YV12/RGB variants are not in the 1.5 white paper, so do not invent them in a compliance descriptor).

## 12. Format/frame descriptor difference comparison (Uncompressed vs MJPEG vs Frame-Based vs H.264)

| Dimension | Uncompressed (0x04/0x05) | MJPEG (0x06/0x07) | Frame-Based (0x10/0x11) | H.264 (0x13/0x14, Simulcast 0x15) |
|---|---|---|---|---|
| Format identifier | guidFormat (16B GUID, §11 table) | No GUID (JPEG implied); the descriptor contains bmFlags (D0=FixedSizeSamples) | guidFormat (16B GUID; vendor or standard FourCC both allowed) | No GUID; bLength is fixed at **52** |
| Fields unique to it | bBitsPerPixel; optional VS_COLORFORMAT (0x0D) declares the color space | bmFlags, bDefaultFrameIndex | bBitsPerPixel, bDefaultFrameIndex | bMaxCodecConfigDelay, bmSupportedSliceModes, bmSupportedSyncFrameTypes, bScalingListFlag, bSkipPictureFlag, bSupportedMaxMBpersc, bmSupportedSliceSizes… (encoder capability declaration) |
| Common fields | bFormatIndex, bNumFrameDescriptors, bAspectRatioX/Y, bmInterlaceFlags, bCopyProtect, bVariableSize (absent on H.264; present on Frame-Based) same as left same as left | Same as left | Same as left | Same as left (also contains a bNumClockFreq/bClockFrequency section and a variable-length frame-rate table bNumFrameDurationTypes) |
| Frame descriptor | VS_FRAME_*: dwFrameInterval table (100 ns), D0–D3 pattern index | Same as left | Same as left | Same as left + simulcast needs an independent FORMAT_H264_SIMULCAST group |
| Typical payload header | 12B header: EoH/ERR/FID/IPSR/Presentation bits + dwPresentationTime + dwSourceClock | Same as the Uncompressed header + Q bit (Q=0 absolute / 1 relative JPEG quality) + bQuality | Same as the Uncompressed header | Same header semantics as Frame-Based, SOF/EOF + PTS/SCR |
| White-paper section | Uncompressed 1.5 §3 | MJPEG 1.5 §3 | Frame-Based 1.5 §3 | H.264 1.5 §3 |

The remaining payloads (DV 0x0C, MPEG2-TS 0x0A, Stream-Based 0x12, VP8 0x16) each have their own white paper; format details are outside the scope of this table.

## Related nodes

- Parent sub-branch: [00-UVC in Detail.md](00-UVC详解.md) (device model, Probe/Commit state machine, enumeration flow)
- Source-text cache: [../../80-参考资料/README.md](../../80-参考资料/README.md) (UVC-1.5.zip contains the main spec + 8 Payload white papers)
- Peer appendices: HID/UAC/CDC/MSC spec-level quick references are the `spec-level` files of each sub-branch
