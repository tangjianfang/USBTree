---
title: "案例：线缆信号完整性与 CRC 错误、-EPROTO"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/19-案例-线缆信号完整性与CRC错误.md
---
# 案例：线缆信号完整性与 CRC 错误、-EPROTO

> 🌿 知识树位置: 树干 → 枝干[调试测试与安全] → 分枝[工具与分析仪] → 叶[案例 19]
> ⬆️ 父节点: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · 概念: [物理层与电气特性](../../10-树干-USB核心/03-物理层与电气特性.md) · [错误处理与可靠性](../../10-树干-USB核心/11-错误处理与可靠性.md) · [TestMode 与调试模式](../../10-树干-USB核心/12-TestMode与调试模式.md)

> 📌 **本页数据**：§5.1–5.7 的日志与统计是 🧪 **示例**（CRC 错误只在真实线缆上出现，本仓库的虚拟环境无法复现）；§6 用 📦 **Packetry 项目的真实硬件抓包**（Cynthion 在线上捕获）演示 CRC 错误在分析软件里长什么样，并附 📦 Teledyne LeCroy 官方截图说明商用分析仪的错误统计视图。

## 1. 原理

- **三振出局**：USB 2.0 §5.3.2——非同步管道上某个包遇到**三次总线错误**，IRP 被终止、管道停止接收新 IRP。xHCI 用端点上下文中的 2 位 **CErr** 计数实现（xHCI 1.2 §4.10.2.7 Bus Error Counter，通常初始化为 3）。
- **错误类别**（USB 2.0 §8.7.1）：PID 校验错、CRC5/CRC16 错、位填充违规、超时（无回应）、babble 等。被主机重试成功的错误**对软件完全不可见**，只有用尽重试才报出来。
- **Linux 错误码**（error-codes.rst）：`-EPROTO`（位填充错、无回应等）、`-EILSEQ`（CRC 错）、`-ETIME`（无回应）、`-EOVERFLOW`（babble）；文档指出这些错误**通常意味着硬件、固件或线缆问题**。xHCI 驱动把 USB Transaction Error 完成码映射为 `-EPROTO`（`xhci-ring.c`）。
- **工具分工**：协议分析仪统计 CRC/位填充错误与重试（Ellisys EX200 写明检测 bitstuff、CRC5、CRC16 错误）；示波器 + Test Mode（Test_Packet）做眼图与合规（[05-合规测试实操](../05-合规测试实操.md)）。

## 2. 架构图

```mermaid
flowchart TB
    A["软件现象<br/>偶发 -EPROTO / -EILSEQ、复位、变慢"] --> B(["usbmon · 与负载/线缆相关？"])
    B -->|"是"| C["协议分析仪<br/>统计 CRC 错误与重试"]
    C --> D(["方向 · 错误集中在哪边？"])
    D -->|"设备→主机 DATA"| E["设备发送端 / 线缆 / 主机接收"]
    D -->|"主机→设备"| F["主机发送端 / 线缆 / 设备接收"]
    E --> G["示波器<br/>Test_Packet + 远端眼图模板"]
    F --> G
    G --> H["定位<br/>线缆、连接器、ESD、阻抗、端接"]
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class B,D decision
    class A,C,E,F,G,H state
```

## 3. 适用场景

- 只有某些线缆/某些长度/某个 Hub 上才出现的偶发错误、掉线、吞吐下降。
- 量产中个别批次不良率高。
- 用户现场"换根线就好了"的问题，需要给出可量化的证据。

## 4. 局限

- 协议分析仪本身插入链路会改变信道（多一段线和连接器），可能让问题加重或消失；最终以示波器在不插分析仪时的测量为准。
- 眼图合规需要合规夹具与软件（如 Keysight D9010USBC），成本高；无此条件时只能做相对比较（好线 vs 坏线）。

## 5. 实战案例

### 5.1 现象

HS 设备（批量传输做固件升级）用随附 1.8 m 线时，升级偶发失败；换 1 m 线正常。

> 🧪 **示例日志**（教学构造）

```text
usb 1-2: usbfs: USBDEVFS_BULK failed ep 0x81 len 512 ret -71
usb 1-2: reset high-speed USB device number 6 using xhci_hcd
```

### 5.2 工具与理由

