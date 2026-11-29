---
title: "Overall Architecture of USB Device Firmware"
layer: 枝干/主机侧与实现
section: 固件开发入门
level: 1
doc-path: 60-枝干-主机侧与实现/固件开发入门/01-USB设备固件整体架构.md
---
# Overall Architecture of USB Device Firmware

> 🌳 Place in the knowledge tree: Branch [Host Side and Implementation] → Sub-branch [Getting Started with Firmware] → Leaf
> Previous: [Getting Started with Firmware · Branch Index](00-固件开发入门索引.md) · Next: [02-上电到枚举完成的固件视角](02-上电到枚举完成的固件视角.md)

A USB device = **an MCU with a USB controller + a layered firmware**. USB is a host-scheduled bus: except for remote wakeup, the device never starts a communication on its own. All the firmware has to do is "have the answer ready at the moment the host asks." This article draws the hardware first, then the software layers, and finally says which controller IP common MCUs use.

## 1. Hardware: which parts inside one MCU take part in USB

```mermaid
flowchart TB
    subgraph HOST["Host side"]
        PC["Host / hub port<br/>supplies VBUS 5 V and starts every transaction"]
    end
    subgraph BUS["Bus and board-level hardware"]
        CON["USB connector<br/>VBUS · D+ · D− · GND"]
        PHY["Transceiver PHY<br/>differential TX/RX · 1.5 kΩ pull-up"]
        CLK["48 MHz USB clock<br/>crystal+PLL or clock recovery"]
    end
    subgraph MCU["Device-side MCU"]
        SIE["USB controller IP (SIE)<br/>send and receive packets · CRC · handshake · address match"]
        RAM["Endpoint buffers<br/>dedicated USB RAM or DMA"]
        CPU["CPU core<br/>runs firmware and services interrupts"]
    end
    PC <-->|"① differential data"| CON
    CON --> PHY
    PHY <--> SIE
    CLK --> SIE
    SIE <-->|"② read and write packet data"| RAM
    SIE -->|"③ interrupt: reset / SETUP / transfer complete"| CPU
    CPU -->|"④ fill the buffer, set the valid bit"| RAM
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class PC host
    class CON,PHY,CLK hw
    class SIE,RAM,CPU device
```

| Part | What firmware has to care about | Specification / official basis |
|---|---|---|
| **Clock** | Full-speed (FS) data rate 12.000 Mb/s, tolerance ±0.25% (2500 ppm); low-speed (LS) ±1.5%; high-speed (HS) ±500 ppm. Most FS controllers therefore need one accurate 48 MHz clock | USB 2.0 §7.1.11; RP2040 Datasheet §4.1.2.1: "requires clk_usb to be running at 48 MHz" |
| **Pull-up resistor** | A full-speed device connects 1.5 kΩ ±5% on D+ to 3.3 V. The host uses that to discover "a device is attached." Many MCUs put it on-chip, controlled by one register bit, and firmware **connects it only when ready** | USB 2.0 §7.1.5.1; TinyUSB porting guide `dcd_connect()`/`dcd_disconnect()` |
| **PHY** | An FS/LS PHY is usually integrated on-chip. HS needs a high-speed PHY, sometimes integrated on-chip and sometimes an external ULPI PHY chip | See section 1 of [03-设备端固件栈](../03-设备端固件栈.md) |
| **SIE (serial interface engine)** | Hardware automatically does SYNC, bit stuffing, CRC, handshake, and address matching. Firmware only handles events such as "a packet arrived / a packet was sent" | RP2040 Datasheet §4.1.1.1: "The USB controller hardware handles the low level USB protocol" |
| **Endpoint buffers** | Each endpoint has one transmit/receive buffer. The RP2040 has 4 kB of DPSRAM, of which 3840 bytes can be buffers (equivalent to 60 buffers of 64 bytes) | RP2040 Datasheet §4.1.1.1 |
| **VBUS detection** | A self-powered device must detect VBUS and must not pull up D+ when VBUS is absent. For a bus-powered device, having power means it is already attached | USB 2.0 §7.2.1; ESP-USB documentation "Self-Powered Device" |

## 2. Software: a five-layer firmware architecture

