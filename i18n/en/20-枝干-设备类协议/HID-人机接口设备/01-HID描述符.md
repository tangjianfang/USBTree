---
title: "HID Descriptors"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md
---
# HID Descriptors

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → leaf [class descriptor]
> ⬆️ Parent: [00-HID概述与定位.md](00-HID概述与定位.md)

## 1. The descriptor set of an HID device

An HID interface is described by four layers stacked together: **USB standard descriptors** (common to the trunk) + the **HID class descriptor** + the **report descriptor** (not read as part of the configuration descriptor; it must be fetched separately) + an optional **physical descriptor**.

| Descriptor | Type code | How it is fetched | Belongs to |
|---|---|---|---|
| Device descriptor | `0x01` | GET_DESCRIPTOR(Device) | USB standard |
| Configuration descriptor | `0x02` | GET_DESCRIPTOR(Config), reading every descriptor that hangs under it | USB standard |
| Interface descriptor | `0x04` | Read along with the configuration | USB standard |
| **HID class descriptor** | `0x21` | Read along with the configuration | HID class |
| **Report descriptor** | `0x22` | **Must be a separate GET_DESCRIPTOR(0x22)** | HID class |
| Physical descriptor (optional) | `0x23` | GET_DESCRIPTOR(0x23), at class-request level | HID class |
| Endpoint descriptor | `0x05` | Read along with the configuration | USB standard |

```mermaid
flowchart TB
    A["Configuration descriptor (9B)"] --> B["Interface descriptor (9B)<br/>bInterfaceClass=0x03"]
    B --> C["HID class descriptor (9B, 0x21)"]
    B --> E["Interrupt IN endpoint descriptor (7B)"]
    B -.->|"optional"| E2["Interrupt OUT endpoint descriptor (7B)"]
    C -.->|"separate request GET_DESCRIPTOR 0x2200"| R["Report descriptor (0x22)"]
    C -.->|"optional"| P["Physical descriptor (0x23)"]
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class A,B,C,E,E2,R,P device
```

## 2. The HID class descriptor, field by field

The HID class descriptor is fixed immediately after the interface descriptor. The most common form is 9 bytes (when there is only one report descriptor):

| Offset | Field | Length | Example | Description |
|---|---|---|---|---|
| 0 | `bLength` | 1 | `0x09` | Length of this descriptor (9 when there is only a report descriptor) |
| 1 | `bDescriptorType` | 1 | `0x21` | HID class descriptor |
| 2 | `bcdHID` | 2 | `0x0111` | Class specification version in BCD; `0x0111` = HID 1.11 |
| 4 | `bCountryCode` | 1 | `0x00` | Target-country keyboard layout code; see the table below |
| 5 | `bNumDescriptors` | 1 | `0x01` | Number of subordinate class descriptors that follow (at least the report descriptor = 1) |
| 6 | `bDescriptorType2` | 1 | `0x22` | Type of the 1st subordinate descriptor: report descriptor |
| 7 | `wDescriptorLength` | 2 | for example `0x003F` | Byte length of the report descriptor (little-endian) |
| — | (more subordinate descriptors) | 3 per item | — | If bNumDescriptors>1, more (bDescriptorType, wDescriptorLength) pairs follow |

### Selected bCountryCode values

| Value | Meaning | Value | Meaning |
|---|---|---|---|
| 0 | Not Supported (most devices use this) | 15 | Japan (Katakana) |
| 1 | Arabic | 16 | Korean |
| 3 | Canadian-Bilingual | 19 | Norwegian |
| 7 | Finnish | 25 | Spanish |
| 8 | French | 26 | Swedish |
| 9 | German | 28 | Swiss/German |
| 13 | International (ISO) | 32 | UK |
| 14 | Italian | **33** | **US** |

The full table of values 0–35 is in the HID 1.11 appendix. A non-keyboard device always fills in 0.

### A short note on the physical descriptor (0x23)

A physical descriptor uses optional static data to describe "which data item corresponds to which part of the body" (for example which axis corresponds to which finger), together with semantics such as Non-Linear and Physical Min/Max in Input/Output Items. Real products almost never use it, and it is purely informational — the host HID parser does not depend on it. The great majority of devices do not implement it, and this article does not expand on it.

## 3. Why the report descriptor must be fetched separately

Two structural reasons:

1. **The configuration-descriptor read chain does not contain class-internal data.** What `GET_DESCRIPTOR(Config)` returns is the fixed skeleton "configuration → interface → (class descriptor) → endpoint." The report descriptor is defined in the specification as a **variable, possibly large** block (tens to thousands of bytes). Putting it inside wTotalLength would force every generic host stack, during enumeration, to parse or buffer class data of unknown length.
2. **The length has to be known before it can be fetched.** The report-descriptor length is recorded only in `wDescriptorLength` of the HID class descriptor — the host must read the HID class descriptor first, and only then knows how large a `wLength` to use when requesting the report descriptor. That two-stage design is deliberate.

