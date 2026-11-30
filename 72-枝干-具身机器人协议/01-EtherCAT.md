---
title: "EtherCAT：飞读飞写、分布时钟与状态机"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/01-EtherCAT.md
---
# EtherCAT：飞读飞写、分布时钟与状态机

> 🌿 知识树位置: 树干 → 枝干[具身机器人协议] → 叶[EtherCAT]
> ⬆️ 上一叶: [具身机器人通信协议总览](00-索引.md)

EtherCAT 把过程数据放进以太网帧，从站在帧飞过时读写，帧再回到主站。规范文本是 ETG.1000 系列；[EtherCAT Compendium](https://www.ethercat.org/en/downloads.html) 写明它与 IEC 61158 Type 12 内容相同。ETG.1000 分成第 1 至第 6 部分（概述、物理层、数据链路服务与协议、应用层服务与协议），见 [ETG 下载页](https://www.ethercat.org/en/downloads/downloads_00600A7B120E41D385DC0AF19C034434.htm)。下面的数字取自公开的 Compendium 与 [ETG.2200 实现指南](https://www.ethercat.org/download/documents/ETG2200_V3i2i3_G_R_EtherCATImplementationGuide.pdf)，二者都回指 ETG.1000。

## 一、帧在飞过时被处理

物理层沿用 IEEE 802.3。铜缆常见 100BASE-TX，光纤为 100BASE-FX，都是全双工（Compendium §2）。帧用 EtherType `0x88A4`（IEEE 注册）。同一内容也可以塞进 UDP/IP，此时 EtherType 为 `0x0800`，目的端口 `0x88A4`；ETG.1500 §5.3.7 指出 UDP 路径的抖动取决于协议栈，不用于实时。VLAN 标签（IEEE 802.1Q）下帧最长 1522 字节，UDP/IP 封装最长 1518 字节（Compendium）。

一条 EtherCAT 帧含帧头和若干数据报。每个数据报是 10 字节头、数据、以及 2 字节工作计数器（Working Counter，WKC）。物理寻址空间为 64 KiB：`0x0000`–`0x0FFF` 是寄存器（Compendium §3.9–§3.10）。

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) 主站
        participant M as 主站
    end
    box rgba(243,232,255,0.45) 从站
        participant S1 as 从站 1
        participant S2 as 从站 2
    end
    M->>S1: EtherType 0x88A4 帧
    Note over S1: 帧未收完就开始处理<br/>成功则增加 WKC
    S1->>S2: 帧继续向下游
    S2-->>M: 帧返回，主站核对 WKC
```

WKC 的增量（Compendium 表 7）：读成功 +1，写成功 +1，读且写成功 +3（读 +1、写 +2）。没有成功交互则不加。主站把返回值和预期值比较；不符时通常丢弃该数据报里的输入，并逐站读 AL Status 查原因。ESC 在端口 0 之后的处理单元里处理帧，返回途中不再处理一次（ETG.2200 §3.2）。

## 二、分布时钟

分布时钟（Distributed Clocks，DC）同步的是 ESC 内部时钟。ETG.2200 §3.6 写明：从站之间的同步时间可以保证到远好于 1 µs。多轴伺服要一起动时，驱动器从站会打开 DC。主站在进入 Pre-Operational 之前配置系统时间，使之跟上参考时钟；进入 Safe-Operational 之前再写入周期、起始时间和锁存（Compendium 对状态迁移的叙述）。

DC 的纳秒分辨率、以及某台机器人实际能跑到的周期（例如几十微秒）不是 ETG.2200 这一节给出的单一数字，见文末待核实。

## 三、PDO、SDO 与 CoE

过程数据（Process Data）走周期性数据报，由同步管理器通道和 FMMU 映射进从站存储。非周期的参数走邮箱。

CANopen over EtherCAT（CoE）是应用层邮箱协议之一：对象字典、SDO 上传/下载、以及紧急对象，都在 Compendium §9.5。SDO 用来在 Pre-Operational 配置过程数据映射和应用参数；真正每个周期交换的仍是 PDO 对应的过程数据。同一份 CiA 402 驱动器曲线因此可以出现在 EtherCAT 从站上，见 [CAN 与 CiA 402](02-CAN与CANopen与CiA402.md)。文件传输常用 FoE，多发生在可选的 Bootstrap 状态（ETG.2200 表 2）。

## 四、状态机

从站运行 EtherCAT 状态机（ESM）。主站把请求写入 AL Control 寄存器 `0x0120`，从站在配置有效后用 AL Status `0x0130` 应答；失败时置错误标志，并把原因写入 AL Status Code `0x0134`（ETG.2200 §3.8、表 3）。ETG.2200 注明完整迁移表在 ETG.1000.6 表 103。

| 状态 | 应用层能做什么 | 出处 |
|---|---|---|
| Init（INIT） | 没有应用层通信。主站只能访问数据链路信息寄存器 | ETG.2200 表 2 |
| Pre-Operational（PREOP） | 邮箱可用（可做 SDO），没有过程数据 | 同上 |
| Safe-Operational（SAFEOP） | 邮箱可用，输入过程数据有效；输出保持在安全状态 | 同上 |
| Operational（OP） | 输入和输出都有效 | 同上 |
| Bootstrap（BOOT） | 可选。无过程数据，只用邮箱，常用于 FoE 固件下载 | 同上 |

公开指南里写明的寄存器值：请求 Safe-Operational 时 `0x0120 = 0x04`，请求 Operational 时 `0x0120 = 0x08`（ETG.2200 表 3）。Init 与 Pre-Operational 的请求编码在该表只写“写入 AL Control”，没有给出字节，不在这里补。

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> PREOP : 邮箱已配置
    PREOP --> SAFEOP : AL Control 0x04
    SAFEOP --> OP : AL Control 0x08
    INIT --> BOOT : 可选 FoE
    OP --> SAFEOP : 主站请求
    SAFEOP --> PREOP : 主站请求
    PREOP --> INIT : 主站请求
```

Safe-Operational 的意义是：输入已经在刷新，电机还不许转，模拟输出仍可停在默认值（Compendium 对 Safe-operational 的叙述）。关节上电顺序因此是先看到反馈，再允许出力。

## 五、待核实

- ESC 分布时钟寄存器的位宽和 1 ns 分辨率，需对 ETG.1000.4 或 ESC 数据手册原文，ETG.2200 §3.6 只保证“远好于 1 µs”。
- 某型人形机器人声称的最小周期（数十微秒量级）取决于主站、从站数量和帧长，不是规范里的一个常数。
- AL Control 中 Init / Pre-Operational 的具体写入值，以 ETG.1000.6 表 103 为准，本页未从该表抄出。

## 相关节点

- [总览与选型](00-索引.md) · [CAN、CANopen 与 CiA 402](02-CAN与CANopen与CiA402.md) · [TSN](04-TSN时间敏感网络.md)
- [机器人与具身智能中的 USB](../78-AI时代的USB/09-机器人与具身智能中的USB.md)
