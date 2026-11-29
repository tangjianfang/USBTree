---
title: "Bluetooth Controller Class (HCI over USB)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md
---
# Bluetooth Controller Class (HCI over USB)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [Bluetooth HCI]
> ⬆️ Parent: Branch [Device class], at the same level as sibling sub-branches such as [../HID-人机接口设备/00-HID概述与定位.md]; further reading inside the tree on the HCI protocol itself is in [../../50-枝干-无线关联/BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md)

## 1. Position: what a USB Bluetooth adapter actually is

A "USB Bluetooth adapter (dongle)" appears on the USB bus as a **Wireless Controller** class device. Its substance is: **a complete Bluetooth Controller (link layer + radio) is fixed inside the device, and the host talks to it through the HCI (Host Controller Interface) transport layer on USB**.

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0xE0 | Wireless Controller |
| bInterfaceSubClass | 0x01 | Radio Frequency |
| bInterfaceProtocol | 0x01 | Bluetooth (Bluetooth programming radio) |

So the host side only needs a **Bluetooth Host (host stack)** and does not need to know radio details; the reason a dongle is plug-and-play is exactly this: all three major operating systems have a built-in class driver that recognizes 0xE0/0x01/0x01 and automatically binds the Bluetooth stack.

The spec source of HCI over USB is the USB Transport Layer chapter of the HCI transport layer in Volume 4 of the Bluetooth Core Specification; historically, early Bluetooth documents called the USB transport layer **H2** (H4 is the common UART transport layer).

## 2. The Host/Controller split

```mermaid
flowchart TB
    subgraph PC["Host"]
        APP["Application: audio/input/file transfer"] --> HOST["Bluetooth host stack<br/>L2CAP / SMP / ATT / SDP / RFCOMM"]
        BTD["Class driver: Linux btusb /<br/>Windows bthusb.sys"]
        HOST --> BTD
    end
    subgraph DONGLE["USB Bluetooth adapter (Controller)"]
        CTRL["Bluetooth Controller<br/>link layer + radio"]
    end
    BTD -->|"HCI command (control endpoint)"| CTRL
    CTRL -->|"HCI event (interrupt IN)"| BTD
    BTD -->|"ACL data (bulk)"| CTRL
    CTRL -->|"SCO voice (isochronous)"| BTD
    CTRL -.->|"wireless link"| EAR["headset/phone/keyboard and mouse"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class APP,HOST,BTD host
    class CTRL hw
    class EAR device
```

HCI is the Host/Controller boundary drawn by the Bluetooth spec: the four kinds of HCI packets — command, event, ACL data, and SCO data — map onto different USB pipes.

## 3. Endpoint layout: packet type is implied by the pipe

A typical dongle descriptor contains two interfaces: **interface 0** (interrupt IN + bulk OUT + bulk IN) and **interface 1** (isochronous OUT + isochronous IN, with several alternate settings used to switch voice bandwidth on demand). Common endpoint numbers are as follows (take the actual descriptor as authoritative):

| Endpoint (typical number) | Type | Direction | HCI packet carried |
|---|---|---|---|
| EP0 | Control | Bidirectional | **HCI command** (class-specific control request: bmRequestType=0x21, bRequest=0x00, wIndex = interface number, data = command packet) |
| 0x81 | Interrupt | IN | **HCI event** (Connection Complete, Command Complete, and so on) |
| 0x02 / 0x82 | Bulk | OUT / IN | **ACL data** (one each way, host ↔ controller) |
| 0x03 / 0x83 | Isochronous | OUT / IN | **SCO/eSCO voice** (synchronous data stream) |

The key rule: **USB does not use H4's 1-byte packet-type prefix** — the packet type is no longer written in the data; it is implied by "which pipe it travels". The fundamental differences from the UART H4 transport layer are in the table below:

| Comparison | H4 (UART) | HCI over USB |
|---|---|---|
| Type identifier | 1 byte prefixed to each packet: command 0x01 / ACL 0x02 / SCO 0x03 / event 0x04 | No prefix; commands take the control endpoint, events take interrupt IN, ACL takes bulk, SCO takes isochronous |
| HCI command | Shares one UART with events and data | Control transfer (EP0, class request) |
| HCI event | Shared UART | Interrupt IN |
| Flow control | H4 itself has no flow control (it relies on the lower layer); only H5 adds it | USB's native NAK/credit mechanism |
| Voice channel | Often an external PCM line (routed outside HCI) | The isochronous endpoint natively carries SCO |

