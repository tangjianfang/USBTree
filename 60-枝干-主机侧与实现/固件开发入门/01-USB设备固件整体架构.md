---
title: "USB 设备固件整体架构"
layer: 枝干/主机侧与实现
section: 固件开发入门
level: 1
doc-path: 60-枝干-主机侧与实现/固件开发入门/01-USB设备固件整体架构.md
---
# USB 设备固件整体架构

> 🌳 知识树位置: 枝干[主机侧与实现] → 分枝[固件开发入门] → 叶
> 上一篇: [固件开发入门 · 分枝索引](00-固件开发入门索引.md) · 下一篇: [02-上电到枚举完成的固件视角](02-上电到枚举完成的固件视角.md)

一台 USB 设备 = **一块带 USB 控制器的 MCU + 一套分层固件**。USB 是主机调度的总线：除了远程唤醒，设备从不主动发起通信，固件的全部工作就是"在主机来问的那一刻，已经把答案准备好"。本文先画硬件，再画软件分层，最后给出常见 MCU 用的是哪种控制器 IP。

## 一、硬件：一颗 MCU 里哪些部件参与 USB

```mermaid
flowchart TB
    subgraph HOST["主机侧"]
        PC["主机 / 集线器端口<br/>提供 VBUS 5V，发起所有事务"]
    end
    subgraph BUS["总线与板级硬件"]
        CON["USB 连接器<br/>VBUS · D+ · D− · GND"]
        PHY["收发器 PHY<br/>差分收发 · 1.5 kΩ 上拉"]
        CLK["48 MHz USB 时钟<br/>晶振+PLL 或时钟恢复"]
    end
    subgraph MCU["设备侧 MCU"]
        SIE["USB 控制器 IP（SIE）<br/>收发包 · CRC · 握手 · 地址匹配"]
        RAM["端点缓冲区<br/>专用 USB RAM 或 DMA"]
        CPU["CPU 内核<br/>运行固件，响应中断"]
    end
    PC <-->|"① 差分数据"| CON
    CON --> PHY
    PHY <--> SIE
    CLK --> SIE
    SIE <-->|"② 读写包数据"| RAM
    SIE -->|"③ 中断：复位/SETUP/传输完成"| CPU
    CPU -->|"④ 填缓冲、置有效位"| RAM
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class PC host
    class CON,PHY,CLK hw
    class SIE,RAM,CPU device
```

| 部件 | 固件要关心什么 | 规范 / 官方依据 |
|---|---|---|
| **时钟** | 全速（FS）数据率 12.000 Mb/s，允差 ±0.25%（2500 ppm）；低速（LS）±1.5%；高速（HS）±500 ppm。大多数 FS 控制器因此要一路精确的 48 MHz | USB 2.0 §7.1.11；RP2040 Datasheet §4.1.2.1："requires clk_usb to be running at 48 MHz" |
| **上拉电阻** | 全速设备在 D+ 上接 1.5 kΩ ±5% 到 3.3 V，主机靠它发现"有设备接入"。很多 MCU 把它做在片内，由一个寄存器位控制，固件**准备好了再接上** | USB 2.0 §7.1.5.1；TinyUSB 移植指南 `dcd_connect()`/`dcd_disconnect()` |
| **PHY** | FS/LS PHY 多数集成在片内；HS 需要高速 PHY，有的片内集成，有的要外接 ULPI PHY 芯片 | 见 [03-设备端固件栈](../03-设备端固件栈.md) 第一节 |
| **SIE（串行接口引擎）** | 硬件自动完成 SYNC、位填充、CRC、握手和地址匹配；固件只处理"包已到/包已发走"这类事件 | RP2040 Datasheet §4.1.1.1："The USB controller hardware handles the low level USB protocol" |
| **端点缓冲区** | 每个端点一块收发缓冲。RP2040 有 4 kB DPSRAM，其中 3840 字节可作缓冲（相当于 60 个 64 字节缓冲） | RP2040 Datasheet §4.1.1.1 |
| **VBUS 检测** | 自供电设备必须检测 VBUS，没有 VBUS 时不能上拉 D+；总线供电设备有电就意味着已接入 | USB 2.0 §7.2.1；ESP-USB 文档 "Self-Powered Device" |

## 二、软件：五层固件架构

