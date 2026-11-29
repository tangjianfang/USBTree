---
title: "Virtual Serial Port: ACM"
layer: 枝干/设备类协议
section: CDC-通信设备类
doc-path: 20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md
---
# Virtual Serial Port: ACM

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [CDC] → leaf
> ⬆️ Parent: [00-CDC概述](00-CDC概述.md)

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Virtual serial port ACM"))
    Where ACM fits
    The complete descriptor set
    Class requests in detail
      SET/GET_LINE_CODING
      SET_CONTROL_LINE_STATE
      SEND_BREAK
    Notification: SERIAL_STATE
    Data flow and throughput
    Host-side drivers
    Firmware implementation checklist
```

## 1. Where ACM fits

ACM (Abstract Control Management) is the most commonly used CDC subclass: **it disguises USB bulk endpoints as an RS-232 serial line**. After enumeration the operating system shows a virtual COM port / ttyACM*, and applications keep using the serial API — but there is no UART underneath, only USB. This is the standard shape of an embedded debug port, an Arduino, a GPS module, or a LoRa module.

## 2. The complete descriptor set (learn it)

One ACM function = a communications interface + a data interface. The descriptor layout:

```mermaid
flowchart TB
    IAD["IAD 0x0B<br/>two interfaces bundled as one function"]
    IF0["Interface 0, communications<br/>class 0x02, subclass ACM"]
    CS["Functional descriptors<br/>Header, ACM, Union, CallMgmt"]
    NTF["Interrupt IN<br/>notification endpoint"]
    IF1["Interface 1, data<br/>class 0x0A"]
    BK["Bulk IN and bulk OUT<br/>full-speed 64 B, high-speed 512 B"]
    IAD --> IF0
    IF0 --> CS
    IF0 --> NTF
    IAD --> IF1
    IF1 --> BK
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class IAD,IF0,IF1,NTF,BK device
    class CS note
```

Functional-descriptor subtypes are still Header 0x00, Call Management 0x01, ACM 0x02, and Union 0x06. bcdCDC is commonly 0x0110. The interrupt IN packet length is commonly 8–16 bytes, and bInterval runs from 2 ms to 255 ms. Do not go below 2 ms.

Point by point:

- **ACM bmCapabilities=0x02** is the most common value: SET_LINE_CODING / GET_LINE_CODING / SERIAL_STATE are supported, and advanced features such as Send_Break are not;
- **Union is the soul**: without it, the host does not know that interface 0 and interface 1 belong to the same function;
- **The interrupt IN endpoint must exist** (even if it never sends a notification) — it is part of a legal ACM descriptor set. bInterval should not be below 2 ms;
- Bulk endpoint packet size takes the maximum for the speed (FS 64 / HS 512), or throughput is not enough ([bandwidth ledger](../../10-树干-USB核心/06-四种传输类型.md)).

## 3. Class requests in detail

### 3.1 SET/GET_LINE_CODING (0x20/0x21)

The 7-byte line-coding structure:

| Offset | Field | Description |
|---|---|---|
| 0 | dwDTERate | 4-byte LE baud-rate value (for example 115200) |
| 4 | bCharFormat | Stop bits: 0 = 1 bit, 1 = 1.5 bits, 2 = 2 bits |
| 5 | bParityType | Parity: 0 = none, 1 = odd, 2 = even, 3 = mark, 4 = space |
| 6 | bDataBits | Data bits 5–8/16 |

The key semantic: **these are "abstract" parameters** — the device should remember them (the application layer may adapt to them), but they have no effect on the USB transfer itself (USB always runs the bulk endpoints at full rate). Firmware point: `GET_LINE_CODING must be readable back`. A device that implements only SET is rejected by some drivers.

### 3.2 SET_CONTROL_LINE_STATE (0x22)

wValue bitmap: bit0 = DTR (Data Terminal Ready), bit1 = RTS (Request To Send). When a virtual serial port is opened or closed, the driver toggles DTR — firmware can use the DTR falling edge as a "host has disconnected" event (for example, leave command mode).

### 3.3 SEND_BREAK (0x23)

wValue = break duration in milliseconds (0xFFFF has a special meaning; see the specification). Used for a line break condition (for example the STM32 DFU 1200 bps touch: SET_LINE_CODING to 1200, then reset into the bootloader).

## 4. Notification: SERIAL_STATE

The device reports it on interrupt IN (bmRequestType=0xA1, bNotification=0x20, wLength=2):

| Bit | Meaning |
|---|---|
| bit3 (0x08) | DSR (data set ready) |
| bit2 (0x04) | break |
| bit1 (0x02) | Ring |
| bit0 (0x01) | DCD (carrier detect) |

Send condition: when the state changes. Do not spam it when nothing changed. Host side: most terminal programs use DCD to decide that "the line is present."

## 5. Data flow and throughput

```mermaid
flowchart LR
    APP["Application write"] --> DRV["Driver buffer"] --> BULK["Bulk OUT"] --> FW["Firmware payload"]
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class APP,DRV os
    class BULK,FW device
```

- Zero-length packet (ZLP) semantic: when the transfer length is an exact multiple of wMaxPacketSize, the stack uses a ZLP to mark "this request is finished" — firmware must handle that correctly, or short packets stick together ([firmware stack](../../60-枝干-主机侧与实现/03-设备端固件栈.md));
- Measured throughput: 300–700 KB/s at full speed, 5–40 MB/s at high speed (depends on the host driver and the firmware buffering strategy);
- A reminder that flow control is missing: ACM has no hardware flow-control semantic (RTS/CTS are abstract). A high-speed data stream relies on bulk NAK as natural backpressure — when the device buffer is full, NAK the endpoint. That is a gift of bulk transfer ([transfer types](../../10-树干-USB核心/06-四种传输类型.md)).

## 6. Host-side drivers

| Platform | Driver | Device appears as |
|---|---|---|
| Linux | cdc_acm (built into the kernel) | /dev/ttyACM0 |
| Windows 10+ | usbser.inf built in | COM port (no INF needed) |
| Windows 7 | An INF that points at usbser is required | COM port |
| macOS | Built-in IODriverKit | /dev/tty.usbmodem* |

How this compares with vendor serial chips (FTDI/CH340 need their own drivers) and with a WebUSB approach is covered in [WebUSB and vendor-specific classes](../其他设备类/06-WebUSB与厂商自定义类.md).

## 7. Firmware implementation checklist (TinyUSB / bare metal)

- [ ] Descriptors: IAD + two interfaces + all four functional descriptors (order: Header→ACM→Union→CallMgmt);
- [ ] Endpoint 0 answers the four class requests 0x20/0x21/0x22/0x23, and GET can be read back;
- [ ] Bulk OUT/IN double buffering, with correct ZLP boundaries;
- [ ] (Optional) DTR edge callback, ring buffer, and buffer flush after hot-plug;
- [ ] For a composite (HID+CDC), check the IAD and that interface numbers are contiguous ([index](../00-设备类索引.md)).

## Related nodes

- Parent: [00-CDC概述](00-CDC概述.md) · Sibling: [02-网络子类ECM-NCM-RNDIS](02-网络子类ECM-NCM-RNDIS.md)
- Trunk: [The four transfer types](../../10-树干-USB核心/06-四种传输类型.md)
- Application: [Enumeration-failure troubleshooting](../../70-枝干-调试测试与安全/02-枚举失败排查手册.md)