Fetching the report descriptor uses the **standard** GET_DESCRIPTOR request (not a class request), aimed at the interface:

| Field | Value |
|---|---|
| `bmRequestType` | `0x81` (Device-to-Host, Standard, Interface) |
| `bRequest` | `0x06` (GET_DESCRIPTOR) |
| `wValue` | `0x2200` (high byte 0x22 = Report, low byte Index = 0) |
| `wIndex` | Interface number |
| `wLength` | `wDescriptorLength` given in the HID class descriptor |

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Device
    H->>D: GET_DESCRIPTOR(Config)
    D-->>H: configuration + interface + HID class + endpoints (read together)
    Note over H: Read from the HID class descriptor<br/>wDescriptorLength = 0x003F
    H->>D: GET_DESCRIPTOR wValue=0x2200, wLength=0x3F
    D-->>H: report descriptor, 63 bytes
    Note over H: Parse the Item sequence<br/>and build the field table (preparsed data)
```

## 4. Endpoint requirements

| Endpoint | Requirement | Description |
|---|---|---|
| Interrupt IN | **Required** | The only channel for periodic Input reports |
| Interrupt OUT | Optional | If present, Output reports use it; if absent, Output/Feature all use `SET_REPORT` on EP0 |
| Isochronous / bulk | Forbidden | An HID class device must not use them |

Interrupt-endpoint parameters at a glance:

| Speed | wMaxPacketSize upper bound | bInterval unit / range |
|---|---|---|
| Low speed | 8 bytes | ms, 10–255 |
| Full speed | 64 bytes | ms, 1–255 |
| High speed | 64 bytes | µFrame, interpreted as 2^(n−1) |

## 5. Complete example: the configuration descriptor of a USB Boot keyboard

Total length of the configuration descriptor for a minimal Boot keyboard (one interface, no OUT endpoint):

```
configuration descriptor 9 + interface descriptor 9 + HID class descriptor 9 + interrupt IN endpoint descriptor 7 = 34 bytes
```

Byte-by-byte hexadecimal (`wTotalLength = 0x0022 = 34`):

```text
09 02 22 00 01 01 00 A0 32   ; configuration descriptor: total length 34, 1 interface, bConfigurationValue=1,
                             ;   iConfiguration=0, bmAttributes=0xA0 (bus-powered + remote wakeup),
                             ;   bMaxPower=0x32 (100 mA)
09 04 00 00 01 03 01 01 00   ; interface descriptor: interface 0, 1 endpoint, Class=0x03,
                             ;   SubClass=0x01 (Boot), Protocol=0x01 (keyboard)
09 21 11 01 00 01 22 3F 00   ; HID class descriptor: bcdHID=0x0111, country=0 (not supported),
                             ;   1 descriptor, report descriptor length 0x003F = 63 bytes
07 05 81 03 08 00 0A         ; endpoint descriptor: EP1 IN, interrupt, 8-byte packet, bInterval=10 ms
```

Checks:

- `wTotalLength` (offsets 2–3, little-endian `22 00`) = 9+9+9+7 = **34**.
- If an interrupt OUT endpoint is added, the total length becomes 41 bytes (+7).
- `wDescriptorLength = 0x003F` matches the 63-byte Boot keyboard report descriptor in [05-键盘详解.md](05-键盘详解.md) — the numbers in the two descriptors lock together.
- A multi-interface composite device (for example keyboard + mouse) is "one set of interface + HID + endpoint per interface," and `bNumInterfaces` in the configuration descriptor increases accordingly.

## 6. Checklist of numeric consistency between descriptors

What most often fails in an implementation is consistency across descriptors. Check each item:

| Check | Source | Destination |
|---|---|---|
| `wDescriptorLength` | HID class descriptor | The actual length returned by GET_DESCRIPTOR(0x22) must match |
| `bNumEndpoints` | Interface descriptor | The actual number of endpoint descriptors (always 1 or 2 for HID) |
| `bInterfaceProtocol` | Interface descriptor | The fixed report format of a Boot descriptor (keyboard 8B / mouse 3B/4B) |
| `wMaxPacketSize` | Endpoint descriptor | The report length (including the Report ID byte) must not exceed it |
| `bcdHID` | HID class descriptor | Item syntax used in the descriptor must not exceed that version |

## Related nodes

- Parent: [00-HID概述与定位.md](00-HID概述与定位.md)
- Trunk foundation: [07-描述符详解.md](../../10-树干-USB核心/07-描述符详解.md) | [08-枚举流程与标准请求.md](../../10-树干-USB核心/08-枚举流程与标准请求.md)
- Sibling: [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md) (parsing the contents of a report descriptor)
- Report channels: [04-传输与类特定请求.md](04-传输与类特定请求.md) (class requests such as GET/SET_REPORT)
- Worked example: [05-键盘详解.md](05-键盘详解.md) (the 63-byte keyboard report descriptor itself)
