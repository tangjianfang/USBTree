---
title: "引导加载与固件升级：DFU 与 UF2"
layer: 枝干/主机侧与实现
section: 固件开发入门
level: 2
doc-path: 60-枝干-主机侧与实现/固件开发入门/08-引导加载与DFU-UF2升级.md
---
# 引导加载与固件升级：DFU 与 UF2

> 🌳 知识树位置: 枝干[主机侧与实现] → 分枝[固件开发入门] → 叶
> 上一篇: [07-低功耗-挂起与远程唤醒](07-低功耗-挂起与远程唤醒.md) · 下一篇: [09-固件调试排障决策树](09-固件调试排障决策树.md)

产品出厂后，用户通常没有调试器，升级固件只能走 USB。做法是在 Flash 里放一个小的**引导程序（Bootloader）**，它自己就是一台 USB 设备，负责把新固件写进应用区。本文讲 Bootloader 的结构和两种最常见的 USB 升级方式：USB-IF 标准的 **DFU 1.1**，和微软提出的 **UF2** 拖放格式。DFU 协议本身（状态机、请求、文件后缀、DfuSe）见 [DFU 固件升级](../../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md)。

## 一、Flash 分区与启动流程

下图只示意分区关系，各区地址和大小以具体芯片与工程配置为准。

```mermaid
flowchart TB
    subgraph FLASH["片内 Flash（示意）"]
        BL["引导程序区<br/>上电先运行，建议写保护"]
        APP["应用固件区<br/>正常工作的固件"]
        META["参数 / 校验区（可选）<br/>版本、CRC、签名"]
    end
    subgraph BOOT["上电后的引导程序"]
        R["① 复位入口"]
        Q(["② 要进升级模式吗？"])
        V(["③ 应用区校验通过吗？"])
        J["④ 跳转到应用"]
        U["⑤ 枚举为升级设备<br/>DFU / UF2 U 盘 / 厂商协议"]
    end
    R --> Q
    Q -->|"❌ 不需要"| V
    Q -->|"✅ 按键 / 魔术字 / 应用请求"| U
    V -->|"✅ 通过"| J
    V -.->|"❌ 损坏或为空"| U
    J --> APP
    U -->|"写入新固件"| APP
    BL --> R
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class BL,APP,META device
    class R,J,U state
    class Q,V decision
```

进入升级模式的常见触发方式：

| 触发方式 | 做法 | 例子 |
|---|---|---|
| 上电时按住某个键 | Bootloader 读引脚电平 | RP2040 的 BOOTSEL 键（ROM 引导程序）；STM32 的 BOOT0 引脚进入片内系统 Bootloader |
| 应用请求 | 应用在保留 RAM 写"魔术字"后软件复位，Bootloader 读到后进入升级模式 | 自研 Bootloader 常用做法（实现方式各家自定） |
| DFU_DETACH | 主机对运行时 DFU 接口发 `DFU_DETACH`，再复位总线，设备以 DFU 模式重新枚举 | DFU 1.1 §5.1 |
| 应用区无效 | 校验失败自动停在 Bootloader，防止"变砖" | 建议所有 Bootloader 都做 |

## 二、两种 USB 升级方式

### 2.1 DFU 1.1：标准设备类

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) 主机
    participant H as dfu-util 等工具
    end
    box rgba(243,232,255,0.45) 设备
    participant A as 应用固件（运行时 DFU 接口）
    participant B as Bootloader（DFU 模式）
    end
    H->>A: DFU_DETACH（接口请求）
    H->>A: 总线复位
    A->>B: 计时器内收到复位 → 切到 DFU 模式
    Note over H,B: 以 DFU 模式重新枚举：接口类 FEh / 子类 01h / 协议 02h
    loop 每个块
        H->>B: DFU_DNLOAD 块 n
        H->>B: DFU_GETSTATUS，按 bwPollTimeout 等写 Flash
    end
    H->>B: DFU_DNLOAD 长度 0，宣告结束
    B->>B: 校验并进入应用