```mermaid
flowchart TB
    subgraph FW["Device firmware (running on the MCU)"]
        APP["⑤ Application layer<br/>key scan, sensors, business logic"]
        CLS["④ Class driver<br/>HID / CDC / MSC / DFU / Vendor"]
        CORE["③ USB device core (chapter 9)<br/>standard requests, descriptors, state machine"]
        DCD["② Controller driver DCD / UDC<br/>endpoint on/off, send and receive, interrupt translation"]
        BSP["① Board support and HAL<br/>clock, pins, interrupt vectors"]
    end
    subgraph HW["Hardware"]
        IP["USB controller IP + PHY"]
    end
    APP -->|"send a report / read data"| CLS
    CLS -->|"class requests, endpoint data"| CORE
    CORE -->|"open endpoints, send a ZLP, set the address"| DCD
    DCD --> BSP
    BSP --> IP
    IP -.->|"interrupt events ↩ callbacks layer by layer"| DCD
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class APP,CLS,CORE,DCD,BSP device
    class IP hw
```

Solid lines are "calls downward," and the dashed line is "interrupt events callback upward." The lower the layer, the more it depends on the chip; the higher the layer, the more portable it is. Changing MCUs, in theory, means changing only ① and ②.

| Layer | Responsibility | TinyUSB | ST USB Device Library | Zephyr device_next |
|---|---|---|---|---|
| ⑤ Application | Business logic; provide data in callbacks | `main.c` + `tud_*_cb()` callbacks | `usbd_<class>_if.c` interface files | Application + `usbd_msg_register_cb()` |
| ④ Class driver | Class descriptors, class requests, class endpoint data format | `src/class/hid/hid_device.c` and others | `Class/HID/Src/usbd_hid.c` and others | `subsys/usb/device_next/class/` |
| ③ Device core | Chapter 9 standard requests, configuration switching, the EP0 control transfer | `src/device/usbd.c`, `usbd_control.c` | `Core/Src/usbd_core.c`, `usbd_ctlreq.c`, `usbd_ioreq.c` | `subsys/usb/device_next/` (the USBD core) |
| ② Controller driver | Wrap register operations as "open endpoint / send packet / receive packet / STALL"; translate interrupts into events | `src/portable/<vendor>/<IP>/dcd_*.c` | `usbd_conf.c` (glue) → HAL PCD | `drivers/usb/udc/` (the UDC driver API) |
| ① Board / HAL | Clock tree, pin mux, interrupt priority | `hw/bsp/<board>/` (`board_init()`) | CubeMX-generated `SystemClock_Config()` + HAL | Devicetree + SoC support |

> 💡 **Do little work in the interrupt**: TinyUSB pushes every USB interrupt event into a queue and handles it back in task context (`tud_task()`). The official README's own words are "all interrupts deferred to non-ISR task functions". Callbacks can then safely call class APIs, and hooking an RTOS is easier. The ST library handles standard requests directly in the HAL PCD interrupt callback, so those callbacks should be as short as possible.

## 3. Which controller IP common MCUs use

Layer ②, the one closest to the hardware in the firmware layering, depends on which vendor's USB controller IP is integrated in the chip. The same IP has the same register model, so the driver can be reused. The table below is taken from TinyUSB's official "Supported CPUs" table (consulted 2026-11). The Driver column is the corresponding DCD driver name in TinyUSB:

| Controller IP (TinyUSB driver name) | Origin | Representative chips | Speed |
|---|---|---|---|
| `dwc2` | Synopsys DesignWare USB 2.0 OTG | STM32 F2/F4/F7/H7/N6, STM32 F105/107, ESP32-S2/S3/P4, GD32VF103, Infineon XMC4500, Silabs EFM32GG12, Nordic nRF54 | FS; HS on some parts |
| `stm32_fsdev` | ST full-speed device peripheral (dedicated PMA packet-buffer RAM) | STM32 F0/F1(102/103)/F3/L0/L1/G0/G4/C0/U0, some compatible chips (APM32, AT32 F403a/407, CH32V20x) | FS |
| `ci_hs` / `ci_fs` | ChipIdea controller | NXP i.MX RT 10xx/11xx, LPC18/43, Kinetis KL, MCX, HPMicro HPM6750 | HS / FS |
| `lpc_ip3511` / `lpc_ip3516` | NXP's own IP | LPC11u/13/15/51u/54/55 | FS / HS |
| `musb` | Mentor controller | TI TM4C123/MSP432E4, ADI MAX32, PIC32MZ, Allwinner F1C100s | FS / HS |
| `nrf5x` | Nordic's own USBD | nRF52, nRF53 (the table notes that only EP8 supports isochronous transfers) | FS |
| `rp2040` | Raspberry Pi's own controller | RP2040, RP2350 | FS |
| `samd` | Microchip's own | SAMD11/21/51, SAME5x, SAML21/22 | FS |
| `rusb2` | Renesas's own | RA4M1/4M3/6M1/6M5, RX63N/65N/72N | FS; RA6M5 HS |