- **usbmon**：统计 `-71`（-EPROTO）出现频率，与线缆的相关性；
- **USB 2.0 分析仪**（EX200 / Beagle USB 480）：看见被重试掩盖的 CRC16 错误，确认方向；
- **示波器 + Test Mode**：眼图量化。

### 5.3 抓包设置

1. usbmon 下跑 100 次升级，统计每次的 `-71` 数量。
2. 分析仪：**不过滤**错误包；过滤 SOF；统计视图按"错误类型 × 方向"汇总。
3. 示波器：通过 SET_FEATURE(TEST_MODE, Test_Packet) 让设备持续发测试包（Test Mode 在设备上需固件支持），在主机端连接器处测眼图（1.8 m 线 vs 1 m 线）。

### 5.4 标注抓包

> 🧪 **示例**（usbmon，教学构造）

```text
S Bi:1:006:1 -115 512 <
C Bi:1:006:1 -71 0                 ← 第三次总线错误后才报出
```

> 🧪 **示例**（分析仪统计，教学构造；升级 1 次，约 4 MB）

```text
方向          事务数      CRC16 错   位填充错   超时   主机重试成功   最终失败
设备→主机 IN   8,412       57         5          0      59             1
主机→设备 OUT    211        0         0          0       0             0
```

> 🧪 **示例**（单次失败的事务序列）

```text
IN  EP1  DATA0 512B  CRC16 ✗        ← 主机丢弃，不 ACK
IN  EP1  DATA0 512B  CRC16 ✗        ← 重试 1
IN  EP1  DATA0 512B  bit-stuff ✗    ← 重试 2，CErr 用尽 → USB Transaction Error → -EPROTO
```

**解读**：错误只出现在设备→主机方向，且 98 % 被重试掩盖；软件只看到最终失败的那 1 次。

### 5.5 根因

示波器在主机端测得 1.8 m 线的眼图张开度明显小于 1 m 线，且设备侧 D+/D− 上的 ESD 保护器件电容偏大（器件选型），与长线插损叠加后接收端眼图余量不足。（具体眼图数值以合规软件报告为准。）

### 5.6 修复

- 更换为低电容的 USB 2.0 HS 专用 ESD 器件；
- 检查走线差分阻抗与等长；必要时调整 PHY 的 HS 发送幅度/预加重（按芯片手册）；
- 随附线缆换成合格的线规与屏蔽。

### 5.7 验证

- 示波器：新硬件 + 1.8 m 线在远端通过 HS 眼图模板（合规软件）；
- 分析仪：1 次升级的 CRC16 错误数降到 0（或稳定在极低水平）；
- usbmon：100 次升级无 `-71`；量产抽检加入"长线批量传输压力测试"。

## 6. 真实硬件抓包里的 CRC 错误（📦 Packetry 样本）

### 6.1 令牌 CRC5 错误：地址"变成了 55"

[packetry-bad-crcs.pcap](../../site/public/data/packetry-bad-crcs.pcap)（6 个包，`LINKTYPE_USB_2_0`）用 Wireshark 4.6.10 打开即走 `usbll` 解码器：

![Wireshark 4.6.10：帧 4 的 IN 令牌地址 55、端点 7，CRC5 0x1b 错误，应为 0x0019](../../site/public/img/tools/ws-usbll-bad-crc.webp)

| 帧 | PID | 地址.端点 | CRC5 | Wireshark 判定 |
|---|---|---|---|---|
| 1 | IN `0x69` | 7.1 | `0x1b` | 正确 |
| 2 | NAK `0x5a` | — | — | 设备 7 回 NAK |
| 3 | IN | 7.1 | `0x1b` | 正确 |
| 4 | IN | **55.7** | `0x1b` | **Wrong CRC [should be 0x0019]** |
| 5 | IN | **55.7** | `0x1b` | 同上 |
| 6 | SOF `0xa5` | 帧号 1723 | `0x19` | Wrong CRC [should be 0x0001] |

**逐位分析**：令牌的 11 位字段 = 地址 | 端点 << 7。正常的 7.1 是 `0x087`，帧 4/5 是 `0x3B7`——差 4 个比特，而 CRC5 字段原封不动还是 7.1 的 `0x1b`。所以这两个包最可能是"发给 7.1 的 IN 在线上被打坏了"，CRC5（USB 2.0 §8.3.5.1）把它识别出来；**帧 4/5 后面都没有设备应答**——任何设备都不会响应 CRC 错误的令牌，主机只能超时重试。软件抓包对这一切毫无感知（URB 最终成功），这就是 §1 说的"多数错误被重试掩盖"。