The several **Alternate Settings** of the SCO isochronous interface correspond to packet sizes under different numbers of simultaneous voice links (for example a small packet for 1 SCO link, a large packet for several); the host switches the alt setting according to the number of SCO connections currently active (Linux btusb does exactly this). Quite a few audio-device firmwares also support routing SCO to a PCM pin rather than USB (routing outside HCI; it is a controller configuration option).

## 4. Master table mapping the four HCI packet types to USB pipes

| HCI packet type | H4 type code | USB pipe | Transfer type | Direction |
|---|---|---|---|---|
| HCI Command | 0x01 | EP0 class-specific request | Control | Host → controller |
| HCI Event | 0x04 | Interrupt IN endpoint | Interrupt | Controller → host |
| ACL Data | 0x02 | Bulk OUT/IN | Bulk | Both ways |
| SCO Data | 0x03 | Isochronous OUT/IN | Isochronous | Both ways |

The internal format of an HCI packet (command header 3 bytes = Opcode 2 bytes + parameter length 1 byte; event header 2 bytes; ACL header 4 bytes including the connection handle; SCO header 3 bytes) belongs to the HCI protocol itself. See [../../50-枝干-无线关联/BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md] for details; it is not expanded here.

### 4.1 Example of a typical descriptor layout

The interface descriptors of an old dongle (such as a CSR8510 design) usually look like this (values follow the physical device; these are common values):

```
Interface 0:
  bInterfaceClass=0xE0, SubClass=0x01, Protocol=0x01, bNumEndpoints=3
  EP 0x81  interrupt IN   bInterval=1        ← HCI events
  EP 0x02  bulk OUT       wMaxPacketSize=64   ← ACL (host → controller)
  EP 0x82  bulk IN        wMaxPacketSize=64   ← ACL (controller → host)
Interface 1 (several alternate settings):
  bAlternateSetting=0: 0 endpoints (saves bandwidth when there is no voice)
  bAlternateSetting=1: EP 0x03 isochronous OUT / EP 0x83 isochronous IN, wMaxPacketSize=9–49, and so on ← SCO
  bAlternateSetting=2..5: isochronous packet size grows step by step (several SCO links active at once)
```

When the host establishes an SCO connection it switches voice bandwidth on demand with `SetInterface(interface 1, alt=N)` — that is the point of an isochronous interface carrying alternate settings.

### 4.2 HCI initialization sequence (first entry into the dongle)

| Step | HCI command | Purpose |
|---|---|---|
| 1 | Reset (0x0C03) | Reset the link layer to a known state |
| 2 | Read Local Version Information | Read the HCI/LL version and vendor, and decide whether a firmware patch must be loaded |
| 3 | Read Buffer Size / LE Read Buffer Size | Obtain the ACL buffer size and count, and plan segmentation |
| 4 | Set Event Mask / LE Set Event Mask | Subscribe to the events that matter |
| 5 | Scan/advertise/connect | Enter normal operation |

## 5. Sequence example of one connection

```mermaid
sequenceDiagram
    autonumber
    participant H as Host (btusb)
    participant C as Controller (dongle)
    Note over H,C: EP0 control transfer
    H->>C: HCI Reset command
    C-->>H: interrupt IN: Command Complete
    H->>C: HCI LE Set Scan Enable
    C-->>H: interrupt IN: Command Complete
    C-->>H: interrupt IN: LE Advertising Report (peripheral found)
    H->>C: HCI LE Create Connection
    C-->>H: interrupt IN: LE Connection Complete
    Note over H,C: bulk pipes
    H->>C: bulk OUT: ACL (ATT write characteristic)
    C-->>H: bulk IN: ACL (ATT response)
    C-->>H: bulk IN: ACL (Notify sent by the device)
```

## 6. Driver and stack binding

