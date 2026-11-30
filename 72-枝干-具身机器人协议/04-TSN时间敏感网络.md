---
title: "TSN：802.1AS 与 802.1Qbv"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/04-TSN时间敏感网络.md
---
# TSN：802.1AS 与 802.1Qbv

> 🌿 知识树位置: 树干 → 枝干[具身机器人协议] → 叶[TSN]
> ⬆️ 上一叶: [ROS 2、DDS 与 RTPS](03-ROS2与DDS.md)

时间敏感网络（Time-Sensitive Networking，TSN）是 IEEE 802.1 的一组以太网增强，用来在普通交换式以太网上给出可计算的传输时刻。人形机器人里它出现在机载计算机之间，或计算机与需要时刻表的传感器之间。它不取代关节上的 EtherCAT：两者都追求确定，机制不同。

## 一、两条用得最多的标准

| 标准 | 现在怎么引用 | 它规定什么 |
|---|---|---|
| IEEE 802.1AS | 广义精密时间协议 gPTP，建立在 IEEE 1588 的限制配置上 | 让桥和端点共享一个时间 |
| IEEE 802.1Qbv | 已并入 IEEE 802.1Q 的 Enhancements for Scheduled Traffic（EST） | 按门控列表在指定时间打开或关闭每个出口队列 |

Intel 的 ECI 说明把 EST 指到 IEEE 802.1Q-2018，并写明算法见该标准 §8.6.8.4，Linux 上对应的排队规则是 `taprio`（[ECI · TSN 概述](https://eci.intel.com/docs/3.2/development/performance/tsnrefsw/tsn-overview.html)）。802.1AS-2020 的管理对象把同步间隔定义为 2 的对数：`logSyncInterval` 表示间隔为 2 的该次方秒（IEEE 802.1AS-2020 §14.8.17–§14.8.20 在 [公开 YANG 模块](https://www.netconfcentral.org/modules/ieee802-dot1as-ptp/2022-01-31/source/raw/) 中的引用）。默认的那个对数值本页没有从标准正文核对，见文末。

没有“TSN 的带宽是多少兆比特”这一个数。带宽仍是链路本身（100 Mbit/s、1 Gbit/s 或更高）。TSN 规定的是谁在哪一段微秒里可以占用这条链路。

## 二、gPTP 把时钟对齐

调度门控之前，桥和端点必须对“现在是哪一纳秒”有共同看法。802.1AS 的 gPTP 选一个 Grandmaster，用同步报文和链路延迟测量把各端口的时钟对齐。报文间隔由 `logSyncInterval` 决定，单位是秒的 2 的幂，不是一个写死的毫秒数。

机器人上若只跑 ROS 2 的尽力而为话题，不对齐到微秒通常也能工作。一旦要用下一节的门控列表保证某条流在固定窗口发出，发送侧和每一跳桥的时钟都得在 gPTP 域里，否则窗口对不齐，保护流会挤进别人的窗口，或自己被关在门外。

## 三、时间感知整形器

每个出口队列有一扇门。门控列表（Gate Control List）是按时间排好的开/关操作，列表走完一个 `operCycleTime` 后重复。门开时该队列可以发送，门关时即使队列里有帧也不发。Intel 的说明把这称为原先的 802.1Qbv、现在的 802.1Q EST：用优先级（PCP）把流量分进队列，再按全网同意的时刻表开关队列。

```mermaid
flowchart TB
    IN["到达的以太网帧"]
    QH["高优先级队列"]
    QL["尽力而为队列"]
    GH(["高优先级门"])
    GL(["尽力而为门"])
    TX["出口"]
    IN --> QH
    IN --> QL
    QH --> GH
    QL --> GL
    GH -->|"开"| TX
    GL -->|"开"| TX
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class IN,QH,QL,TX hw
    class GH,GL decision
```

时刻表是设计出来的，不是交换机自动算出来的最优。窗口必须盖住帧长和这一跳的发送时间；多跳还要加上存储转发。窗口留得太窄，帧错过本周期；留得太宽，别的流量被饿死。规范给出机制，不给出“人形机器人应该用 1 ms 周期”这种应用常数。

## 四、和 EtherCAT 不是同一件事

| | EtherCAT | TSN 上的普通以太网 |
|---|---|---|
| 帧怎么走 | 从站在帧飞过时改数据报，帧通常回到主站 | 交换机按目的地址转发，门控决定何时可以从队列发出 |
| 时间 | 分布时钟，ETG.2200 §3.6 的同步远好于 1 µs | gPTP 对齐各端口，再由门控列表使用这个时间 |
| 典型位置 | 关节驱动器串在一条线上 | 计算机与计算机，或计算机与网口传感器 |
| 和 ROS 2 | 主站程序可以是一个 ROS 节点，线上仍是 EtherCAT | DDS/RTPS 的 UDP 可以跑在已调度的队列里，但 DDS 自己不创建门控列表 |

把 ROS 2 话题“放到 TSN 上”意味着：有人配置了优先级和门控列表，并且 gPTP 已经锁定。只是把网线插上支持 TSN 的芯片，话题不会自动获得周期上界。

## 五、待核实

- IEEE 802.1AS 里 `logSyncInterval` 的出厂默认值（常见说法是 −3，即 125 ms）。公开 YANG 只确认了“2 的对数”这一定义和 §14.8.17–§14.8.20 的条款号，没有给出默认常数，故默认间隔待核实。
- 802.1Q 里与 EST 相邻的其它整形（信用整形、异步整形）本页没有展开，需要时直接查 802.1Q 相应条款。

## 相关节点

- [总览](00-索引.md) · [EtherCAT](01-EtherCAT.md) · [ROS 2、DDS 与 RTPS](03-ROS2与DDS.md)