> ⚠️ Different parts in the same family can be different IP: in STM32 F1, 102/103 are `stm32_fsdev`, but 105/107 are `dwc2`; in STM32 L4, 4x2/4x3 are `stm32_fsdev`, and 4x5/4x6 are `dwc2`. Before porting, follow the USB chapter of the chip reference manual.

**Why the IP matters**: the same "set address" action is written differently on different IP (see section 4 of [03-EP0控制传输与端点状态机](03-EP0控制传输与端点状态机.md)). Endpoint count, buffer size, and whether double buffering and DMA are supported are also decided by the IP, and they directly limit how large a composite device you can build.

## 4. How one data exchange flows between the layers

Take "a key is pressed on a keyboard, and the host reads the report" as the example:

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Host
    participant H as Host controller
    end
    box rgba(207,250,254,0.45) Hardware
    participant S as USB controller SIE
    end
    box rgba(243,232,255,0.45) Device firmware
    participant D as Controller driver DCD
    participant C as Class driver HID
    participant A as Application
    end
    A->>C: Submit an 8-byte report
    C->>D: Start a transfer on EP 0x81
    D->>S: Fill the buffer, set "valid"
    Note over H,S: The host polls at bInterval
    H->>S: IN token (EP1)
    S-->>H: DATA0/1 + report
    H->>S: ACK
    S--)D: Interrupt: EP1 complete
    D--)C: Transfer-complete event
    C--)A: The next one may be sent
```

When the data is not ready, the SIE automatically replies NAK, and the host asks again on the next period. Firmware does not need to, and should not, "wait" for the host inside an interrupt.

## Sources

- USB 2.0 specification §7.1.5.1 (pull-up resistor RPU 1.5 kΩ ±5%), §7.1.11 (data-rate tolerance), §7.2.1 (power), §8.4.6 (handshake response) <https://www.usb.org/document-library/usb-20-specification>
- RP2040 Datasheet §4.1 (USB: 4 kB DPSRAM, 3840 bytes of buffer, clk_usb must be 48 MHz) <https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf>
- TinyUSB README (Supported CPUs table; "all interrupts deferred to non-ISR task functions") <https://github.com/hathach/tinyusb>
- TinyUSB porting guide Porting (`dcd_init`, `dcd_connect`, `dcd_int_handler`, `dcd_edpt_xfer`) <https://docs.tinyusb.org/en/latest/>
- ST USB Device Library repository (the two modules Core / Class) <https://github.com/STMicroelectronics/stm32_mw_usb_device>
- Zephyr USB device support (UDC driver API and USB device stack layering) <https://docs.zephyrproject.org/latest/services/connectivity/usb/device_next/usb_device.html>
- ESP-USB Programming Guide · USB Device Stack (based on TinyUSB; the ESP32-S3 self-powered case must detect VBUS) <https://docs.espressif.com/projects/esp-usb/en/latest/esp32s3/usb_device.html>

## Related nodes

- Advanced: [Device-Side Firmware Stack](../03-设备端固件栈.md) (peripheral IP speed and PHY, endpoint buffers and double buffering)
- Protocol: [Architecture and Layered Model](../../10-树干-USB核心/02-体系架构与分层模型.md) · [Physical Layer and Electrical Characteristics](../../10-树干-USB核心/03-物理层与电气特性.md)
- Next: [02-上电到枚举完成的固件视角](02-上电到枚举完成的固件视角.md)