| Platform | Transport driver | Description |
|---|---|---|
| Linux | **btusb** (kernel driver) | Takes on the mapping from HCI to USB pipes and registers a generic HCI device with hci_core; the upper BlueZ stack (bluetoothd) provides profiles/services |
| Windows | bthusb.sys / bthport.sys | The USB transport and port driver of the Microsoft Bluetooth stack. After enumerating 0xE0/0x01/0x01 it takes over automatically |
| macOS | System Bluetooth stack | Built-in support for a Bluetooth USB controller (some Mac platforms have already moved to a PCIe/UART form; the protocol is still HCI) |

The complete plug-and-play chain: class-code match → stack binding → (firmware may be loaded first) → HCI Reset → start scanning/advertising, with no user action the whole way.

## 7. Typical chips and firmware loading

Not every dongle leaves the factory fully functional: quite a few Controllers need **the host to download a firmware patch (patch/ROM patch) before HCI works normally**. On Linux, btusb and the vendor submodules (btintel/btbcm/btrtl) pull them from linux-firmware:

| Family | Typical chips | Firmware traits |
|---|---|---|
| CSR (Qualcomm's predecessor) | CSR8510 A10 | Older units are mostly Flash versions that need no load; the market has a large number of "clone CSR8510" parts that behave abnormally, and the Linux kernel has a built-in recognition/marking mechanism |
| Realtek | RTL8761A/B and others | HCI is fully usable only after btusb, through btrtl, requests a ROM patch such as `rtl_bt/rtl8761b_fw.bin` |
| Intel | 7265/8265/AX200/AX210 and others | `intel/ibt-*.sfi` (and .ddc tuning data) must be loaded; btintel does the download and check |
| Broadcom | BCM20702 and others | Needs a `brcm/*.hcd` firmware file (the old BCM2033 once had a dedicated bcm203x loader driver) |

The general firmware-load flow: the device enumerates on USB (the vendor-command/download-mode interface is available at this point) → the host sends a vendor-private HCI/vendor command to load the image → the chip resets/re-enumerates → it formally enters standard HCI mode. Each vendor's private commands differ; details follow its SDK/kernel-driver implementation.

## 8. The practical value of a homemade Bluetooth Host

Because the interface is pure standardized HCI, writing a USB host yourself yields full Bluetooth capability. Common uses:

- An embedded USB Host (such as an MCU with USB OTG, or a Raspberry Pi Zero) adds BLE to a product through a dongle;
- Security research/sniffing: the host side fully controls HCI and can inject custom scan/connect/advertise parameters;
- Protocol study: a few dozen lines of Python (pyusb/libusb) can send and receive HCI commands and events (driverless user-space access is in [../../60-枝干-主机侧与实现/04-libusb与用户态访问.md]);
- A Bluetooth gateway: BLE peripheral data is collected over USB and then reported onward through MQTT/Ethernet.

## 9. Practical points

- HCI commands traveling on control transfers means the command rate is limited by control-pipe throughput (each packet is ≤64 bytes and the command rate is not high, so in practice it is not a bottleneck).
- The event endpoint's bInterval is very small (usually a 1 ms frame), which guarantees low-latency event reporting.
- Isochronous pipes have no retransmission. SCO audio packet loss is tolerated by coding redundancy; a USB reset/suspend interrupts the voice link.
- Clone CSR parts and "fake dongles" are a famous pitfall in the Linux community: enumeration looks normal but behavior is weird, and changing the chip lot usually fixes it.

## Related nodes

- [../../50-枝干-无线关联/BLE-低功耗蓝牙/01-蓝牙体系架构与HCI.md]（the HCI command/event itself）
- [../../10-树干-USB核心/06-四种传输类型.md]（control/interrupt/bulk/isochronous, the four transfers; this file is the best example of using all four together）
- [../../10-树干-USB核心/07-描述符详解.md]（dual interface + alternate-setting descriptor structure）
- [../../60-枝干-主机侧与实现/04-libusb与用户态访问.md]（the user-space path of a homemade Host）
- [../HID-人机接口设备/00-HID概述与定位.md]（a sibling sub-branch of the same kind; a Bluetooth keyboard or mouse enters the stack through this class and is then mapped to HID）
