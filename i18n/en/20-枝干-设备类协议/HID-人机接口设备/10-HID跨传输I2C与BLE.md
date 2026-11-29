---
title: "HID Across Transports: I2C and BLE"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md
---
# HID Across Transports: I2C and BLE

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → leaf [across transports]
> ⬆️ Parent: [00-HID概述与定位.md](00-HID概述与定位.md)

## 1. A transport-independent layered model

The essence of HID is: **the report-descriptor layer is decoupled from the transport layer**. Usage / Item / report-format definitions have nothing to do with "how the bytes travel," so the same report descriptor can run on four transports:

```mermaid
flowchart TB
    A["Application semantics: Usage Tables + report descriptor<br/>(the same one, unchanged)"] --> B1["USB-HID<br/>control pipe + interrupt endpoints"]
    A --> B2["HID over I2C<br/>registers + commands"]
    A --> B3["HID over SPI"]
    A --> B4["Bluetooth HID / HOGP (BLE)<br/>GATT characteristics"]
    B1 --> C1["USB host"]
    B2 --> C2["Embedded host (touch built into an EC/SoC)"]
    B4 --> C3["Phone / PC Bluetooth stack"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B1,B2,B3,B4,C1,C2,C3 state
```

A descriptor parser needs only three services: **read the report descriptor, send Input reports, receive Output/Feature reports**. Each of the three transport stacks implements those three services with local primitives, and the layer above is reused.

## 2. HID over I2C

The de facto standard for a laptop's built-in touchpad / touch screen / sensor hub (led by Microsoft; the specification is *HID over I2C Protocol Specification*, landing with the ACPI 5.0 ecosystem).

### 2.1 Device discovery and where the descriptor lives

- The device is declared in an ACPI table (`_HID` hardware ID + `_CRS` hung under an I2C controller; the register address of the descriptor is returned by the ACPI `_DSM` function);
- The host reads the **HID descriptor** from that address (the structure differs from the USB HID class descriptor, but it likewise starts with `wHIDDescLength/bcdVersion`), which gives the address of each function register.

### 2.2 Standard registers

The specification fixes the following 16-bit register addresses for I2C-HID (offsets inside the device):

| Register | Address | Role |
|---|---|---|
| Report descriptor register | `0x0020` | Read the report descriptor from here (the same USB-style descriptor) |
| Input report register | `0x0021` | The host reads an Input report; the device may also notify with an interrupt pin plus an active read |
| Output report register | `0x0022` | The host writes an Output report |
| Command register | `0x0023` | The host writes a command (16 bits: opcode + parameters) |
| Data register | `0x0024` | Parameter / return-data channel of a command |

### 2.3 Command set

The command set mirrors the USB class requests, plus power control: `RESET`, `GET_REPORT`, `SET_REPORT`, `GET_IDLE`, `SET_IDLE`, `GET_PROTOCOL`, `SET_PROTOCOL`, `SET_POWER` (`SET_POWER` takes ON/SLEEP). Workflow: power on → RESET (interrupt after the device is ready) → read the report descriptor → register the Input interrupt → normal operation. The main difference from USB is **no enumeration and no endpoints; everything is a register read or write**. Power is always supplied, and SET_POWER manages the power state.

```mermaid
sequenceDiagram
    autonumber
    participant H as Host (touchpad driver)
    participant D as I2C-HID touchpad
    Note over D: ACPI _DSM gives the HID descriptor address
    H->>D: read the HID descriptor
    D-->>H: register map (0x20–0x24) + bcdVersion
    H->>D: command: RESET
    D-->>H: interrupt pin: ready
    H->>D: read 0x0020 → report descriptor
    Note over H: reuse the same parser as USB
    loop While running
        D-->>H: touch event → pull the interrupt pin low
        H->>D: read 0x0021 → Input report
    end
```

### 2.4 The length prefix of an Input report

An I2C-HID report has an "envelope": the first 2 bytes read from the Input register (`0x0021`) are a **16-bit little-endian length** (the number of report bytes that follow), and only then comes the report body (when the descriptor uses a Report ID, the first byte is the ID). The device notifies "there is a new report" by **pulling an interrupt pin (GPIO) low**, and the host then starts an I2C read — notification and data are separate. That is the essential difference from the USB polling model.

## 3. HID over SPI, briefly

Some platforms (especially embedded touch / sensors) carry HID on SPI. The protocol shape is the same family as the I2C version: register-style access of descriptor + registers + commands, trading SPI's high throughput for lower read latency. Structure and details follow the corresponding specification text. This article does not expand on them.

## 4. Bluetooth: HID Profile and HOGP

### 4.1 Classic Bluetooth HID Profile

The HID Profile on BR/EDR is carried on L2CAP channels (a control channel + an interrupt channel). The messages likewise mirror USB class requests (GET_REPORT/SET_REPORT/SET_PROTOCOL...) and the three report types. This was the mainstream scheme for wireless keyboards and mice before BLE spread.

### 4.2 HID over GATT (HOGP)

On the BLE side, the Bluetooth SIG's *HID over GATT Specification (HOGP)* hangs HID on a GATT service:

| GATT object | Role |
|---|---|
| HID Service (UUID 0x1812) | Carries the whole HID |
| **Report Map characteristic** | **Its contents are that USB report-descriptor byte stream** |
| Report characteristics (Input/Output/Feature) | One characteristic per report, labeled by a Report Reference descriptor (Report ID, report type) |
| HID Information / HID Control Point | Protocol state, suspend / wake control |
| Protocol Mode characteristic | Boot/Report protocol switch |

