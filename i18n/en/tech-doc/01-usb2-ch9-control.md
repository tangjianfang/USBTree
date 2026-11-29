# Protocol specification: USB Chapter 9 standard requests and enumeration

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: USB 2.0 / USB 3.2 r1.1 ｜ Code baseline: `usb_20.pdf (pkg 2025-06-03)` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/usb-core/USB2.0-Specification.zip`, `usb-specs/usb-core/USB3.2-Rev1.1-2022-06.zip` ｜ lang: en

## Overview

The host sends standard requests on the **default control pipe** (endpoint 0) to enumerate and configure the device. Every fact is marked with a specification chapter; sources are in the appendix at the end.

- Message envelope: an 8-byte Setup packet, fields `bmRequestType`, `bRequest`, `wValue`, `wIndex`, `wLength` (USB 2.0 Table 9-2).
- `bmRequestType`: D7 direction (0 host to device, 1 device to host), D6..5 type (0 standard, 1 class, 2 vendor), D4..0 recipient (0 device, 1 interface, 2 endpoint, 3 other) (Table 9-2).
- EP0 maximum packet size: full speed takes 8/16/32/64, high speed is fixed at 64, low speed is fixed at 8 (USB 2.0 §5.5.3).
- `bMaxPacketSize0` of an Enhanced SuperSpeed device must be written `09H`, interpreted as a power of 2, that is 512 bytes (USB 3.2 r1.1 §9.6.1 and Table 9-11).
- Overall time limit: the processing ceiling for any command is **5 s** (USB 2.0 §9.2.6.1).

## Message Flow

Blue = host software, gray = device. The figure is the L1 enumeration main line; failures return uniformly to STALL or reset.

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Host
        participant H as USB System Software
    end
    box rgba(243,244,246,0.45) Device
        participant D as Device EP0
    end
    H->>D: Port reset, then a 10 ms recovery interval
    H->>D: GET_DESCRIPTOR(DEVICE)<br/>address 0
    D-->>H: Device descriptor (first packet ≤500 ms)
    H->>D: SET_ADDRESS(n)
    D-->>H: Status stage ≤50 ms, then 2 ms recovery
    H->>D: GET_DESCRIPTOR(CONFIGURATION)
    alt Request is supported
        D-->>H: ✅ Complete configuration descriptor set
        H->>D: SET_CONFIGURATION(x)
    else Unsupported or illegal request
        D--xH: ❌ STALL (data or status stage)
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | Host | After reset or resume, allow a 10 ms recovery interval, during which the device may ignore data traffic | USB 2.0 §9.2.6.2 |
| 2 | Host | The device is in the Default state; access EP0 at the default address 0 | §9.1.1.3; address 0 is reserved as the default address, see §8.3.2.1 |
| 3 | Device | A standard request with a data stage: the first data packet must return within 500 ms | §9.2.6.4 |
| 4 | Host | Assign an address; the device moves from Default to the Address state | §9.1.1.4 |
| 5 | Device | The status stage must complete within 50 ms, followed by a 2 ms recovery interval | §9.2.6.3 |
| 6 | Host | Read the configuration descriptor according to `wLength` | §9.4.3 |
| 7 | Device | Each subsequent data packet returns within 500 ms; the status stage completes within 50 ms after the last packet | §9.2.6.4 |
| 8 | Host | Select a configuration; the device enters the Configured state | §9.1.1.5 |
| 9 | Device | An unsupported or illegal request returns STALL, and does not set Halt on the control pipe | §9.4 |

The device-visible states, in order, are Attached, Powered, Default, Address, and Configured, plus Suspended (USB 2.0 §9.1.1, Table 9-1).

## Operations

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `GET_STATUS` (0) | Host → device | `wIndex` selects the recipient | 2-byte status | `STALL` | USB 2.0 |
| `CLEAR_FEATURE` (1) | Host → device | `wValue` = feature selector | No data stage | `STALL` | USB 2.0 |
| `SET_FEATURE` (3) | Host → device | `wValue` = feature selector | No data stage | `STALL` | USB 2.0 |
| `SET_ADDRESS` (5) | Host → device | `wValue` = new address | Status stage ≤50 ms | `TIMEOUT` | USB 2.0 |
| `GET_DESCRIPTOR` (6) | Host → device | `wValue` high byte = type, low byte = index | Descriptor bytes | `STALL`, `TIMEOUT` | USB 2.0 |
| `SET_DESCRIPTOR` (7) | Host → device | Descriptor data | None | `STALL` | USB 2.0 |
| `GET_CONFIGURATION` (8) | Host → device | None | 1-byte configuration value | `STALL` | USB 2.0 |
| `SET_CONFIGURATION` (9) | Host → device | `wValue` = configuration value | No data stage | `STALL` | USB 2.0 |
| `GET_INTERFACE` (10) | Host → device | `wIndex` = interface | 1-byte alternate setting | `STALL` | USB 2.0 |
| `SET_INTERFACE` (11) | Host → device | `wValue` = alternate setting | No data stage | `STALL` | USB 2.0 |
| `SYNCH_FRAME` (12) | Host → device | `wIndex` = endpoint | 2-byte frame number | `STALL` | USB 2.0 |
| `SET_SEL` (48) | Host → device | System exit-latency parameters | None | `STALL` | USB 3.2 |
| `SET_ISOCH_DELAY` (49) | Host → device | `wValue` = isochronous delay | No data stage | `STALL` | USB 3.2 |

Request codes are in USB 2.0 Table 9-4; items 48 and 49 are in USB 3.2 r1.1 Table 9-5. 2 and 4 are reserved.

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| Descriptor type | `DEVICE`=1, `CONFIGURATION`=2, `STRING`=3 | 1 byte | Yes | USB 2.0 Table 9-5 |
| Descriptor type | `INTERFACE`=4, `ENDPOINT`=5 | 1 byte | Yes | USB 2.0 Table 9-5 |
| Descriptor type | `DEVICE_QUALIFIER`=6, `OTHER_SPEED_CONFIGURATION`=7, `INTERFACE_POWER`=8 | 1 byte | Depends on speed | USB 2.0 Table 9-5 |
| Descriptor type | `OTG`=9, `DEBUG`=10, `INTERFACE_ASSOCIATION`=11 | 1 byte | No | USB 3.2 r1.1 Table 9-6 |
| Descriptor type | `BOS`=15, `DEVICE CAPABILITY`=16 | 1 byte | Required for USB 3.x | USB 3.2 r1.1 Table 9-6 |
| Descriptor type | `SUPERSPEED_USB_ENDPOINT_COMPANION`=48, `SUPERSPEEDPLUS_ISOCHRONOUS_ENDPOINT_COMPANION`=49 | 1 byte | SS endpoint | USB 3.2 r1.1 Table 9-6 |
| Feature selector | `ENDPOINT_HALT`=0, `DEVICE_REMOTE_WAKEUP`=1, `TEST_MODE`=2 | 2 bytes | Yes | USB 2.0 Table 9-6 |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `STALL` | The request is unsupported or a parameter is illegal; the device returns STALL in the data or status stage (USB 2.0 §9.4) | Fix the request; do not retry it unchanged |
| `TIMEOUT` | A §9.2.6 limit was exceeded: 50 ms for a request with no data, 500 ms for the first packet, 5 s overall | Retry once; if it still fails, reset the port and enumerate again |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| USB 2.0 | Defines the Chapter 9 standard requests, descriptor types 1–8, and the device state machine | No |
| USB 3.2 | Adds `SET_SEL`, `SET_ISOCH_DELAY`, BOS, and SuperSpeed endpoint companion descriptors; the EP0 packet size of an SS device becomes the exponent encoding `09H` | No |

## Examples

Read the first 8 bytes of the device descriptor. The Setup packet is laid out per Table 9-2; multi-byte fields are transmitted little-endian (USB 2.0 §8.1):

```text
bmRequestType=0x80  bRequest=0x06  wValue=0x0100  wIndex=0x0000  wLength=0x0008
```

A failing call: send reserved request code 2 to the device; the device returns STALL in the status stage (§9.4).

```text
bmRequestType=0x00  bRequest=0x02  wValue=0x0000  wIndex=0x0000  wLength=0x0000  -> STALL
```

## Items to be confirmed

- [ ] Class requests outside the core specification (HID, CDC, and others) are out of scope for this document; see the other documents in this knowledge base.
