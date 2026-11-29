---
title: "HID Overview and Role"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md
---
# HID Overview and Role

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → root
> ⬆️ Parent: [07-描述符详解.md](../../10-树干-USB核心/07-描述符详解.md)

## 1. What HID is

HID (Human Interface Device) is the earliest and most widespread USB device class. USB-IF published the HID 1.0 specification in 1996, in the USB 1.0 era. The current version is **Device Class Definition for Human Interface Devices 1.11** (published in 2001). It originally solved one problem: a mouse and a keyboard should not need a dedicated driver for every model. Plug them in and they work.

HID has long since outgrown "keyboard and mouse":

| Domain | Typical devices | HID mechanism used |
|---|---|---|
| Input | Keyboard, mouse, trackball, touchpad | Boot protocol, interrupt endpoint |
| Consumer electronics | Multimedia keyboard, remote control, headset inline control | Consumer Usage Page (0x0C) |
| Games | Gamepad, joystick, steering wheel, force feedback | Multiple axes + button array + Output/PID |
| Touch | Touch screen, precision touchpad, digitizer tablet | Digitizer Page (0x0D), multi-touch |
| Medical | Blood-pressure monitor, glucose-meter panel | Medical Instruments Page (0x40) |
| VR / simulation | Headset controller, flight stick | VR Page (0x03), Simulation Page (0x02) |
| Sensing | Sensor hub (on the I2C side) | Sensor Usages (encoding in the HID Usage Tables) |
| Industrial | Barcode scanner (Barcode Scanner 0x8C), scale (Scale 0x8D) | Dedicated Usage Page |

The reason HID can cover all of these is: **HID does not define "what the device is." It defines "how to describe the data."** That is its place in USB enumeration — HID is an interface-level class definition, hung on the interface descriptor:

```mermaid
flowchart TB
    D["Device Descriptor"] --> C["Configuration Descriptor"]
    C --> I["Interface Descriptor<br/>bInterfaceClass = 0x03 (HID)"]
    I --> HD["HID class descriptor (0x21)"]
    I --> EP["Interrupt endpoint descriptor"]
    HD -.->|"GET_DESCRIPTOR(0x22), fetched alone"| RD["Report Descriptor<br/>describes the device data format"]
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class D,C,I,HD,EP,RD device
```

When the host sees `bInterfaceClass=0x03` it loads the generic HID class driver, then parses the report descriptor and knows "what format of data this device will report," with no vendor driver.

## 2. Interface-level class codes

HID class codes are defined entirely in the **interface descriptor** (bDeviceClass in the device descriptor stays 0x00, meaning "each class is declared at interface level"):

| Field | Value | Meaning |
|---|---|---|
| `bInterfaceClass` | `0x03` | HID class |
| `bInterfaceSubClass` | `0x00` | Boot protocol not supported (the great majority of devices) |
| `bInterfaceSubClass` | `0x01` | Boot protocol supported |
| `bInterfaceProtocol` | `0x00` | None (meaningless when SubClass=0) |
| `bInterfaceProtocol` | `0x01` | Boot keyboard |
| `bInterfaceProtocol` | `0x02` | Boot mouse |

Notes:

- `bInterfaceProtocol` **is meaningful only when SubClass=1 (Boot)**; an ordinary HID device always writes 0.
- The Boot protocol is a fixed, minimal report format, made so BIOS/EFI can operate a keyboard and mouse without a full HID parser (see [05-键盘详解.md](05-键盘详解.md) and [06-鼠标详解.md](06-鼠标详解.md)).
- A composite device (for example "keyboard + mouse") uses **several HID interfaces**, each with its own HID class descriptor.

## 3. The design philosophy of self-description

HID's core design is the **report descriptor**: the device uses a binary sequence of Items to state "which fields are in my report, how many bits each has, the value range, and the physical meaning." The host parses it once. After that, every data exchange follows this "data dictionary."