```mermaid
flowchart TB
    subgraph FW["设备固件（运行在 MCU 上）"]
        APP["⑤ 应用层<br/>按键扫描、传感器、业务逻辑"]
        CLS["④ 类驱动<br/>HID / CDC / MSC / DFU / Vendor"]
        CORE["③ USB 设备核心（第 9 章）<br/>标准请求、描述符、状态机"]
        DCD["② 控制器驱动 DCD / UDC<br/>端点开关、收发、中断翻译"]
        BSP["① 板级与 HAL<br/>时钟、引脚、中断向量"]
    end
    subgraph HW["硬件"]
        IP["USB 控制器 IP + PHY"]
    end
    APP -->|"发报告 / 读数据"| CLS
    CLS -->|"类请求、端点数据"| CORE
    CORE -->|"开端点、发 ZLP、设地址"| DCD
    DCD --> BSP
    BSP --> IP
    IP -.->|"中断事件 ↩ 逐层回调"| DCD
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class APP,CLS,CORE,DCD,BSP device
    class IP hw
```

实线是"往下调用"，虚线是"中断事件往上回调"。层次越低越依赖芯片，越高越可移植——换一颗 MCU 理论上只换 ①②。

| 层 | 职责 | TinyUSB | ST USB Device Library | Zephyr device_next |
|---|---|---|---|---|
| ⑤ 应用 | 业务逻辑；在回调里提供数据 | `main.c` + `tud_*_cb()` 回调 | `usbd_<class>_if.c` 接口文件 | 应用 + `usbd_msg_register_cb()` |
| ④ 类驱动 | 类描述符、类请求、类端点数据格式 | `src/class/hid/hid_device.c` 等 | `Class/HID/Src/usbd_hid.c` 等 | `subsys/usb/device_next/class/` |
| ③ 设备核心 | 第 9 章标准请求、配置切换、EP0 控制传输 | `src/device/usbd.c`、`usbd_control.c` | `Core/Src/usbd_core.c`、`usbd_ctlreq.c`、`usbd_ioreq.c` | `subsys/usb/device_next/`（USBD 核心） |
| ② 控制器驱动 | 把寄存器操作封装成"开端点/发包/收包/STALL"；中断翻译成事件 | `src/portable/<厂商>/<IP>/dcd_*.c` | `usbd_conf.c`（胶水）→ HAL PCD | `drivers/usb/udc/`（UDC 驱动 API） |
| ① 板级/HAL | 时钟树、引脚复用、中断优先级 | `hw/bsp/<板子>/`（`board_init()`） | CubeMX 生成的 `SystemClock_Config()` + HAL | Devicetree + SoC 支持 |

> 💡 **中断里少做事**：TinyUSB 把所有 USB 中断事件压进队列，回到任务上下文（`tud_task()`）再处理；官方 README 原话是 "all interrupts deferred to non-ISR task functions"。这样回调里可以安全地调用类 API，也方便接 RTOS。ST 库则直接在 HAL 的 PCD 中断回调里处理标准请求，回调要尽量短。

## 三、常见 MCU 用的是哪种控制器 IP

固件分层里最贴近硬件的 ② 层，取决于芯片里集成的是哪家的 USB 控制器 IP。同一种 IP 的寄存器模型相同，驱动可以复用。下表摘自 TinyUSB 官方 "Supported CPUs" 表（2026-11 查阅），列名 Driver 即 TinyUSB 中对应的 DCD 驱动名：

| 控制器 IP（TinyUSB 驱动名） | 来历 | 代表芯片 | 速度 |
|---|---|---|---|
| `dwc2` | Synopsys DesignWare USB 2.0 OTG | STM32 F2/F4/F7/H7/N6、STM32 F105/107、ESP32-S2/S3/P4、GD32VF103、Infineon XMC4500、Silabs EFM32GG12、Nordic nRF54 | FS；部分型号 HS |
| `stm32_fsdev` | ST 全速设备外设（专用 PMA 包缓冲 RAM） | STM32 F0/F1(102/103)/F3/L0/L1/G0/G4/C0/U0、部分兼容芯片（APM32、AT32 F403a/407、CH32V20x） | FS |
| `ci_hs` / `ci_fs` | ChipIdea 控制器 | NXP i.MX RT 10xx/11xx、LPC18/43、Kinetis KL、MCX、HPMicro HPM6750 | HS / FS |
| `lpc_ip3511` / `lpc_ip3516` | NXP 自有 IP | LPC11u/13/15/51u/54/55 | FS / HS |
| `musb` | Mentor 控制器 | TI TM4C123/MSP432E4、ADI MAX32、PIC32MZ、全志 F1C100s | FS / HS |
| `nrf5x` | Nordic 自有 USBD | nRF52、nRF53（表中注明只有 EP8 支持同步传输） | FS |
| `rp2040` | 树莓派自有控制器 | RP2040、RP2350 | FS |
| `samd` | Microchip 自有 | SAMD11/21/51、SAME5x、SAML21/22 | FS |
| `rusb2` | Renesas 自有 | RA4M1/4M3/6M1/6M5、RX63N/65N/72N | FS；RA6M5 HS |