After the host parses the Report Map it uses **the same HID parser** to generate input events delivered to the system — a USB keyboard and a BLE keyboard are indistinguishable to the OS input subsystem. Full GATT detail is in [07-HOGP-HIDoverGATT.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md).

## 5. A 2.4 GHz private dongle and dual-mode devices

Another common shape of a wireless keyboard or mouse is **a 2.4 GHz private protocol + a USB dongle**:

```mermaid
flowchart LR
    M["Wireless mouse"] <-->|"2.4 GHz private protocol<br/>(low latency / private framing)"| D["USB dongle"]
    D -->|"USB: standard HID reports"| P["PC"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class M,D,P state
```

- Between the mouse and the dongle is a vendor-private radio protocol (its own scheduling, retransmission, and encryption). **On the USB side the dongle pretends to be a standard USB-HID keyboard and mouse** (often a composite device with separate keyboard and mouse interfaces);
- The PC side needs no driver — all the translation is in the dongle firmware (private report ↔ USB-HID report);
- The cost: the dongle occupies a USB port, and the private protocol is closed. The benefit: it is not affected by Bluetooth-stack latency jitter, and 1000 Hz is easy to reach.

A **USB + Bluetooth dual-mode** device (for example the "receiver / Bluetooth" dual use of a mainstream office keyboard or mouse): the device stores **the same report descriptor**. On a USB connection it enumerates as USB-HID; on a Bluetooth connection it exposes a Report Map through HOGP — the report format is identical byte for byte on both ends, and host-side state (modifier lock and so on) is reset by the device when the transport switches. Switching transport with a switch is, in essence, "change the pipe, not the protocol."

## 6. Comparison of the three transports

| Dimension | USB-HID | I2C-HID | HOGP (BLE) |
|---|---|---|---|
| Device discovery | Bus enumeration | ACPI declaration + `_DSM` addressing | GATT service discovery |
| Fetching the report descriptor | GET_DESCRIPTOR(0x22) | Read register 0x0020 | Read the Report Map characteristic |
| Input-report channel | Interrupt IN polling | Read register 0x0021 (interrupt-pin notification) | Report characteristic Notify |
| Output/Feature | SET_REPORT / interrupt OUT | Write register 0x0022 / commands | Write characteristic |
| Protocol / Idle control | Class requests | Command register | Characteristics such as Protocol Mode |
| Power model | Bus power + suspend / remote wakeup | Always powered + SET_POWER | Connection interval + peripheral power policy |
| Latency | bInterval floor (125 µs–) | I2C rate + host scheduling | Connection interval (7.5 ms–) + slave latency |
| Typical devices | External keyboard, mouse, gamepad | Laptop built-in touch, sensor hub | Wireless keyboard, mouse, gamepad connected directly |

## 7. Choosing a transport

```mermaid
flowchart TB
    Q1(["Device shape?"]) -->|"external / hot-pluggable"| USB["USB-HID<br/>the most general"]
    Q1 -->|"built into a laptop (routed on the board)"| Q2(["Which bus is brought out?"])
    Q2 -->|"I2C (2 wires, low cost)"| I2C["HID over I2C"]
    Q2 -->|"SPI (high throughput, low latency)"| SPI["HID over SPI"]
    Q1 -->|"wireless"| Q3(["Priority?"])
    Q3 -->|"compatibility / no dongle"| BLE["HOGP (BLE)"]
    Q3 -->|"1000 Hz / competitive latency"| DONGLE["2.4 GHz private protocol + USB dongle"]
    USB --> SAME["All four paths share the same<br/>report descriptor"]
    I2C --> SAME
    BLE --> SAME
    DONGLE --> SAME
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class USB,I2C,SPI,BLE,DONGLE,SAME state
    class Q1,Q2,Q3 decision
```

Extra notes:

- Common ACPI hardware IDs for an I2C-HID device include `MSFT0001` and `ACPI0C50` (follow the platform ACPI table and the specification version);
- The register / command model of SPI-HID is the same family as the I2C version. The choice is mainly which bus the SoC brings out, and the latency budget;
- For a dongle scheme, "the same report descriptor" shows up on the dongle's USB side: the private radio protocol is translated into a standard HID report inside the dongle.

## 8. An engineering checklist for moving across transports

1. Before **reusing a report descriptor byte for byte**, confirm the transport-layer limits: the width of the I2C-HID report-length register, and the HOGP MTU (ATT_MTU affects the Notify payload);
2. Whether the Boot protocol is supported is independent of the transport, but it is often omitted on BLE (a phone stack does not need it);
3. Report ID planning must fit the narrowest transport (some I2C host controllers buffer on a 4-byte alignment);
4. Mapping remote-wakeup semantics: USB → Resume signal; I2C → GPIO interrupt; BLE → the peripheral triggers a connection event. The latency / power budgets of the three are completely different. Do not assume they match.

## Related nodes

- Parent: [00-HID概述与定位.md](00-HID概述与定位.md)
- USB-side mechanism: [01-HID描述符.md](01-HID描述符.md) | [04-传输与类特定请求.md](04-传输与类特定请求.md)
- BLE-side detail: [07-HOGP-HIDoverGATT.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md)
- Application branch: [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md) (the largest user of I2C-HID)
- Trunk support: [02-体系架构与分层模型.md](../../10-树干-USB核心/02-体系架构与分层模型.md)
