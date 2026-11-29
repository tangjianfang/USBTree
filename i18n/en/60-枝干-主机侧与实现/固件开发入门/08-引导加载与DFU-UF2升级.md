---
title: "Bootloaders and Firmware Update: DFU and UF2"
layer: 枝干/主机侧与实现
section: 固件开发入门
level: 2
doc-path: 60-枝干-主机侧与实现/固件开发入门/08-引导加载与DFU-UF2升级.md
---
# Bootloaders and Firmware Update: DFU and UF2

> 🌳 Place in the knowledge tree: Branch [Host Side and Implementation] → Sub-branch [Getting Started with Firmware] → Leaf
> Previous: [07-低功耗-挂起与远程唤醒](07-低功耗-挂起与远程唤醒.md) · Next: [09-固件调试排障决策树](09-固件调试排障决策树.md)

After a product ships, the user usually has no debugger, so updating firmware can only go over USB. The approach is to put a small **bootloader** in Flash. It is itself a USB device, and it is responsible for writing the new firmware into the application area. This article covers the structure of a bootloader and the two most common USB update methods: the USB-IF standard **DFU 1.1**, and the **UF2** drag-and-drop format proposed by Microsoft. The DFU protocol itself (state machine, requests, file suffix, DfuSe) is in [DFU Firmware Update](../../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md).

## 1. Flash partitions and the boot flow

The diagram below only sketches how the partitions relate. The address and size of each region follow the specific chip and project configuration.

```mermaid
flowchart TB
    subgraph FLASH["On-chip Flash (sketch)"]
        BL["Bootloader region<br/>runs first at power-on; write-protect it"]
        APP["Application firmware region<br/>the firmware that does the normal work"]
        META["Parameters / check region (optional)<br/>version, CRC, signature"]
    end
    subgraph BOOT["The bootloader after power-on"]
        R["① Reset entry"]
        Q(["② Enter update mode?"])
        V(["③ Did the application-area check pass?"])
        J["④ Jump to the application"]
        U["⑤ Enumerate as an update device<br/>DFU / UF2 drive / vendor protocol"]
    end
    R --> Q
    Q -->|"❌ not needed"| V
    Q -->|"✅ button / magic word / application request"| U
    V -->|"✅ passed"| J
    V -.->|"❌ corrupt or empty"| U
    J --> APP
    U -->|"write the new firmware"| APP
    BL --> R
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class BL,APP,META device
    class R,J,U state
    class Q,V decision
```

Common ways to enter update mode:

| Trigger | How | Example |
|---|---|---|
| Hold a key at power-on | The bootloader reads the pin level | The RP2040 BOOTSEL button (ROM bootloader); the STM32 BOOT0 pin enters the on-chip system bootloader |
| Application request | The application writes a "magic word" in retained RAM and then does a software reset; the bootloader enters update mode when it sees it | A common practice in a homegrown bootloader (each implementation is its own) |
| DFU_DETACH | The host sends `DFU_DETACH` to the runtime DFU interface, then resets the bus, and the device re-enumerates in DFU mode | DFU 1.1 §5.1 |
| Invalid application area | A failed check automatically stays in the bootloader, to avoid "bricking" | Every bootloader should do this |

## 2. Two USB update methods

### 2.1 DFU 1.1: a standard device class

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Host
    participant H as A tool such as dfu-util
    end
    box rgba(243,232,255,0.45) Device
    participant A as Application firmware (runtime DFU interface)
    participant B as Bootloader (DFU mode)
    end
    H->>A: DFU_DETACH (interface request)
    H->>A: Bus reset
    A->>B: A reset arrives within the timer → switch to DFU mode
    Note over H,B: Re-enumerate in DFU mode: interface class FEh / subclass 01h / protocol 02h
    loop each block
        H->>B: DFU_DNLOAD block n
        H->>B: DFU_GETSTATUS, wait bwPollTimeout while Flash is written
    end
    H->>B: DFU_DNLOAD with length 0, announcing the end
    B->>B: Check, then enter the application
