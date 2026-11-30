---
title: "CAN、CANopen 与 CiA 402"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/02-CAN与CANopen与CiA402.md
---
# CAN、CANopen 与 CiA 402

> 🌿 知识树位置: 树干 → 枝干[具身机器人协议] → 叶[CAN 与 CiA 402]
> ⬆️ 上一叶: [EtherCAT](01-EtherCAT.md)

关节、电池管理和底盘里，CAN 是多主、短帧的总线。CANopen（CiA 301）在它上面规定对象字典和网络管理。CiA 402 是驱动器与运动控制设备配置，规定怎么把一只驱动器从“禁止上电”带到“允许运行”，以及周期位置、速度、转矩三种模式。数据链路的现行文本是 ISO 11898-1:2024；CiA 301 / CiA 402 正文需向 CiA 获取。下面能核对的句子都指向 CiA 公开页面，或写明“实现了 CiA 402”的驱动器手册。

## 一、CAN CC 与 CAN FD

ISO 11898-1:2024 把经典帧和 FD 帧放在同一份数据链路标准里。[ISO 公开预览](https://cdn.standards.iteh.ai/samples/86384/ca6e28c79b6b4388a5104dfda2332666/ISO-11898-1-2024.pdf) 的术语：

| 格式 | 标识符 | 数据场 | 位速率 |
|---|---|---|---|
| Classic base（CBFF） | 11 位 | 最多 8 字节 | 单一位速率 |
| Classic extended（CEFF） | 29 位 | 最多 8 字节 | 单一位速率 |
| FD base（FBFF） | 11 位 | 数据帧，可到 64 字节 | 可以两段速率 |
| FD extended（FEFF） | 29 位 | 数据帧，可到 64 字节 | 可以两段速率 |

[CiA 对 CAN FD 的说明](https://www.can-cia.org/can-knowledge/can-fd-the-basic-idea)：仲裁段的位速率取决于拓扑，上限 1 Mbit/s；数据段在只有一个节点发送时可以更快，上限由收发器决定，规范没有再给一个全局兆比特数。FDF 位为隐性表示这是 FD 帧；BRS 为隐性才切换到第二段速率。CAN FD 不支持远程帧。

CRC：[CiA 的 CRC 说明](https://www.can-cia.org/can-knowledge/cyclic-redundancy-check-crc-in-can-frames)与 [CANdictionary](https://can-cia.org/fileadmin/cia/documents/brochures/can_dictionary_v13_2026.pdf) 一致。经典帧是 15 位 CRC。FD 帧在数据场不超过 16 字节时用 17 位多项式，20–64 字节用 21 位多项式，CRC 场还有固定填充位和填充计数。允许的数据场长度不是任意字节：0–8，以及 12、16、20、24、32、48、64（CiA 会刊对 DLC 编码的说明）。不是这些长度的应用数据要填充到下一口允许长度。

非 ISO CAN FD（没有填充计数）与 ISO 11898-1 不兼容，CiA 建议产品里不要混用。

## 二、CANopen：NMT、PDO 与 SDO

[CiA 的网络管理说明](https://www.can-cia.org/can-knowledge/network-management)（对应 CiA 301 的 CANopen CC）：上电后进入 NMT Initialization，初始化结束后自动进入 Pre-operational，并发送 boot-up。Pre-operational 里可以做 SDO，PDO 必须关掉。只有 Operational 才允许 PDO。Stopped 里设备只响应 NMT 命令，并用错误控制协议报告自己的状态。

NMT 报文是 CAN-ID 0、2 字节数据：命令码加节点号，节点号 0 表示全体。[CiA 301 海报](https://www.can-cia.org/fileadmin/cia/documents/brochures/canopen_cc_poster_A1_2026.pdf) 给出的命令码：1 进入 Operational，2 进入 Stopped，128 进入 Pre-operational，129 应用复位，130 通信复位。心跳与 boot-up 使用 `0x700 + node-ID`。节点状态字节：4 = Stopped，5 = Operational，127 = Pre-operational。默认 SDO：客户端到服务器 `0x600 + node-ID`，服务器到客户端 `0x580 + node-ID`。

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> PREOP : 初始化结束并 boot-up
    PREOP --> OP : NMT Start
    OP --> PREOP : NMT 128
    OP --> STOPPED : NMT Stop
    PREOP --> STOPPED : NMT Stop
    STOPPED --> PREOP : NMT 128
    STOPPED --> OP : NMT Start
```

PDO 是周期过程数据，SDO 是对对象字典的读写。驱动器在 Operational 之后才按 PDO 接收目标位置或转矩。CANopen FD 的应用层是 CiA 1301，不是把 CiA 301 原样放上 CAN FD；本页的 NMT 描述针对 CiA 301。

## 三、CiA 402：状态机与 CSP / CSV / CST

CiA 402（驱动器与运动控制设备配置，亦作为 IEC 61800-7 的 CANopen 驱动器配置出版）用控制字 `0x6040` 请求状态，用状态字 `0x6041` 报告状态。[Nanotec 手册](https://www.nanotec.com/us/en/products/manual/m/pd2e-modbusrtu-en/p/general%2Fds402_power_state_machine.html) 写明该状态机定义在 CANopen 标准 402，并给出状态字掩码。模式对象是 `0x6060`，实际生效的模式在 `0x6061`。

| 状态字 `0x6041` 掩码 | 状态 |
|---|---|
| `xxxx xxxx x0xx 0000` | Not ready to switch on |
| `xxxx xxxx x1xx 0000` | Switch on disabled |
| `xxxx xxxx x01x 0001` | Ready to switch on |
| `xxxx xxxx x01x 0011` | Switched on |
| `xxxx xxxx x01x 0111` | Operation enabled |
| `xxxx xxxx x00x 0111` | Quick stop active |
| `xxxx xxxx x0xx 1111` | Fault reaction active |
| `xxxx xxxx x0xx 1000` | Fault |

[WD DRIVE 的 CiA 402 说明](https://www.wd-drive.com/en/docs/modes/cia402/) 给出一组控制字写法：Shutdown `0x0006`，Switch on `0x0007`，Enable operation `0x000F`，Disable voltage `0x0000`，Quick stop `0x0002`，Fault reset `0x0080`。这些是该实现对手册中的命令值；CiA 402 原文的表号见文末待核实。

```mermaid
stateDiagram-v2
    [*] --> SOD
    SOD --> RSO : Shutdown
    RSO --> SWON : Switch on
    SWON --> OP : Enable operation
    OP --> QS : Quick stop
    OP --> FAULT : 故障
    FAULT --> SOD : Fault reset
    state "Switch on disabled" as SOD
    state "Ready to switch on" as RSO
    state "Switched on" as SWON
    state "Operation enabled" as OP
    state "Quick stop" as QS
    state "Fault" as FAULT
```

`0x6060` 的模式值，取自写明实现 CiA 402 / IEC 61800-7 的公开手册（[AMK](https://doku.amk-motion.com/en/Subsystems/PDK_206016_DS402_Standard_en/Content/Projekt/Interfaces/PDK_206016_DS402_Standard/Objekte/0x6060.htm)、[Myostat](https://docs.myostat.ca/cm1-e/user-guide/cia-402-drives-and-motion-control-device-profile)、[WD DRIVE](https://www.wd-drive.com/en/docs/modes/cia402/)）：

| 值 | 模式 | 关节上的含义 |
|---|---|---|
| 1 | Profile position（PP） | 驱动器自己规划位置曲线 |
| 3 | Profile velocity（PV） | 驱动器自己规划速度曲线 |
| 4 | Profile torque（PT） | 转矩曲线。WD 列出；不是每只驱动器都实现 |
| 6 | Homing（HM） | 找零 |
| 7 | Interpolated position（IP） | 插补位置。WD 列出 |
| 8 | Cyclic synchronous position（CSP） | 主站每个周期写目标位置 |
| 9 | Cyclic synchronous velocity（CSV） | 主站每个周期写目标速度 |
| 10 | Cyclic synchronous torque（CST） | 主站每个周期写目标转矩 |

人形和足式机器人的周期伺服多用 CSP、CSV 或 CST：主站（CANopen 管理器，或 EtherCAT 主站经 CoE）每个周期更新目标，驱动器只做内环。PP/PV 把轨迹留在驱动器里，适合点到点，不适合全身每毫秒改一次目标。CST 把力矩环留在驱动器，主站发转矩；CSP 把位置环的设定点留在主站。

同一套对象也可以映射到 EtherCAT 过程数据，见 [EtherCAT 的 CoE](01-EtherCAT.md)。那时候周期由 EtherCAT 帧和分布时钟决定，NMT 状态机不再是那条总线上的节拍。

## 四、待核实

- CiA 402 与 CiA 301 正文的表号、章号。上表的模式值和状态字掩码来自多份公开实现手册，不是从付费 PDF 逐格抄出的。
- CAN FD 数据段的最高位速率。CiA 只说由收发器和拓扑决定，本页不写 5 Mbit/s 或 8 Mbit/s 这类产品常用值。
- 某一款关节模组“出厂就是 CST”属于产品事实，需看该模组手册，不能从 CiA 402 推出来。

## 相关节点

- [总览](00-索引.md) · [EtherCAT](01-EtherCAT.md) · [RS-485 与 Modbus RTU](05-RS485与Modbus-RTU.md)