### 6.2 数据 CRC16 错误：分析仪看到错，接收方却 ACK 了

[packetry-analyzer-test-bad-cable.pcap](../../site/public/data/packetry-analyzer-test-bad-cable.pcap)（14 698 个包）的统计（tshark 实测）：

```bash
tshark -r packetry-analyzer-test-bad-cable.pcap -T fields -e usbll.pid | sort | uniq -c | sort -rn
#  14590 0xa5 (SOF)   36 0xd2 (ACK)   22 0x4b (DATA1)   18 0x69 (IN)   14 0xc3 (DATA0)   10 0x2d (SETUP)   8 0xe1 (OUT)
tshark -r packetry-analyzer-test-bad-cable.pcap -Y 'usbll.crc16.wrong' -T fields -e frame.number -e frame.len -e _ws.expert.message
#  14562 316 Wrong CRC [should be 0x1242]   14581 514 ...   14600 159 ...   …共 8 个
```

8 个 CRC16 错误全部是对设备 1 端点 1 的 IN 事务（每 2 ms 一次）里的 DATA 包，长度 316、514、159、506、61……字节忽长忽短（同一端点的正常数据包长度应当稳定），说明分析仪看到的**包边界本身也可能已损坏**。但每个错误 DATA 后面约 9 µs 都跟着一个 **ACK**：主机收到的版本 CRC 是对的，坏的只是**分析仪看到的那一份**。样本名称 `analyzer-test-bad-cable` 也表明这是分析仪自身的测试场景（判断待核实）。

**实战含义**：分析仪报 CRC 错误时，先看接收方怎么应答——
- 接收方**不应答 / 主机重试**（6.1 的情况）→ 错误真实发生在链路上，按 §5 排查；
- 接收方 **ACK** 了 → 可能是分析仪的探测线/插入点信号差，先换分析仪两侧的短线、缩短插入长度，再下结论。

显示过滤器速查：`usbll.crc5.wrong || usbll.crc16.wrong`（所有 CRC 错误）、`usbll.pid == 0x5a`（NAK）。

### 6.3 商用分析仪的错误统计视图（📦 官方截图）

![Teledyne LeCroy Voyager M4x 官方截图：Traffic Summary Report 按类型统计 HEC/CRC/ECC 等错误，左右方向分列](../../site/public/img/tools/vendor-lc-m4x-error-report.webp)

*来源：<https://www.teledynelecroy.com/protocolanalyzer/usb/voyager-m4x>，截取于 2026-11。截图是 USB4 链路的错误报告，USB 2.0/3.x 也有同样的 Traffic Summary 统计。*

读法：左侧选错误类别（图中 `USB4 Rx/Tx Errors`），右侧表格按 **Left / Right** 两个方向分别计数（图中 HEC Error 3 / 3）——这正是 §5 决策树里"错误集中在哪个方向"那一步要的数据。

## 参考来源

- Packetry 测试样本（BSD 3-Clause）<https://github.com/greatscottgadgets/packetry/tree/main/tests>；Wireshark `usbll` 解码器字段 <https://www.wireshark.org/docs/dfref/u/usbll.html>
- USB 2.0 §8.3.5（CRC5 / CRC16）

- USB 2.0 规范 §5.3.2（三次总线错误终止 IRP）、§8.7.1（Packet Error Categories）、§7.1.20（Test Mode）
- xHCI 1.2 规范 §4.10.2.7（Bus Error Counter / CErr）
- Linux 内核文档 USB Error Codes <https://docs.kernel.org/driver-api/usb/error-codes.html>；`drivers/usb/host/xhci-ring.c`（`COMP_USB_TRANSACTION_ERROR` → `-EPROTO`）
- Ellisys USB Explorer 200 Technical Data（bitstuff/CRC5/CRC16 错误检测）<https://www.ellisys.com/products/usbex200/technical.php>
- Keysight D9010USBC USB 2.0 合规测试软件（见 [03](03-PD与Type-C分析仪及电气测试仪器.md)）
