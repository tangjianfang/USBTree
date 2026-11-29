---
title: "案例：枚举失败与 bMaxPacketSize0 不一致"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/10-案例-枚举失败与bMaxPacketSize0.md
---
# 案例：枚举失败与 bMaxPacketSize0 不一致

> 🌿 知识树位置: 树干 → 枝干[调试测试与安全] → 分枝[工具与分析仪] → 叶[案例 10]
> ⬆️ 父节点: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · 概念: [枚举流程与标准请求](../../10-树干-USB核心/08-枚举流程与标准请求.md) · [描述符详解](../../10-树干-USB核心/07-描述符详解.md) · 手册: [枚举失败排查手册](../02-枚举失败排查手册.md) · 数据: [09-实战抓包数据集](09-实战抓包数据集与复现实验室.md)

> 📌 **本页数据**：§5 的 dmesg、usbmon、Wireshark 截图全部是 ✅ **实测**——在 Linux 6.12 真实主机栈上用 Raw Gadget 故意让设备"只回 8 字节"复现，抓包可下载：[故障](../../site/public/data/ut-enum-short8-emsgsize.pcapng)、[修复后](../../site/public/data/ut-enum-ok-hid-mouse.pcapng)、[变体 bMaxPacketSize0=7](../../site/public/data/ut-enum-bmaxpacketsize0-7.pcapng)。线上包长（§5.6）只有硬件分析仪能看到，用 📦 Packetry 真实硬件样本说明。

## 1. 原理

主机在知道端点 0 最大包长之前，必须先"猜"一个值去读设备描述符：

- **Windows**（微软 USB 博客 "How does USB stack enumerate a device?"）：在地址 0 发第一个 GET_DESCRIPTOR(Device)，长度 64（低速设备 8）；只要回来至少 8 字节就忽略错误，从第 8 字节取 `bMaxPacketSize0`；之后 SET_ADDRESS，再读完整 18 字节并校验 `bLength ≥ 18`、`bDescriptorType == 1`；任何一步失败最多重试 3 次，否则报 Unknown Device。
- **Linux**（`drivers/usb/core/hub.c`，v6.12）：新方案先发 64 字节读（`GET_DESCRIPTOR_BUFSIZE 64`）。`get_bMaxPacketSize0()` 只接受 8/16/32/64（以及 SS 的 9）且 `bDescriptorType == 1`，**否则返回 `-EPROTO`**，打印 `device descriptor read/64, error -71`；两轮失败后改用旧方案（先读 8 字节，打印 `read/8`）。拿到合法值后 SET_ADDRESS，再用 `usb_get_device_descriptor()` 读 18 字节，**不足 18 字节返回 `-EMSGSIZE`**，打印 `device descriptor read/all, error -90`。`Invalid ep0 maxpacket: %d` 只出现在后面"复位后值变了 / SS 设备值不对"的分支。

关键点：**主机按 `bMaxPacketSize0` 判断数据阶段是否结束**——收到短于最大包长的包（短包）即认为传输结束（USB 2.0 §5.5.3）。

## 2. 架构图

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) 主机 Linux 6.12
    participant H as hub 驱动
    end
    box rgba(243,232,255,0.45) 设备
    participant D as EP0 实际 FIFO 8 字节
    end
    H->>D: GET_DESCRIPTOR Device 地址 0 wLength=64
    D-->>H: 8 字节 12 01 00 02 00 00 00 40
    Note over H: 8 < 64 视为短包，传输结束<br/>bMaxPacketSize0=0x40 合法
    H->>D: SET_ADDRESS n
    H->>D: GET_DESCRIPTOR Device wLength=18
    D-->>H: 仍只有 8 字节
    Note over H,D: 8 < 18 → -EMSGSIZE<br/>device descriptor read/all, error -90
