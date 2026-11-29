---
title: "HOGP: HID over GATT"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md
---
# HOGP: HID over GATT

> 🌿 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf [07 HOGP]
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)

---

HOGP (HID over GATT, specification version 1.0) is **the branch where BLE hangs back onto the USB knowledge tree**: the report semantics of a keyboard or mouse do not change at all. Only USB's "interrupt-endpoint polling" is replaced by GATT's "CCCD subscription + Notification". What the OS HID driver parses — the Report Descriptor, report ID, and Usage — is identical to USB-HID.

## 1. The Report Descriptor is reused in full

The Report Map characteristic of HOGP holds an **unaltered USB HID Report Descriptor** (the Usage/Item encoding system). A parser can be reused directly:

👉 Item encoding rules: [02 Report descriptors and Item encoding](../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)
👉 Cross-transport overview: [10 HID across transports: I2C and BLE](../../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)

That means a vendor maintains one descriptor: wired USB mode and wireless BLE mode share it. To the operating system, "plugged in it is a HID keyboard, and over Bluetooth it is a HID keyboard", with no application-layer change.

## 2. Structure of the HID service (UUID 0x1812)

```mermaid
flowchart LR
    HS["HID Service 0x1812"] --> PM["Protocol Mode 0x2A4E"]
    HS --> RM["Report Map 0x2A4B<br/>= the full USB Report Descriptor"]
    HS --> HI["HID Information 0x2A4A"]
    HS --> HCP["HID Control Point 0x2A4C"]
    HS --> R1["Report 0x2A4D instance 1<br/>+Report Reference<br/>0x2908: ID=1, Input"]
    HS --> R2["Report 0x2A4D instance 2<br/>+Report Reference<br/>0x2908: ID=2, Output"]
    HS --> BK["Boot Keyboard Input Report 0x2A22"]
    HS --> BM["Boot Mouse Input Report 0x2A33"]
    R1 -.-> CCCD1["CCCD 0x2902<br/>subscribe to Input notifications"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class HS,PM,RM,HI,HCP,R1,R2,BK,BM,CCCD1 state
```

### 2.1 Fields of each characteristic

| Characteristic | UUID | Read/write | Contents |
|---|---|---|---|
| Report Map | 0x2A4B | Read | The complete HID Report Descriptor byte string (byte-for-byte the same as the USB descriptor) |
| HID Information | 0x2A4A | Read | 4 B: bcdHID (2, e.g. 0x0101=1.01) + bCountryCode (1) + Flags (1, bit0 Remote Wake, bit1 Normally Connectable) |
| Protocol Mode | 0x2A4E | Read/write | 0x00=Boot protocol / 0x01=Report protocol (same semantics as USB SET_PROTOCOL) |
| HID Control Point | 0x2A4C | Write | 0x00=suspend (SUSPEND), 0x01=exit suspend (EXIT_SUSPEND) |
| Report | 0x2A4D | Read/write/Notify | The report itself; the same UUID may have several instances, distinguished by Report Reference |
| Boot Keyboard Input Report | 0x2A22 | Read/Notify | The BIOS-compatible 8 B keyboard report |
| Boot Mouse Input Report | 0x2A33 | Read/Notify | The BIOS-compatible 3–4 B mouse report |

### 2.2 Report Reference descriptor (0x2908): isomorphic to USB wValue

Each Report instance carries a Report Reference Descriptor, 2 bytes:

| Offset | Field | Values |
|---|---|---|
| 0 | Report ID | 1–255 (0 means no ID) |
| 1 | Report Type | 0x01 Input / 0x02 Output / 0x03 Feature |

Compare USB `GET_REPORT/SET_REPORT`: `low byte of wValue = report type (1/2/3), high byte = report ID` — **the same pair**, encoded the same way on both sides, so a host stack can share a lookup table.

### 2.3 Companion standard services

| Service | UUID | Contents |
|---|---|---|
| Battery Service | 0x180F | Battery Level 0x2A19 (0–100%, Notify; keyboard and mouse battery display depends on it) |
| Device Information | 0x180A | **PnP ID 0x2A50**: VID Source (1)+VID (2)+PID (2)+Version (2); note that VID Source 0x01 = a VID assigned by USB-IF — a BLE device reuses the USB vendor-number system |
| Scan Parameters | 0x1813 | Scan Interval Window 0x2A10: the peripheral tells the host "please scan at this cadence", which saves host power |

## 3. Data flow: the journey of one keypress

```mermaid
sequenceDiagram
    autonumber
    participant K as BLE keyboard
    participant H as Host (OS HID stack)
    Note over H: Connect + pair and bond (chapter 06)
    H->>K: Discover the HID service, read the Report Map
    H->>K: Read HID Information / Protocol Mode
    H->>K: Write Request: CCCD<br/>(0x2902)=0x0001 subscribe to the Input Report
    K-->>H: Write Rsp
    loop Keypress/motion
        K-->>H: Notification: Report(0x2A4D) =<br/>01 00 00 04 ... (the a key is down)
        Note over H: Parse Usage from the descriptor → inject into the input subsystem
    end
    H->>K: Write Command: Output<br/>Report (e.g. LED: Caps Lock)
    H->>K: Write Request: HID Control Point=0x00 (suspend)
```

