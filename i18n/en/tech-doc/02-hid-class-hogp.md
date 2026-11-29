# Protocol specification: HID class requests and HID over GATT

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: HID 1.11 / HUT 1.7 / HOGP 1.1 / HIDS 1.1 ｜ Code baseline: `hid1_11.pdf`, `HOGP_v1.1 (2025-08-05)`, `HIDS_v1.1 (2026-04-21)` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/device-classes/HID-1.11.pdf`, `usb-specs/device-classes/HID-UsageTables-1.7.pdf`, `usb-specs/bluetooth/HOGP-latest.pdf`, `usb-specs/bluetooth/HID-Service-1.1.pdf`, `usb-specs/bluetooth/Assigned_Numbers.pdf` ｜ lang: en

## Overview

The same **HID report model** runs on two transports: USB uses the control pipe and interrupt endpoints, and BLE uses the GATT HID Service.

- USB class requests: `bmRequestType` is `10100001` for reads and `00100001` for writes, `wIndex` = interface number (HID 1.11 §7.2).
- Class descriptor types: HID = `0x21`, Report = `0x22`, Physical = `0x23` (HID 1.11 §7.1).
- Boot devices: interface SubClass `1` = Boot Interface; Protocol `1` = Keyboard, `2` = Mouse (HID 1.11 §4.2, §4.3).
- BLE: an HID Device must have the HID Service, the Battery Service, and the Device Information Service; Scan Parameters is optional (HOGP 1.1 Table 3.1).
- The Report Map characteristic is at most **512 octets** (HIDS 1.1 §2.6.1).

## Message Flow

Blue = host, gray = HID device. The upper half is USB, the lower half is BLE.

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Host
        participant H as HID Host
    end
    box rgba(243,244,246,0.45) Device
        participant D as HID Device
    end
    H->>D: GET_DESCRIPTOR(Report 0x22)
    D-->>H: Report descriptor
    H->>D: SET_IDLE(wValue high byte = duration)
    D-)H: Input report on the interrupt IN endpoint
    H->>D: GATT read Report Map (0x2A4B)
    D-->>H: Report descriptor bytes
    alt Host supports only the boot protocol
        H->>D: Write Protocol Mode = 0x00
        D-)H: Boot Keyboard Input Report (0x2A22) notification
    else Default report protocol
        D-)H: Report (0x2A4D) notification
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | Host | Use the standard `GET_DESCRIPTOR` to fetch the class descriptor, type `0x22` | HID 1.11 §7.1.1 |
| 2 | Device | Return the Report descriptor | HID 1.11 §6.2.2 |
| 3 | Host | Set the idle rate; a high byte of 0 means indefinite, and a report is sent only when the data changes | HID 1.11 §7.2.4 |
| 4 | Device | Only Input reports are sent on the interrupt IN pipe | HID 1.11 §5.6 |
| 5 | Host | Read the Report Map characteristic | HIDS 1.1 §2.6 |
| 6 | Device | The returned value is at most 512 octets | HIDS 1.1 §2.6.1 |
| 7 | Host | The service enters Boot Protocol Mode only after `0x00` is written | HIDS 1.1 Table 2.2 |
| 8 | Device | Boot keyboard input report | Assigned Numbers (0x2A22) |
| 9 | Device | Report Protocol Mode is the default mode of every HID device | HIDS 1.1 Table 2.2 |

## Operations

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `GET_REPORT` (0x01) | Host → device | `wValue` high byte = report type, low byte = Report ID | Report bytes | `STALL` | HID 1.11 |
| `GET_IDLE` (0x02) | Host → device | `wValue` low byte = Report ID | 1-byte idle rate | `STALL` | HID 1.11 |
| `GET_PROTOCOL` (0x03) | Host → device | `wValue` = 0, `wLength` = 1 | 0 = Boot, 1 = Report | `STALL` | HID 1.11 |
| `SET_REPORT` (0x09) | Host → device | Report type + Report ID + report bytes | None | `STALL` | HID 1.11 |
| `SET_IDLE` (0x0A) | Host → device | `wValue` high byte = duration (units of 4 ms) | None | `STALL` | HID 1.11 |
| `SET_PROTOCOL` (0x0B) | Host → device | `wValue` = 0 Boot / 1 Report | None | `STALL` | HID 1.11 |
| Write `HID Control Point` (0x2A4C) | Host → device | `0x00` Suspend / `0x01` Exit Suspend | None | `ATT_ERROR` | HIDS 1.0 |
| Write `Protocol Mode` (0x2A4E) | Host → device | `0x00` Boot / `0x01` Report | None | `ATT_ERROR` | HIDS 1.0 |
| Notify `Report` (0x2A4D) | Device → host | — | Input report | `ATT_ERROR` | HIDS 1.0 |

`GET_REPORT` is a request every device must support; `GET_PROTOCOL` and `SET_PROTOCOL` are required only of boot devices (HID 1.11 §7.2 table notes 1 and 2).

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| Report type | `01` Input, `02` Output, `03` Feature | `wValue` high byte | Yes | HID 1.11 §7.2.1 |
| Idle duration | 0 = indefinite; 1–255 × 4 ms | 1 byte | Yes | 0.004–1.020 s, accuracy ±(10% + 2 ms) (§7.2.4) |
| Default idle rate | Keyboard 500 ms; joystick and mouse indefinite | Recommended value | No | HID 1.11 §7.2.4 |
| GATT UUID | HID Service `0x1812`, Battery `0x180F`, Device Information `0x180A`, Scan Parameters `0x1813` | 16 bits | Yes | Assigned Numbers |
| GATT UUID | HID Information `0x2A4A`, Report Map `0x2A4B`, Report `0x2A4D`, Protocol Mode `0x2A4E` | 16 bits | Yes | Assigned Numbers |
| GATT UUID | Boot Keyboard Input `0x2A22`, Boot Keyboard Output `0x2A32`, Boot Mouse Input `0x2A33` | 16 bits | Boot device | Assigned Numbers |
| Usage Page | `0x01` Generic Desktop, `0x07` Keyboard/Keypad, `0x0C` Consumer, `0x11` SoC | 16 bits | — | HUT 1.7 Table 3.1 |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `STALL` | The device does not support that class request, or a parameter is illegal (the general rule in USB 2.0 §9.4) | Do not retry; do not send `SET_PROTOCOL` except to a boot device |
| `ATT_ERROR` | A GATT read or write was rejected; the error code is defined by the Core specification Vol 3 Part F | Handle it by the ATT error code; pair first if the link is not encrypted |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| HID 1.11 | USB HID class definition, the current edition (2001-06-27) | No |
| HIDS 1.0 | First edition of the GATT HID Service; characteristics map one-to-one with USB HID | No |
| HOGP 1.1 | Adopted 2025-08-05; adds optional HID ISO, carrying HID reports over an LE isochronous channel | No |
| HUT 1.7 | The Usage Page table adds the `0x11` SoC page (reserved as of HUT 1.3) | No |

## Examples

`SET_IDLE`: set an indefinite idle for every report (`wValue` high byte 0, low byte 0), interface 0:

```text
bmRequestType=0x21  bRequest=0x0A  wValue=0x0000  wIndex=0x0000  wLength=0x0000
```

A failing call: send `SET_PROTOCOL` to a non-boot device; the device may return STALL.

```text
bmRequestType=0x21  bRequest=0x0B  wValue=0x0000  wIndex=0x0000  wLength=0x0000  -> STALL
```

## Items to be confirmed

- [ ] The upper bound on the HID report period is set by the endpoint `bInterval`; see USB 2.0 §9.6.6. This document does not expand on it.
- [ ] The concrete characteristics and procedure of HID ISO are in HOGP 1.1 §5 and §6. This document only records that it exists.