```

## 3. 适用场景

- 新 MCU 移植 USB 协议栈、换 USB IP、换端点 FIFO 分配之后"完全不枚举"。
- 同一固件在一台主机好、另一台坏（主机第一次读取长度与重试策略不同）。

## 4. 局限

- 软件抓包（usbmon/USBPcap）只能看到"返回了 8 字节"，看不到设备实际发了几个包；需要协议分析仪确认**线上的每个 DATA 包长度**。
- 本案例只覆盖"描述符值与硬件不一致"；地址阶段失败（`device not accepting address`）通常是电气或复位后时序问题，见 [11](11-案例-高速握手失败回落全速.md) 与 [19](19-案例-线缆信号完整性与CRC错误.md)。

## 5. 实战案例

### 5.1 现象（✅ 实测）

全速 HID 设备（VID `1209` / PID `0001`，pid.codes 测试 ID），设备描述符写的是 `bMaxPacketSize0 = 64`，但 EP0 每次只送出 8 字节——相当于"新 MCU 的 EP0 缓冲寄存器默认 8 字节，移植时没改"。插上 Linux 后：

![Linux 6.12 实测：device descriptor read/all, error -90 与对应的 usbmon 行](../../site/public/img/tools/term-enum-short8.webp)

*✅ 实测 · 环境：Debian 13 客体，Linux 6.12.117，dummy_hcd + Raw Gadget（[tools/usblab](../../tools/usblab/README.md)）· 原始日志 [faults-short8.dmesg.txt](../../tools/usblab/logs/faults-short8.dmesg.txt)*

Windows 上同类问题的表现：设备管理器出现"未知 USB 设备（设备描述符请求失败）"，问题代码 43，设备 ID 形如 `USB\VID_0000&PID_0002`、硬件 ID `USB\DEVICE_DESCRIPTOR_FAILURE`，端口 `ConnectionStatus = DeviceFailedEnumeration`——见 [13](13-案例-Windows代码43与描述符请求失败.md) 引用的 UsbTreeView 官方截图。

### 5.2 工具与理由

| 步骤 | 工具 | 为什么 |
|---|---|---|
| 1 | `dmesg` | 零成本，错误码直接说明卡在哪一步：`-90` 长度不足、`-71` 值非法/协议错误、`-110` 超时 |
| 2 | usbmon（文本或 Wireshark） | 看主机请求了多少、实际收到多少字节 |
| 3 | USB 2.0 协议分析仪（Beagle USB 12/480、Ellisys EX200、Mercury T2、Cynthion） | 唯一能证明"设备每个 DATA 包只发了 8 字节"的手段 |

### 5.3 抓包设置

```bash
sudo modprobe usbmon
lsusb -t                                   # 找到设备所在总线（本例 Bus 001）
sudo dumpcap -i usbmon1 -w enum.pcapng &   # 先开抓，再插设备
sudo cat /sys/kernel/debug/usb/usbmon/1u   # 文本接口：快速看一眼
```

Wireshark 显示过滤器：`usb.transfer_type == 0x02 && usb.device_address != 1`（只看控制传输，去掉根集线器）。注意：真实 xHCI 主机上 SET_ADDRESS 由控制器的 Address Device 命令完成，usbmon 看不到；本实验用 dummy_hcd，所以能看到 `s 00 05`。

### 5.4 逐字段分析（✅ 实测抓包）

[ut-enum-short8-emsgsize.pcapng](../../site/public/data/ut-enum-short8-emsgsize.pcapng) 用上面的过滤器导出的字段表（`tshark -T fields -e frame.number -e usb.urb_type -e usb.device_address -e usb.setup.wLength -e usb.urb_len -e usb.urb_status`）：

| 帧 | 方向 | 地址 | 请求 | wLength | 实际长度 | 状态 | 解读 |
|---|---|---|---|---|---|---|---|
| 26 | S | 0 | GET_DESCRIPTOR(Device) | 64 | — | -115（进行中） | 新方案第一次读，按 64 字节缓冲 |
| 27 | C | 0 | | | **8** | 0 | 8 < 64 → 短包结束；`bMaxPacketSize0=0x40` 合法，通过 |
| 36/37 | S/C | 0→3 | SET_ADDRESS(3) | 0 | 0 | 0 | 地址阶段成功 |
| 38 | S | 3 | GET_DESCRIPTOR(Device) | 18 | — | -115 | 按新地址要完整 18 字节 |
| 39 | C | 3 | | | **8** | 0 | **URB 本身成功**，但 8 < 18 → hub 驱动判 `-EMSGSIZE` |
| 50… | | | | | | | 第 2–4 次尝试（含一次端口断电重来）完全相同 → `unable to enumerate` |

逐字节看帧 27 的 8 字节数据（USB 2.0 Table 9-8）：

| 偏移 | 值 | 字段 | 判断 |
|---|---|---|---|
| 0 | `0x12` | bLength = 18 | 设备**声称**有 18 字节 |
| 1 | `0x01` | bDescriptorType = DEVICE | 正确 |
| 2–3 | `0x0200` | bcdUSB = 2.00 | 正确 |
| 4–6 | `00 00 00` | Class/SubClass/Protocol | 接口级定义类 |
| 7 | `0x40` | **bMaxPacketSize0 = 64** | 合法值（§9.6.1），但与硬件实际包长 8 不一致 |

![Wireshark 4.6.10 实测：帧 27 设备描述符只有 8 字节，被标 Malformed](../../site/public/img/tools/ws-enum-short8.webp)

*✅ 实测截图 · Wireshark 4.6.10 打开 ut-enum-short8-emsgsize.pcapng，帧 27。Wireshark 按 bLength=18 去解码，8 字节之后越界，于是标 `[Malformed Packet]`——这是"描述符被截断"的典型外观。*

**解读**：设备描述符声明 EP0 最大包长 64，但每次只给 8 字节。第一次读（wLength=64）时 8 字节恰好被当作短包"合法地"结束；第二次读 18 字节时主机仍只拿到 8 字节，于是 `-EMSGSIZE`（`-90`）。

### 5.5 变体：bMaxPacketSize0 本身非法（✅ 实测）

把描述符第 8 字节改成 `0x07`（[ut-enum-bmaxpacketsize0-7.pcapng](../../site/public/data/ut-enum-bmaxpacketsize0-7.pcapng)）：设备每次都完整回了 18 字节，URB 状态也是 0，但 Linux 6.12 在**第一次读**就放弃：

![Linux 6.12 实测：bMaxPacketSize0=7 时 device descriptor read/64, error -71](../../site/public/img/tools/term-enum-badmps.webp)

对照源码：`get_bMaxPacketSize0()` 的 `switch (buf->bMaxPacketSize0)` 只有 `case 8: case 16: case 32: case 64: case 9:`，其他值 `rc = -EPROTO`；所以看到 `read/64, error -71` 而 usbmon 里 URB 状态却是 0 时，先查第 8 字节。**两个错误码对应两类根因**：`-71` 是"值不合法"，`-90` 是"值合法但实际给的字节不够"。

### 5.6 线上视角：分析仪看到什么（📦 官方样本 + 厂商截图）

usbmon 只告诉你"收到 8 字节"。分析仪能看到每个事务：主机发 IN 令牌 → 设备回 DATA1（几字节）→ 主机 ACK，以及设备没准备好时的一串 NAK。下图是 Packetry 0.5.0 打开 Packetry 项目的真实硬件样本 [packetry-bad-descriptor-length.pcap](../../site/public/data/packetry-bad-descriptor-length.pcap)：主机读 255 字节配置描述符，设备每个 DATA 包 64 字节、之间夹着大量 NAK，**事务层的包长一目了然**：

![Packetry 0.5.0：Hierarchical 视图展开"Getting configuration descriptor"，每个 IN 事务的数据长度与 NAK](../../site/public/img/tools/packetry-bad-descriptor-length.webp)

*✅ 本仓库截图（Packetry 0.5.0 界面）· 📦 数据来自 Packetry tests/bad-descriptor-length（BSD 3-Clause）。本案例故障在分析仪上的样子：GET_DESCRIPTOR(Device, 18) 的数据阶段只有 1 个 `DATA1 8 B` 就进入状态阶段；修复后是 1 个 18 字节的 DATA1（18 < 64，短包正常结束）。*

商用分析仪的枚举视图把这一过程直接列成"请求—结果"表，例如 Total Phase Data Center 的 Enumeration 页签：

![Total Phase Beagle USB 480 + Data Center 的 Enumeration 页签（官方截图）](../../site/public/img/tools/vendor-tp-beagle480-enumeration-tab.webp)

*来源：<https://www.totalphase.com/products/beagle-usb480/>，截取于 2026-11*

### 5.7 根因

新 MCU 的 USB 外设 EP0 缓冲大小寄存器默认 8 字节，移植时没改；协议栈的设备描述符模板仍写 `bMaxPacketSize0 = 64`。

### 5.8 修复

二选一，使两者一致：

1. 把 EP0 硬件缓冲配置为 64 字节（FS 推荐 64，可减少控制传输包数）；或
2. 把描述符改为 `bMaxPacketSize0 = 8`。

### 5.9 验证（✅ 实测）

修复后的同一设备（[ut-enum-ok-hid-mouse.pcapng](../../site/public/data/ut-enum-ok-hid-mouse.pcapng)）：帧 39 回完整 18 字节，后续配置描述符（9 → 34 字节）、字符串、SET_CONFIGURATION、SET_IDLE、HID 报告描述符（50 字节）依次成功，hid-generic 生成 `input4` 与 `hidraw0`。

![Wireshark 4.6.10 实测：修复后帧 39 设备描述符 18 字节完整](../../site/public/img/tools/ws-enum-ok-device.webp)

![usb-devices 与 sysfs 实测：Spd=12、MxPS=64、Ivl=1ms](../../site/public/img/tools/term-ok-usb-devices.webp)

验证清单：

- `dmesg` 出现 `New USB device found, idVendor=1209, idProduct=0001`，且没有 `read/all`、`read/64` 错误。
- `cat /sys/bus/usb/devices/1-1/bMaxPacketSize0` 为 `64`。
- 分析仪：GET_DESCRIPTOR(Device, 18) 的数据阶段为 1 个 18 字节包。配置描述符 `wTotalLength > 64` 时应为多个 64 字节包 + 一个短包；恰好是 64 的整数倍时，看设备是否在需要时补零长度包。
- Windows：UsbTreeView 中 `bMaxPacketSize0: 0x40`，设备不再是 `USB\DEVICE_DESCRIPTOR_FAILURE`。

## 参考来源

- USB 2.0 规范 §5.5.3（控制传输数据阶段与短包）、§9.6.1 与 Table 9-8（设备描述符，bMaxPacketSize0 只能为 8/16/32/64）
- Linux v6.12.117 `drivers/usb/core/hub.c`（`get_bMaxPacketSize0` 返回 `-EPROTO`、`hub_port_init` 的 `read/64`、`read/8`、`read/all` 打印、`GET_DESCRIPTOR_BUFSIZE`）<https://github.com/gregkh/linux/blob/v6.12.117/drivers/usb/core/hub.c>；`drivers/usb/core/message.c`（`usb_get_device_descriptor` 返回 `-EMSGSIZE`）
- Linux 内核文档：USB 错误码 <https://docs.kernel.org/driver-api/usb/error-codes.html>；usbmon <https://docs.kernel.org/usb/usbmon.html>；Raw Gadget <https://docs.kernel.org/usb/raw-gadget.html>
- Microsoft USB Blog：How does USB stack enumerate a device? <https://techcommunity.microsoft.com/blog/microsoftusbblog/how-does-usb-stack-enumerate-a-device/270685>
- Microsoft Learn：Case Study – Troubleshooting an Unknown USB Device <https://learn.microsoft.com/windows-hardware/drivers/usbcon/case-study--troubleshooting-an-unknown-usb-device-by-using-etw-and-netmon>
- Packetry <https://github.com/greatscottgadgets/packetry>；Total Phase Beagle USB 480 <https://www.totalphase.com/products/beagle-usb480/>
