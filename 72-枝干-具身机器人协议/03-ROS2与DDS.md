---
title: "ROS 2、DDS 与 RTPS"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/03-ROS2与DDS.md
---
# ROS 2、DDS 与 RTPS

> 🌿 知识树位置: 树干 → 枝干[具身机器人协议] → 叶[ROS 2 与 DDS]
> ⬆️ 上一叶: [CAN、CANopen 与 CiA 402](02-CAN与CANopen与CiA402.md)

关节回路上的 EtherCAT 或 CANopen 交付的是一个周期里的过程数据。机载计算机之间、以及遥操作端和机器人之间，常见的是 ROS 2 的话题、服务和动作。ROS 2 的默认中间件是 DDS；线上的互操作协议是 DDSI-RTPS。QoS 决定“丢了要不要重传、晚加入的读者能不能看到旧样本”，不代替伺服周期。

## 一、DDS 与 RTPS 各管一层

[OMG DDS 1.4](https://www.omg.org/spec/DDS/1.4/PDF)（formal/2015-04-10）定义以数据为中心的发布/订阅：DataWriter 写入样本，DataReader 读出样本，双方用 QoS 声明自己提供和要求的服务，而不是手写套接字。

[DDSI-RTPS 2.5](https://www.omg.org/spec/DDSI-RTPS/2.5/PDF)（formal/2022-04-01）是 DDS 的互操作线协议。它只要求传输提供无连接、尽力而为的发包能力，UDP/IP 多播就是典型底下；可靠性由 RTPS 在传输之上重传（规范对传输模型的叙述，以及 §8.4 的行为）。因此 RTPS 可以跑在不可靠的网络上，也可以叠在一条可靠传输上，但互操作假设的是尽力而为。

```mermaid
flowchart TB
    APP["ROS 2 节点<br/>话题 / 服务 / 动作"]
    RMW["rmw 接口"]
    DDS["DDS 1.4<br/>QoS 与实体"]
    RTPS["DDSI-RTPS 2.5<br/>SPDP 与 SEDP"]
    UDP["UDP 或其它传输"]
    APP --> RMW --> DDS --> RTPS --> UDP
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    class APP host
    class RMW,DDS os
    class RTPS state
    class UDP hw
```

换一家 DDS 实现（Fast DDS、Cyclone DDS 等）时，节点代码仍对着 rmw。换到不是 DDS 的 rmw 时，线协议就不再是 RTPS，见第四节。

## 二、QoS：可靠性、耐久性、历史

DDS 1.4 §2.2.3 把 QoS 拆成独立策略。和机器人话题最常对着的三条：

| 策略 | 取值 | 规范怎么说 | 章节 |
|---|---|---|---|
| RELIABILITY | RELIABLE 或 BEST_EFFORT | RELIABLE：尽力把历史里的样本都送到。DataWriter 的默认是 RELIABLE。BEST_EFFORT：可以不重传。DataReader 和 Topic 的默认是 BEST_EFFORT | §2.2.3.14 |
| DURABILITY | VOLATILE、TRANSIENT_LOCAL、TRANSIENT、PERSISTENT | VOLATILE 是默认：只发给写的时候已经存在的读者。TRANSIENT_LOCAL 把样本留在写者内存里，给晚加入的读者。次序是 VOLATILE < TRANSIENT_LOCAL < TRANSIENT < PERSISTENT | §2.2.3.4 |
| HISTORY | KEEP_LAST 或 KEEP_ALL | KEEP_LAST 是默认，depth 默认 1：只留最近若干样本。KEEP_ALL 试图留下全部，资源上限由 RESOURCE_LIMITS 决定 | §2.2.3.18 |

请求方的可靠性不能高于提供方：BEST_EFFORT 低于 RELIABLE（§2.2.3.14 的兼容规则）。一个 BEST_EFFORT 的相机话题配一个要求 RELIABLE 的订阅，匹配会失败。这是发现阶段就能看出来的配置错误，不是线缆故障。

ROS 2 在 rmw 里准备了几组预设，源码是 [`rmw/qos_profiles.h`](https://github.com/ros2/rmw/blob/rolling/rmw/include/rmw/qos_profiles.h)（rolling）：

| 预设 | History | depth | Reliability | Durability |
|---|---|---|---|---|
| `rmw_qos_profile_sensor_data` | KEEP_LAST | 5 | BEST_EFFORT | VOLATILE |
| `rmw_qos_profile_default` | KEEP_LAST | 10 | RELIABLE | VOLATILE |
| `rmw_qos_profile_services_default` | KEEP_LAST | 10 | RELIABLE | VOLATILE |
| `rmw_qos_profile_parameters` | KEEP_LAST | 1000 | RELIABLE | VOLATILE |
| `rmw_qos_profile_rosout_default` | KEEP_LAST | 1000 | RELIABLE | TRANSIENT_LOCAL |

传感器预设用 BEST_EFFORT、深度 5：下一帧会覆盖上一帧，不值得为丢帧停住控制回路。服务和参数用 RELIABLE。`rosout` 另把耐久性设为 TRANSIENT_LOCAL，寿命字段在该头文件里是 `{10, 0}`。

这些预设仍然不是关节周期。1 kHz 的力矩命令若只做成一个 ROS 话题，时延上界由操作系统调度和网络决定，DDS 的 RELIABLE 只保证重传，不保证在下一个毫秒之前送到。周期伺服仍应留在 [EtherCAT](01-EtherCAT.md) 或 [CiA 402](02-CAN与CANopen与CiA402.md) 的过程数据上。

## 三、发现：SPDP 与 SEDP

RTPS 2.5 §8.5 把发现单独成模块。为实现互操作，实现至少要做简单参与者发现协议（Simple Participant Discovery Protocol，SPDP）和简单端点发现协议（Simple Endpoint Discovery Protocol，SEDP），见 §8.5.1。规范允许换别的发现协议，但互操作的底线是这一对。

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) 参与者 A
        participant A as 参与者 A
    end
    box rgba(243,232,255,0.45) 参与者 B
        participant B as 参与者 B
    end
    A->>B: SPDP 宣告参与者
    B-->>A: SPDP 宣告参与者
    A->>B: SEDP 交换 DataWriter 与 DataReader
    Note over A,B: 话题名、类型与 QoS 匹配后才传用户数据
```

SPDP 让域里的参与者互相看见；SEDP 交换读者和写者，包括话题、类型和 QoS。QoS 不兼容时，端点存在，但用户数据不过去。遥操作电脑和机器人不在同一 DDS 域、或多播被网络丢掉时，表现是“节点都在、话题对不上”，要先查发现，再查关节总线。

## 四、Zenoh 与 micro-ROS

Zenoh 可以作为另一套 ROS 2 rmw（`rmw_zenoh`）。它和 DDS 不是同一种线协议：micro-ROS 维护者在 [micro-ROS-Agent #243](https://github.com/micro-ROS/micro-ROS-Agent/issues/243) 说明，DDS 与 Zenoh 在线上不能互通，官方 micro-ROS 发行也不把 Zenoh 当作和 DDS 相同的传输。同一进程里把 rmw 从 Fast DDS 换成 Zenoh，话题 API 仍在；已经在用 DDS 的对端不会因此自动听懂。

micro-ROS 面向微控制器。eProsima 写明 [Micro XRCE-DDS](https://www.eprosima.com/middleware/add-ons/micro-xrce-dds) 是其默认中间件，实现的是 OMG 的 DDS-XRCE：资源很少的客户端把读写委托给一个 XRCE Agent，由 Agent 出现在 DDS 全局数据空间里。它不是把完整 RTPS 参与者放进 MCU。夹爪或传感器 MCU 若要进 ROS 图，常见路径是 micro-ROS 到 Agent，而不是自己做 SPDP。

## 五、待核实

- 某次 ROS 发行版把默认 rmw 从 Fast DDS 改成别的实现。以该发行的发行说明为准，本页只写“默认中间件是 DDS，线协议是 RTPS”。
- Wi-Fi 上多播被接入点丢掉之后，发现要改成单播对等点。具体环境变量随 rmw 实现变化，不在这里抄一份会过期的清单。

## 相关节点

- [总览](00-索引.md) · [TSN](04-TSN时间敏感网络.md) · [EtherCAT](01-EtherCAT.md)