> ⚠️ 同一系列不同型号可能是不同 IP：STM32 F1 里 102/103 是 `stm32_fsdev`，105/107 却是 `dwc2`；STM32 L4 里 4x2/4x3 是 `stm32_fsdev`，4x5/4x6 是 `dwc2`。移植前以芯片参考手册的 USB 章节为准。

**为什么 IP 很重要**：同一个"设地址"动作，不同 IP 的正确写法不同（见 [03-EP0控制传输与端点状态机](03-EP0控制传输与端点状态机.md) 第四节）；端点数量、缓冲区大小、是否支持双缓冲和 DMA 也都由 IP 决定，会直接限制你能做的复合设备有多大。

## 四、一次数据交换在各层间怎么流动

以"键盘按下一个键，主机读到报告"为例：

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) 主机
    participant H as 主机控制器
    end
    box rgba(207,250,254,0.45) 硬件
    participant S as USB 控制器 SIE
    end
    box rgba(243,232,255,0.45) 设备固件
    participant D as 控制器驱动 DCD
    participant C as 类驱动 HID
    participant A as 应用
    end
    A->>C: 提交 8 字节报告
    C->>D: 在 EP 0x81 启动传输
    D->>S: 填缓冲，置"有效"
    Note over H,S: 主机按 bInterval 轮询
    H->>S: IN 令牌（EP1）
    S-->>H: DATA0/1 + 报告
    H->>S: ACK
    S--)D: 中断：EP1 完成
    D--)C: 传输完成事件
    C--)A: 可发下一份
```

数据没准备好时，SIE 会自动回 NAK，主机下一个周期再来问——固件不需要也不应该在中断里"等"主机。

## 参考来源

- USB 2.0 规范 §7.1.5.1（上拉电阻 RPU 1.5 kΩ ±5%）、§7.1.11（数据率允差）、§7.2.1（供电）、§8.4.6（握手应答）<https://www.usb.org/document-library/usb-20-specification>
- RP2040 Datasheet §4.1（USB：4 kB DPSRAM、3840 字节缓冲、clk_usb 必须 48 MHz）<https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf>
- TinyUSB README（Supported CPUs 表；"all interrupts deferred to non-ISR task functions"）<https://github.com/hathach/tinyusb>
- TinyUSB 移植指南 Porting（`dcd_init`、`dcd_connect`、`dcd_int_handler`、`dcd_edpt_xfer`）<https://docs.tinyusb.org/en/latest/>
- ST USB Device Library 仓库（Core / Class 两大模块）<https://github.com/STMicroelectronics/stm32_mw_usb_device>
- Zephyr USB device support（UDC 驱动 API 与 USB device stack 分层）<https://docs.zephyrproject.org/latest/services/connectivity/usb/device_next/usb_device.html>
- ESP-USB Programming Guide · USB Device Stack（基于 TinyUSB；ESP32-S3 自供电需检测 VBUS）<https://docs.espressif.com/projects/esp-usb/en/latest/esp32s3/usb_device.html>

## 相关节点

- 进阶：[设备端固件栈](../03-设备端固件栈.md)（外设 IP 速度与 PHY、端点缓冲与双缓冲）
- 协议：[体系架构与分层模型](../../10-树干-USB核心/02-体系架构与分层模型.md) · [物理层与电气特性](../../10-树干-USB核心/03-物理层与电气特性.md)
- 下一步：[02-上电到枚举完成的固件视角](02-上电到枚举完成的固件视角.md)