```

- 运行时接口协议 01h、DFU 模式接口协议 02h，都挂在应用特定类 FEh、子类 01h 下（DFU 1.1 §4.1、§4.2）。
- `bmAttributes` 第 3 位 `bitWillDetach` = 1 表示设备收到 `DFU_DETACH` 后自己断开再连接，否则要等主机复位（DFU 1.1 §5.1）。
- 数据全部走 EP0 控制传输，不需要额外端点；写 Flash 慢时用 GETSTATUS 里的 `bwPollTimeout` 告诉主机等多久。
- STM32 片内系统 Bootloader 的 USB DFU 用的是 ST 扩展的 DfuSe（VID 0x0483 / PID 0xDF11），详见 DFU 专文。

### 2.2 UF2：拖进 U 盘就升级

UF2 是微软为 MakeCode 设计的文件格式，Bootloader 把自己枚举成一个 **MSC 大容量存储设备**（U 盘），用户把 `.uf2` 文件拷进去即可。文件由独立的 512 字节块组成，每块带目标地址，正好对齐 MSC 的 512 字节扇区写入：

| 偏移 | 大小 | 字段 | 值 |
|---|---|---|---|
| 0 | 4 | 第一魔术字 | `0x0A324655`（"UF2\n"） |
| 4 | 4 | 第二魔术字 | `0x9E5D5157` |
| 8 | 4 | 标志 | 如 `0x00002000` = 含 familyID |
| 12 | 4 | 写入的 Flash 地址 | |
| 16 | 4 | 本块数据字节数 | 常为 256 |
| 20 | 4 | 块序号 | 从 0 开始 |
| 24 | 4 | 总块数 | |
| 28 | 4 | 文件大小或芯片族 ID（familyID） | |
| 32 | 476 | 数据，补 0 | |
| 508 | 4 | 结束魔术字 | `0x0AB16F30` |

所有字段（数据除外）都是 32 位小端（microsoft/uf2 README）。Bootloader 只需识别魔术字、按地址写 Flash；操作系统写入的 FAT 表、隐藏文件等非 UF2 块直接忽略。

**RP2040 的 ROM 实现**（RP2040 Datasheet §2.8.4）：按住 BOOTSEL 上电，出现名为 RPI-RP2 的 128 MB FAT16 U 盘；要求每块都带 familyID `0xe48bff56`、数据长度 256；完整收到一个有效 UF2 文件后自动复位运行新固件。同一 ROM 还提供厂商类的 PICOBOOT 接口，供 `picotool` 做读写、校验等高级操作。

### 2.3 怎么选

| | DFU 1.1 | UF2（MSC） | 厂商串口 / 私有协议 |
|---|---|---|---|
| 主机侧 | 需要 dfu-util 等工具；浏览器可用 WebUSB 实现 | 不需要任何工具，系统自带 U 盘驱动 | 需要厂商工具 |
| 设备侧 | 只用 EP0，代码小 | 要实现 MSC + 一个假 FAT 文件系统，代码较大 | 视协议而定 |
| 标准化 | USB-IF 设备类规范 | 微软开源格式（MIT） | 无 |
| 典型 | STM32 系统 Bootloader（DfuSe）、TinyUSB DFU 类 | RP2040 ROM、Adafruit tinyuf2、多款 SAMD/nRF52840 开发板 | Nordic MCUboot 串口恢复（经 CDC ACM）、ESP32 esptool（UART ROM） |

## 三、Bootloader 设计清单

| # | 要点 | 理由 |
|---|---|---|
| 1 | Bootloader 区写保护，升级流程永远不擦它自己 | 升级中断电时还能重来 |
| 2 | 跳转前校验应用区（CRC 或签名），失败就留在 Bootloader | 防止跳到半截固件 |
| 3 | 跳转前关闭 USB 控制器和中断、复位外设，再设置栈指针和向量表 | 否则应用初始化 USB 时控制器处于未知状态 |
| 4 | 升级模式用不同的 PID 或接口协议 | 主机能区分"应用"和"升级模式"，绑定正确驱动 |
| 5 | 写 Flash 期间用 NAK / `bwPollTimeout` 拖住主机，不要在中断里阻塞 | 满足请求时限（[02 篇](02-上电到枚举完成的固件视角.md) 第四节） |
| 6 | 量产固件考虑签名校验 | 防止恶意固件（见 [USB 安全与 BadUSB](../../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)） |

第 1–4 条是通用工程做法，不来自某份规范；具体的跳转代码（如 Cortex-M 设置 MSP、`SCB->VTOR`）以芯片厂商的应用笔记为准（**待核实**：按具体芯片引用对应 AN）。

## 参考来源

- DFU 1.1：§4.1/§4.2（运行时与 DFU 模式接口描述符）、§5.1（DFU_DETACH 与 bitWillDetach）、§6（Transfer Phase：下载与上传）<https://www.usb.org/document-library/device-firmware-upgrade-11-new-version-31-aug-2004>
- microsoft/uf2 README（512 字节块、魔术字、标志、familyID）<https://github.com/microsoft/uf2>
- RP2040 Datasheet §2.8.4（RPI-RP2 驱动器、UF2 要求、familyID 0xe48bff56）、§2.8.5（PICOBOOT 接口）<https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf>
- picotool <https://github.com/raspberrypi/picotool>
- Nordic Developer Academy：DFU over USB（MCUboot 串口恢复经 CDC ACM）<https://academy.nordicsemi.com/courses/nrf-connect-sdk-intermediate/lessons/lesson-9-bootloaders-and-dfu-fota/topic/exercise-4-dfu-over-usb/>
- TinyUSB README（DFU：DFU mode (WIP) and Runtime）<https://github.com/hathach/tinyusb>

## 相关节点

- 协议详解：[DFU 固件升级](../../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md) · [MSC 概述与 BOT](../../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md)
- 浏览器刷机：[WebUSB 与厂商自定义类](../../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)
- 下一步：[09-固件调试排障决策树](09-固件调试排障决策树.md)
