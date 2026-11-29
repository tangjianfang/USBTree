---
title: "CDC Overview"
layer: 枝干/设备类协议
section: CDC-通信设备类
doc-path: 20-枝干-设备类协议/CDC-通信设备类/00-CDC概述.md
---
# CDC Overview

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [CDC] → leaf
> ⬆️ Parent: [00-Device Class Index](../00-设备类索引.md) · Trunk foundation: [Descriptors in detail](../../10-树干-USB核心/07-描述符详解.md)

## 1. What CDC is

The CDC (Communications Device Class) family of specifications answers one question: **how to carry "communications" over USB** — a serial line (modem / RS-232), Ethernet frames, a telephone line, a 4G module, or even 5G MBIM. It is one of the oldest device-class specifications (1.0 is the same generation as USB 1.0), and it carries that history: the dual-interface model and the functional-descriptor system feel heavy for a simple case (a virtual serial port), but they are the key to understanding every kind of "USB network adapter / serial port" device.

Specification name: *Class definitions for Communication Devices* (CDC) 1.2, together with *PSTN Devices* 1.2 (the serial-port part) and sub-specifications such as *Ethernet/TDM*.

## 2. The dual-interface model: control and data stay separate

The standard shape of a CDC device is **two interfaces** that form one function:

```mermaid
flowchart LR
    subgraph SG1["Communications interface<br/>Class Interface"]
        E0["Endpoint 0: class requests<br/>SET_LINE_CODING and others"]
        EPIN["Interrupt IN endpoint<br/>Notification"]
    end
    subgraph SG5["Data Class Interface"]
        BOUT["Bulk OUT"]
        BIN["Bulk IN"]
    end
    E0 --- |"Control plane"| BOUT
    EPIN --- |"Event plane"| BOUT
    BOUT === |"Data plane"| BIN
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class E0,EPIN device
    class BOUT,BIN state
```

| Interface | bInterfaceClass | Endpoints | Role |
|---|---|---|---|
| Communications interface | 0x02 | Endpoint 0 (class requests) + optional interrupt IN (events) | Configure link parameters, report status |
| Data interface | 0x0A | Bulk IN + bulk OUT | Carry the payload (serial byte stream / Ethernet frames) |

The two interfaces are declared as one group by a **Union functional descriptor** (master interface + subordinate interface list).

## 3. Functional descriptors

After the communications interface descriptor and before the endpoint descriptors sits a string of **class-specific descriptors** (bDescriptorType=0x24 CS_INTERFACE). Each is distinguished by a "subtype":

| Subtype | Name | Key contents |
|---|---|---|
| 0x00 | Header | bcdCDC specification version — the start of the functional-descriptor chain |
| 0x01 | Call Management | Call-management capability bits + data interface number |
| 0x02 | ACM (Abstract Control Management) | Supported capability bits: bit0 class commands, bit1 line coding + serial status, bit2 Send_Break, bit3 network connection notification |
| 0x04 | Direct Line Control | Direct-line control model capabilities |
| 0x06 | Union | bMasterInterface + bSlaveInterface[] — bundle interfaces into one function |
| 0x07 | Country Selection | Country-code list |
| 0x0F | Ethernet Networking | Used by ECM: MAC address, statistics capability, segment filters |
| 0x1A | NCM | NCM capabilities (NTB format version and so on) |
| 0x1B | MBIM | Mobile broadband |

The parsing rule matches standard descriptors: bLength + bDescriptorType(0x24) + bDescriptorSubtype + payload.

## 4. Subclass and protocol matrix

`bInterfaceSubClass` of the communications interface selects the model; `bInterfaceProtocol` refines it further:

| Subclass | Model | Location in this library |
|---|---|---|
| 0x01 | Direct Line Control (legacy modem) | — |
| 0x02 | **ACM** Abstract Control Model (virtual serial port) | [01-Virtual Serial Port ACM](01-虚拟串口ACM.md) |
| 0x03 | Telephone control | — |
| 0x06 | **ECM** Ethernet Control Model | [02-Network subclasses](02-网络子类ECM-NCM-RNDIS.md) |
| 0x08 | WHCM Wireless Handset Control | — |
| 0x09 | Device Management | 4G module management channel |
| 0x0B | OBEX | — |
| 0x0C | **EEM** Ethernet Emulation Model (protocol 0x07) | Same as above |
| 0x0D | **NCM** Network Control Model | Same as above |
| 0x0E | **MBIM** Mobile Broadband Interface Model | Same as above |

ACM protocol field: 0x01 = AT commands (V.250), 0x02 = GSM 07.07 AT, 0x00/0xFF = none / vendor. Most "USB-to-serial" devices actually fill in 0x00 or 0x01; drivers do not enforce it.

## 5. Class requests and notifications: the two directions of the control plane

**Host → device** uses class requests (bmRequestType=0x21, interface recipient):

| bRequest | Name | Typical payload |
|---|---|---|
| 0x20 | SET_LINE_CODING | 7-byte line coding |
| 0x21 | GET_LINE_CODING | Returns 7 bytes |
| 0x22 | SET_CONTROL_LINE_STATE | wValue: DTR bit0 / RTS bit1 |
| 0x23 | SEND_BREAK | wValue: break duration (ms) |

**Device → host** uses notifications (Notification, on the interrupt IN endpoint):

```
| bmRequestType=0xA1 | bNotification | wValue | wIndex (interface) | wLength | data |
```

Common notifications: SERIAL_STATE (0x20, DCD/DSR/RI/break status bitmap), RESPONSE_AVAILABLE (0x01), NETWORK_CONNECTION (0x00), CONNECTION_SPEED_CHANGE (0x2A). A notification is a **hardware event mechanism** — without it, the host would not know that the far-end state changed.

## 6. Enumeration and driver pitfalls

- **IAD on a composite device**: CDC's two interfaces must be bundled with an IAD (Interface Association Descriptor). Otherwise Windows splits the two interfaces and looks up a driver for each, and that fails. The legacy alternative is the device-level class code 0xEF/0x02/0x01 (the Misc/Common/IAD hint).
- **The data interface does not bind its own driver**: the 0x0A interface is taken over together with the CDC function it belongs to. The operating system does not show a separate driver binding for it.
- **Driver status**: Linux `cdc_acm` / `cdc_ether` / `cdc_ncm` are all built in; Windows 10+ has usbser built in (pure CDC-ACM needs no extra driver); Windows 7 needs an INF that points at usbser; macOS has it built in. That makes CDC-ACM the first choice for a "driverless serial port" on an embedded device (vendor chips are compared in [WebUSB and vendor-specific classes](../其他设备类/06-WebUSB与厂商自定义类.md)).

## Related nodes

- Within the sub-branch: [01-虚拟串口ACM.md](01-虚拟串口ACM.md) · [02-网络子类ECM-NCM-RNDIS.md](02-网络子类ECM-NCM-RNDIS.md) · [03-CDC specification-level request and notification tables](03-CDC规范级-请求与通知全表.md)
- Trunk: [Enumeration and standard requests](../../10-树干-USB核心/08-枚举流程与标准请求.md)
- Neighbor: [HID across transports](../HID-人机接口设备/10-HID跨传输I2C与BLE.md) (the same idea: a logical protocol running on USB)