That produces three results:

1. **The protocol is independent of the transport.** A report descriptor describes a data structure and is not bound to USB — the same descriptor can run on USB, I2C, SPI, or Bluetooth GATT (see [10-HID跨传输I2C与BLE.md](10-HID跨传输I2C与BLE.md)).
2. **One generic driver can serve an unlimited variety of devices.** The HID class drivers on Windows, Linux, and macOS are all "descriptor-driven generic parsers."
3. **Extension costs nothing.** A new device (for example a VR controller) does not need a new protocol, only a new combination of Usages (see [03-Usage体系与集合.md](03-Usage体系与集合.md)).

## 4. The HID specification family

HID is not one document. It is a family. When writing an HID descriptor you must separate "class definition" from "Usage tables":

| Document | Publisher | Contents |
|---|---|---|
| Device Class Definition for Human Interface Devices (HID) 1.11 | USB-IF | The class definition itself: descriptors, Item encoding, class requests, Boot protocol |
| HID Usage Tables (several 1.x versions) | USB-IF | The full Usage Page / Usage ID assignment tables (keyboard key codes, mouse, Consumer, Digitizer, …) |
| HID over I2C Protocol Specification | Microsoft/USB-IF | I2C transport (built-in touchpads / touch screens) |
| HID over GATT Specification (HOGP) | Bluetooth SIG | BLE transport (the Report Map characteristic reuses the same report descriptor) |
| Device Class Definition for Physical Interface Devices (PID) 1.0 | USB-IF | Force feedback / effect management (Usage Page 0x0F) |
| HID Sensor Usages | Microsoft | Sensor-class Usage definitions |

Version details and the latest publication status follow the HID page on usb.org. The values in this article are based on HID 1.11 and the published Usage Tables.

## 5. Why HID requires an interrupt endpoint

Human-interface data has two traits: **the volume is small** (a few bytes to a few tens of bytes per report) and **it is sensitive to latency** (from a press to cursor motion must feel like it follows the hand). That is why HID cannot rely only on the default control pipe:

- A control transfer has no bandwidth or service-period guarantee, and it shares EP0 with enumeration, standard requests, and status polling. Host software stacks scheduler on scheduler, and the latency is not bounded.
- The essence of an interrupt transfer is that **the host guarantees it will poll that endpoint at an interval no greater than `bInterval`** — a deterministic upper bound on latency. That is what "low-latency polling" means: the device does not interrupt the host. The host periodically comes and collects the data.

HID 1.11 therefore requires the following endpoints:

| Endpoint | Required? | Use |
|---|---|---|
| Default control endpoint EP0 | Required (USB in general) | Enumeration, class-specific requests, Feature reports |
| Interrupt IN endpoint | **Required** (exactly 1 per HID interface) | Periodic Input reports (keys / motion) |
| Interrupt OUT endpoint | Optional | The host pushes Output reports to the device (for example keyboard LEDs); without it, this falls back to `SET_REPORT` on the control pipe |

`bInterval` is tied directly to latency: at full speed, `bInterval=1ms` is 1000 Hz polling. A low-rate keyboard is fine at 10–20 ms. On a high-speed interrupt endpoint, `bInterval` is interpreted in microframes (µFrame) as 2^(n−1).

## 6. What it looks like in a USB transaction

A typical keyboard key report (full speed, `bInterval=10ms`):

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Device
    loop Every 10 ms (bInterval)
        H->>D: IN Token (EP1 IN)
        D-->>H: DATA1: 8-byte Input report
        H-->>D: ACK
    end
    Note over H,D: If no key changed, the device returns NAK<br/>and the host asks again on the next interval