Key points:

- **Input reports** go by Notification (after subscription the peripheral pushes them); **Output reports** (keyboard LEDs) are written by the host; **Feature reports** go by Read/Write Request.
- The HOGP specification requires report access on an **encrypted link** (some permissions require authentication), so reports are usually unavailable until pairing finishes — that is why a Bluetooth keyboard or mouse must be paired.
- The CCCD is stored per connection. After a bond, on reconnect the host must write the CCCD again (the stack does it automatically) (see section 3.2 of [04 ATT and GATT](04-ATT与GATT.md)).

### 3.1 A report-byte example

Keyboard Input Report (Report ID=1, the standard 8 B layout, descriptor the same as USB):

```
01 00 00 04 00 00 00 00
│  │  │  └─ Key1 = 0x04 = 'a'
│  │  └─ reserved
│  └─ Modifier = 0x00 (no Ctrl/Shift)
└─ Report ID = 1
```

## 4. Host-side implementations today

| Platform | Support |
|---|---|
| Windows | Native HOGP keyboard and mouse support since 8.1; reports are injected through the system HID class stack |
| Linux | BlueZ's HOG (HID over GATT) subsystem turns BLE reports into a uhid virtual device, which enters the kernel HID core, the same downstream pipeline as USB-HID |
| Android | Native BLE keyboard and mouse support (early versions supported keyboards, mouse support followed; it varies by version) |
| iOS/iPadOS | Bluetooth mouse support since 13; keyboards earlier; system-level accessibility drivers |

The usual shape of host-side development: **the vendor only has to ship firmware with a correct descriptor, and the OS native driver takes over**; private extended keys (a custom multimedia-wheel layer) open a separate vendor Report ID channel.

## 5. Compared with the classic Bluetooth HID Profile

| Dimension | Classic Bluetooth HID (BR/EDR) | HOGP (BLE) |
|---|---|---|
| Bearer | L2CAP PSM 0x0011 (control) / 0x0013 (interrupt) | GATT characteristics + Notification |
| Descriptor | The same HID Report Descriptor | The same set (placed in the Report Map) |
| Connection setup | inquiry/page, on the order of seconds | Advertising + CONNECT_IND, on the order of milliseconds |
| Power | High (a continuous link) | Extremely low (event-based) |
| Boot protocol | Yes | Yes (0x2A22/0x2A33 + Protocol Mode) |
| Status | Old Bluetooth keyboards and mice; gradually leaving | The mainstream now |

## 6. A dual-mode device: one descriptor, two transports

A typical dual-mode keyboard controller: cable inserted → enumerates as a USB-HID composite (wired); cable removed → BLE HOGP. Report format, Report ID, and descriptor are identical in the two modes, and the OS cannot tell them apart (some firmware even switches automatically when both are connected at once). Implementation detail, and the other transport I2C, are in:

👉 [10 HID across transports: I2C and BLE](../../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)

## 7. A GATT database fragment (YAML)

```yaml
# GATT database of one BLE mouse (excerpt)
services:
  - uuid: 0x1800        # GAP
    characteristics:
      - { uuid: 0x2A00, value: "BLE Mouse", read: true }
      - { uuid: 0x2A01, value: 0x00C2 }        # Appearance: Mouse
  - uuid: 0x1801        # GATT
    characteristics:
      - { uuid: 0x2A05, indicate: true }       # Service Changed
  - uuid: 0x1812        # HID Service
    characteristics:
      - { uuid: 0x2A4A, value: [0x11, 0x01, 0x00, 0x03] }  # bcdHID=1.11, flags: RW+NC
      - { uuid: 0x2A4B, read: true, value: "<raw report-descriptor bytes>" }
      - { uuid: 0x2A4E, value: 0x01 }          # Protocol Mode = Report
      - uuid: 0x2A4D                           # Report instance 1
        descriptors:
          - { uuid: 0x2908, value: [0x01, 0x01] }   # ID=1, Input
        notify: true
      - uuid: 0x2A4D                           # Report instance 2
        descriptors:
          - { uuid: 0x2908, value: [0x01, 0x02] }   # ID=1, Output
        write: true
  - uuid: 0x180F        # Battery
    characteristics:
      - { uuid: 0x2A19, value: 0x5A, notify: true }  # 90%
```

## Related nodes

- [04 ATT and GATT](04-ATT与GATT.md) — the foundation of the CCCD/subscription mechanism
- [05 GAP and connection management](05-GAP与连接管理.md) — reconnection and RPA (why a keyboard or mouse need not press a pair button)
- [06 SMP security and pairing](06-SMP安全与配对.md) — the encryption prerequisite of HOGP
- [../../20 device-class protocols / HID / 02 Report descriptors and Item encoding](../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)
- [../../20 device-class protocols / HID / 10 HID across transports: I2C and BLE](../../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)
- [../../20 device-class protocols / other classes / 05 Bluetooth controller class — HCI over USB](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md) — how the host stack reaches the BLE controller over USB
