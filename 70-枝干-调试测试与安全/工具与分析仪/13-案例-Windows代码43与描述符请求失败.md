---
title: "案例：Windows 代码 43 与 BOS 描述符请求失败"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/13-案例-Windows代码43与描述符请求失败.md
---
# 案例：Windows 代码 43 与 BOS 描述符请求失败

> 🌿 知识树位置: 树干 → 枝干[调试测试与安全] → 分枝[工具与分析仪] → 叶[案例 13]
> ⬆️ 父节点: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · 概念: [描述符详解](../../10-树干-USB核心/07-描述符详解.md) · [Windows USB 驱动开发](../../60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) · 手册: [枚举失败排查手册](../02-枚举失败排查手册.md)

> 📌 **本页数据**：§5.4 的 Linux dmesg / usbmon / pcapng 是 ✅ **实测**（Linux 6.12 + Raw Gadget 复现同一个固件错误，[故障抓包](../../site/public/data/ut-bos-stall-bcd0210.pcapng)、[修复后抓包](../../site/public/data/ut-bos-fixed-lpm.pcapng)）；UsbTreeView 失败端口截图是 📦 **作者官网截图**；Windows ETW 与分析仪输出是 🧪 **示例**（本仓库没有 Windows 实机）。

## 1. 原理

- **Code 43** = `CM_PROB_FAILED_POST_START`（驱动报告设备故障）。微软案例研究：枚举失败时集线器驱动仍向 PnP 报告一个设备，设备 ID 为 `USB\VID_0000&PID_0000`，硬件 ID 与兼容 ID 为 `USB\UNKNOWN`；导致 Unknown Device 的事件包括 Set Address 失败、设备描述符请求失败、设备描述符校验失败、配置描述符请求失败、配置描述符校验失败；Windows 7 中这类设备显示 Code 43。（Code 28 表示枚举成功但找不到驱动。）较新的 Windows 上，失败设备的设备 ID 形如 `USB\VID_0000&PID_0002`，硬件 ID 为 `USB\DEVICE_DESCRIPTOR_FAILURE` 一类的"失败原因 ID"（见 §5.4 的 UsbTreeView 官方截图）。
- **BOS**：设备描述符 `bcdUSB > 0x0200`（如 0x0201、0x0210）表示设备支持 BOS 描述符（USB 2.0 LPM ECN 引入）。微软 USB 博客说明：Windows 8.1 起（EHCI 上）以及 Windows 8/8.1 的 xHCI 栈，会对 `bcdUSB > 0x0200` 的设备请求 BOS；设备不支持（STALL 或返回错误）就以 Code 43 失败。博客给出的规避方法：在 `HKLM\SYSTEM\CurrentControlSet\Control\UsbFlags\vvvvpppprrrr` 下新建 DWORD `SkipBOSDescriptorQuery = 1`（vvvv/pppp/rrrr 为 VID/PID/bcdDevice 的十六进制）——**这是给已出货设备的补救，新设备应修描述符**。
- **ETW 是这类问题的首选工具**：它记录的是 Windows 集线器驱动**为什么**放弃，这是总线分析仪看不到的。

## 2. 架构图

```mermaid
sequenceDiagram
    autonumber
    box rgba(254,226,226,0.45) Windows 集线器驱动
    participant HUB as USBHUB3 枚举状态机
    end
    box rgba(243,232,255,0.45) 设备
    participant D as 设备 bcdUSB 0x0210 无 BOS
    end
    HUB->>D: GET_DESCRIPTOR(Device, 64) @地址 0
    D-->>HUB: 18 字节，bcdUSB=0x0210
    HUB->>D: SET_ADDRESS + GET_DESCRIPTOR(Device, 18)
    D-->>HUB: 18 字节
    HUB->>D: GET_DESCRIPTOR(BOS, 5)
    D-xHUB: STALL
    Note over HUB,D: bcdUSB 大于 0x0200 却没有 BOS → 枚举失败并重试
    HUB->>HUB: 报告未知设备 → 设备管理器 Code 43
```

## 3. 适用场景

- 设备在 Windows 上 Code 43、在 Linux/macOS 正常。
- 固件为了 LPM 或 WebUSB/MS OS 2.0（都依赖 BOS 平台能力）改了 bcdUSB 之后出问题。
- 一般化：任何"Windows 判定描述符非法"的问题，方法相同。

## 4. 局限

- 博客描述的是 Windows 8/8.1 行为，后续版本的具体判定以实测和 ETW 为准；本案例不推断 Windows 10/11 的内部实现。
- `SkipBOSDescriptorQuery` 只影响本机，且会让依赖 BOS 的功能（LPM、MS OS 2.0）失效。

## 5. 实战案例

### 5.1 现象