```

When the device has no event it answers NAK to the IN token, and the host retries on the `bInterval` period — that is HID's posture of "always present, report when needed."

## 7. The three report types

All HID data is organized into three report types. Direction and channel are fixed, and every later chapter is built on this model:

| Report type | Direction | Typical contents | Channel |
|---|---|---|---|
| Input | Device → host | Key state, displacement, contacts, sensor values | Periodic report on interrupt IN; may also be pulled with `GET_REPORT` |
| Output | Host → device | LEDs, backlight, motor strength | Interrupt OUT (optional); otherwise `SET_REPORT` |
| Feature | Bidirectional (host initiates) | Configuration: sensitivity, backlight level, protocol version | Control pipe only, `GET_REPORT/SET_REPORT` |

The three report types are declared in the descriptor by the `Input/Output/Feature` Main Items. Field meaning and encoding rules are identical. The only differences are direction and channel (see [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md) and [04-传输与类特定请求.md](04-传输与类特定请求.md)).

## 8. Boot protocol vs Report protocol

Each HID interface has two operating protocols, switched with `SET_PROTOCOL` and independent per interface:

| Dimension | Boot protocol | Report protocol |
|---|---|---|
| Report format | Fixed by the specification (keyboard 8B / mouse 3B) | Defined arbitrarily by the report descriptor |
| Report ID | None (the fixed format has no ID byte) | Allowed |
| How it is entered | The host explicitly sends `SET_PROTOCOL(0)` | **The default state after enumeration** |
| Aimed at | BIOS/EFI, recovery environments, no HID parser | Modern operating systems |
| Capability ceiling | 6-key rollover, 3 buttons, no wheel | Anything: NKRO, multiple axes, multi-touch, media keys |

Design advice: a consumer keyboard or mouse should stay Boot-compatible (so it works in the BIOS). A game or multi-function device extends itself under the Report protocol, and extension fields always "follow the Boot layout," so both protocols share one descriptor (the dual-protocol example in [06-鼠标详解.md](06-鼠标详解.md) is this pattern).

## 9. Typical shapes at a glance

| Shape | Descriptor organization | Reference |
|---|---|---|
| Standalone USB keyboard / mouse | One interface, one TLC (Boot-compatible) | [05](05-键盘详解.md) / [06](06-鼠标详解.md) |
| Wireless receiver (keyboard-and-mouse dongle) | One interface, several TLCs + Report ID, or several interfaces | [11-实战完整报告描述符.md](11-实战完整报告描述符.md) |
| Multimedia keyboard | Keyboard TLC + Consumer TLC | [07-消费控制与多媒体.md](07-消费控制与多媒体.md) |
| Laptop built-in touchpad | I2C-HID, Touch Pad TLC | [09](09-触摸屏触摸板与数字化仪.md) / [10](10-HID跨传输I2C与BLE.md) |
| BLE wireless mouse | HOGP; Report Map reuses the USB descriptor | [10-HID跨传输I2C与BLE.md](10-HID跨传输I2C与BLE.md) |
| Gamepad | Game Pad TLC, multiple axes + Output vibration | [08-游戏手柄与摇杆.md](08-游戏手柄与摇杆.md) |

## Related nodes

- Parent: [07-描述符详解.md](../../10-树干-USB核心/07-描述符详解.md) (standard descriptors and GET_DESCRIPTOR)
- Transfer mechanism: [06-四种传输类型.md](../../10-树干-USB核心/06-四种传输类型.md) (interrupt transfer)
- Enumeration: [08-枚举流程与标准请求.md](../../10-树干-USB核心/08-枚举流程与标准请求.md)
- Child nodes of this sub-branch: [01-HID描述符.md](01-HID描述符.md) | [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md) | [03-Usage体系与集合.md](03-Usage体系与集合.md) | [04-传输与类特定请求.md](04-传输与类特定请求.md)
- Keyboards and mice in depth: [05-键盘详解.md](05-键盘详解.md) | [06-鼠标详解.md](06-鼠标详解.md)
- Across transports: [10-HID跨传输I2C与BLE.md](10-HID跨传输I2C与BLE.md)