```

- Runtime interface protocol 01h and DFU-mode interface protocol 02h both hang under application-specific class FEh, subclass 01h (DFU 1.1 §4.1, §4.2).
- `bmAttributes` bit 3 `bitWillDetach` = 1 means that after receiving `DFU_DETACH` the device disconnects and reconnects by itself; otherwise it waits for the host to reset (DFU 1.1 §5.1).
- All data travels on the EP0 control transfer, and no extra endpoint is needed. When writing Flash is slow, `bwPollTimeout` in GETSTATUS tells the host how long to wait.
- The USB DFU of the STM32 on-chip system bootloader uses ST's extended DfuSe (VID 0x0483 / PID 0xDF11). Details are in the DFU article.

### 2.2 UF2: drag it onto a drive and it updates

UF2 is a file format Microsoft designed for MakeCode. The bootloader enumerates itself as an **MSC mass-storage device** (a USB drive), and the user copies a `.uf2` file onto it. The file is made of independent 512-byte blocks. Each block carries a target address, which lines up exactly with an MSC 512-byte sector write:

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 4 | First magic | `0x0A324655` ("UF2\n") |
| 4 | 4 | Second magic | `0x9E5D5157` |
| 8 | 4 | Flags | For example `0x00002000` = familyID is present |
| 12 | 4 | Flash address to write | |
| 16 | 4 | Data byte count of this block | Often 256 |
| 20 | 4 | Block sequence number | Starting at 0 |
| 24 | 4 | Total block count | |
| 28 | 4 | File size or chip family ID (familyID) | |
| 32 | 476 | Data, padded with 0 | |
| 508 | 4 | Final magic | `0x0AB16F30` |

Every field (except the data) is 32-bit little-endian (microsoft/uf2 README). The bootloader only has to recognize the magic and write Flash at the address. Non-UF2 blocks that the operating system writes, such as the FAT and hidden files, are ignored.

**The RP2040 ROM implementation** (RP2040 Datasheet §2.8.4): power on while holding BOOTSEL, and a 128 MB FAT16 drive named RPI-RP2 appears. Every block must carry familyID `0xe48bff56` and a data length of 256. After one valid UF2 file has been received in full, it resets automatically and runs the new firmware. The same ROM also provides a vendor-class PICOBOOT interface, which `picotool` uses for advanced operations such as read, write, and verify.

### 2.3 How to choose

| | DFU 1.1 | UF2 (MSC) | Vendor serial / private protocol |
|---|---|---|---|
| Host side | Needs a tool such as dfu-util; a browser can implement it with WebUSB | Needs no tool at all; the OS ships a USB-drive driver | Needs a vendor tool |
| Device side | Uses only EP0; the code is small | Must implement MSC plus a fake FAT file system; the code is larger | Depends on the protocol |
| Standardization | A USB-IF device-class specification | A Microsoft open-source format (MIT) | None |
| Typical | STM32 system bootloader (DfuSe), the TinyUSB DFU class | RP2040 ROM, Adafruit tinyuf2, many SAMD/nRF52840 boards | Nordic MCUboot serial recovery (over CDC ACM), ESP32 esptool (UART ROM) |

## 3. Bootloader design checklist

| # | Point | Reason |
|---|---|---|
| 1 | Write-protect the bootloader region. The update flow never erases itself | If power is lost during an update, you can still start over |
| 2 | Check the application area (CRC or a signature) before jumping. On failure, stay in the bootloader | Avoid jumping into a half-written firmware |
| 3 | Before the jump, turn off the USB controller and interrupts, reset the peripherals, then set the stack pointer and the vector table | Otherwise the controller is in an unknown state when the application initializes USB |
| 4 | Use a different PID or interface protocol in update mode | The host can tell "application" from "update mode" and bind the right driver |
| 5 | While writing Flash, hold the host with NAK / `bwPollTimeout`. Do not block inside an interrupt | Meet the request time limits (section 4 of [article 02](02-上电到枚举完成的固件视角.md)) |
| 6 | Consider signature checking for production firmware | Prevent malicious firmware (see [USB Security and BadUSB](../../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)) |

Items 1–4 are general engineering practice and do not come from a particular specification. The concrete jump code (for example a Cortex-M setting MSP and `SCB->VTOR`) follows the chip vendor's application note (**to be verified**: cite the corresponding AN for the specific chip).

## Sources

- DFU 1.1: §4.1/§4.2 (runtime and DFU-mode interface descriptors), §5.1 (DFU_DETACH and bitWillDetach), §6 (Transfer Phase: download and upload) <https://www.usb.org/document-library/device-firmware-upgrade-11-new-version-31-aug-2004>
- microsoft/uf2 README (512-byte blocks, magic, flags, familyID) <https://github.com/microsoft/uf2>
- RP2040 Datasheet §2.8.4 (the RPI-RP2 drive, UF2 requirements, familyID 0xe48bff56), §2.8.5 (the PICOBOOT interface) <https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf>
- picotool <https://github.com/raspberrypi/picotool>
- Nordic Developer Academy: DFU over USB (MCUboot serial recovery over CDC ACM) <https://academy.nordicsemi.com/courses/nrf-connect-sdk-intermediate/lessons/lesson-9-bootloaders-and-dfu-fota/topic/exercise-4-dfu-over-usb/>
- TinyUSB README (DFU: DFU mode (WIP) and Runtime) <https://github.com/hathach/tinyusb>

## Related nodes

- Protocol details: [DFU Firmware Update](../../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) · [MSC Overview and BOT](../../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md)
- Flashing from a browser: [WebUSB and Vendor-Specific Classes](../../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)
- Next: [09-固件调试排障决策树](09-固件调试排障决策树.md)