FS/HS 键盘新固件加入 MS OS 2.0 描述符支持的准备代码，`bcdUSB` 改成 0x0210，但 BOS 处理函数还没合入。Windows 11 测试机上显示"未知 USB 设备"，Code 43；Linux 正常工作：`hub_port_init()` 对 `bcdUSB ≥ 0x0201` 的设备调用 `usb_get_bos_descriptor()`，失败只打印 `unable to get BOS descriptor or descriptor too short`（notice 级），不阻止枚举（`drivers/usb/core/hub.c`、`config.c`）。

### 5.2 工具与理由

1. **USB ETW**（USBHUB3 StateMachine + Default 关键字）：看集线器驱动在哪一步、因为什么失败；
2. **USB 2.0 协议分析仪**：确认设备对 BOS 请求的实际回应（STALL 还是超时、还是返回了错误长度）；
3. **UsbTreeView**：查看 ConnectionStatus 与缓存的设备描述符。

### 5.3 抓包设置

- ETW：按 [06 §3.3](06-软件抓包工具实操.md) 的 logman 步骤开始会话，**先开始抓再插设备**（微软案例研究的做法），设备变成 Unknown 后停止；用 WPA 打开 `.etl`，按端口路径（Port path）筛选。
- 分析仪：触发条件 = SETUP 包 `80 06 00 0F`（GET_DESCRIPTOR，描述符类型 0x0F = BOS）。

### 5.4 标注抓包

#### Linux 侧：同一个固件错误的真实表现（✅ 实测）

用 [rawdev.py](../../tools/usblab/rawdev.py) 的 `bosstall` 场景（`bcdUSB=0x0210`，BOS 请求一律 STALL）和 `bosok` 场景（修复后）在 Linux 6.12.117 上各插一次（脚本 [job-bos.sh](../../tools/usblab/job-bos.sh)）：

![实测：Linux 对 BOS STALL 只打印 notice，枚举照常完成；修复后两阶段读出 12 字节 BOS](../../site/public/img/tools/term-bos-stall.webp)

逐字段读：

| usbmon 行 | 字段 | 含义 |
|---|---|---|
| `s 80 06 0f00 0000 0005` | bmRequestType 0x80、bRequest 6、wValue 高字节 0x0F | GET_DESCRIPTOR，描述符类型 0x0F = BOS（USB 3.2 §9.4 Table 9-6、§9.6.2）；先只读 5 字节头 |
| `C … -32 0` ×3 | 状态 -EPIPE | 设备 STALL；`usb_get_descriptor()` 对 -EPIPE 共试 3 次 |
| dmesg `unable to get BOS descriptor or descriptor too short` | — | `usb_get_bos_descriptor()`（config.c）打印的 notice；`hub_port_init()` 只在成功时启用 LPM，失败不中断枚举，**之后照常配置、加载 hid-generic** |
| 修复后 `0 5 = 050f0c00 01` | bLength 5、bDescriptorType 0x0F、wTotalLength 0x000C、bNumDeviceCaps 1 | 先读 5 字节拿到总长 |
| 修复后 `0 12 = … 07 10 02 02000000` | bLength 7、0x10（DEVICE CAPABILITY）、bDevCapabilityType 2（USB 2.0 Extension）、bmAttributes 0x00000002 | bit1 = LPM 支持（USB 2.0 LPM ECN） |

**这就是"Linux 正常、Windows 43"的原因**：同一个设备，Linux 把 BOS 失败当成可忽略的问题，Windows 8.1 起把它当成枚举失败（见 §1 引用的微软博客）。所以**不能用"Linux 下好好的"来证明固件没问题**——要看 usbmon 里有没有 `0f00` 请求被 STALL。显示过滤器：`usb.setup.bRequest == 6 && usb.setup.wValue == 0x0f00`（请求）、`usb.urb_status == -32`（STALL）。

#### Windows 侧：失败端口在 UsbTreeView 里的样子（📦 官方截图）

![UsbTreeView 官方截图：端口 3-3 Device failed enumeration，Problem Code 43，硬件 ID USB\DEVICE_DESCRIPTOR_FAILURE](../../site/public/img/tools/vendor-uwe-usbtreeview-code43.webp)

*来源：<https://www.uwe-sieber.de/usbtreeview_e.html>，截取于 2026-11（作者官网示例，德文系统）。这张图的失败原因是设备描述符请求失败，不是 BOS；BOS 失败时三处标志相同、只是硬件 ID 不同（待核实具体 ID 名）。*

在这张图里读三处：①`Connection Status : 0x02 (Device failed enumeration)`；②`Device Manager Problem : 43 (CM_PROB_FAILED_POST_START)`；③`Hardware IDs : USB\DEVICE_DESCRIPTOR_FAILURE`、`Device ID : USB\VID_0000&PID_0002`——VID/PID 全 0 说明 Windows 连设备描述符都没留下。左侧树里该端口显示为带警告图标的 `USB\VID_0000&PID_0002`。

#### 分析仪与 ETW（🧪 示例）

> 🧪 **示例**（分析仪，教学构造）

```text
#   Addr EP  Transaction
21  4    0   SETUP 80 06 00 0F 00 00 05 00   ACK    ← GET_DESCRIPTOR(BOS), wLength=5
22  4    0   IN  → STALL                             ← 设备不认识描述符类型 0x0F
… 复位，重新枚举，重复 3 次 …
```

> 🧪 **示例**（ETW / WPA，事件名为示意）

```text
USBHUB3  Device  PortPath 0.0.0.0.0.4  GetBosDescriptor   status=STALL
USBHUB3  Device  PortPath 0.0.0.0.0.4  Enumeration failure: BOS descriptor query failed
USBHUB3  Device  PortPath 0.0.0.0.0.4  Reporting device as unknown
```

#### 同类问题：配置描述符 STALL（✅ 实测）

微软案例研究列出的另一类 Unknown Device 起因是"配置描述符请求失败"。`cfgstall` 场景（[抓包](../../site/public/data/ut-cfg-descriptor-stall.pcapng)）在 Linux 上就**不是**可忽略的了：

![实测：配置描述符 STALL，Linux 报 can't read configurations, error -32](../../site/public/img/tools/term-cfg-stall.webp)

![Wireshark 4.6.10 实测：帧 46/47 GET_DESCRIPTOR(CONFIGURATION, 9) 完成状态 -32，内核重试仍失败](../../site/public/img/tools/ws-cfg-stall.webp)

对比可得一个实用判断：**BOS 失败只有 Windows 拒绝；设备/配置描述符失败所有系统都拒绝**。

### 5.5 根因

`bcdUSB = 0x0210` 宣称支持 BOS，但固件对 GET_DESCRIPTOR(BOS) 回 STALL。Windows 把它当成描述符请求失败。

### 5.6 修复

二选一：

1. 恢复 `bcdUSB = 0x0200`（暂不需要 BOS 功能时）；
2. 实现 BOS：至少包含 BOS 头（5 字节：bLength=5, bDescriptorType=0x0F, wTotalLength, bNumDeviceCaps）+ USB 2.0 Extension 能力描述符（7 字节：bLength=7, 0x10, bDevCapabilityType=0x02, bmAttributes 中 bit1=LPM），以及计划中的 MS OS 2.0 平台能力描述符；`wTotalLength` 必须等于实际总长度，且两阶段读取（先 5 字节、再 wTotalLength）都要正确响应。

### 5.7 验证

- usbmon / 分析仪：GET_DESCRIPTOR(BOS, 5) 返回 5 字节，随后 GET_DESCRIPTOR(BOS, wTotalLength) 返回完整内容（✅ 本仓库 `bosok` 场景实测：`050f0c00 01` → `050f0c00 01071002 02000000`，dmesg 不再有 BOS notice）。
- UsbTreeView：BOS 部分正确解码（USB 2.0 Extension、LPM 支持位）。
- ETW：无枚举失败事件；设备管理器无 Code 43。
- 回归：在 Windows 10/11、Linux、macOS 各插拔 20 次。

## 参考来源

- Microsoft USB Blog：Why does my USB device work on Windows 8.0 but fail on Windows 8.1 with code 43? <https://techcommunity.microsoft.com/blog/microsoftusbblog/why-does-my-usb-device-work-on-windows-8-0-but-fail-on-windows-8-1-with-code-43/270819>
- Microsoft Learn：Case Study – Troubleshooting an Unknown USB Device（ETW 抓取步骤、USB\UNKNOWN、Code 43/28）<https://learn.microsoft.com/windows-hardware/drivers/usbcon/case-study--troubleshooting-an-unknown-usb-device-by-using-etw-and-netmon>
- Microsoft Learn：设备管理器错误消息（Code 43）<https://learn.microsoft.com/windows-hardware/drivers/install/device-manager-error-messages>
- USB 2.0 LPM ECN（BOS、USB 2.0 Extension 描述符）；USB 3.2 规范 §9.6.2（BOS 描述符结构）
- Linux 6.12.117 `drivers/usb/core/hub.c`（`hub_port_init` 中 `bcdUSB >= 0x0201` 才读 BOS）、`config.c`（`usb_get_bos_descriptor` 的 notice）、`message.c`（`usb_get_descriptor` 最多 3 次）
- Uwe Sieber, USB Device Tree Viewer <https://www.uwe-sieber.de/usbtreeview_e.html>
- Microsoft OS 2.0 Descriptors Specification <https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-os-2-0-descriptors-specification>
