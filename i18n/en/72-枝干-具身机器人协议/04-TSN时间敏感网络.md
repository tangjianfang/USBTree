---
title: "TSN: 802.1AS and 802.1Qbv"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/04-TSN时间敏感网络.md
---
# TSN: 802.1AS and 802.1Qbv

> 🌿 Knowledge-tree location: trunk → branch [embodied-robot protocols] → leaf [TSN]
> ⬆️ Previous leaf: [ROS 2, DDS, and RTPS](03-ROS2与DDS.md)

Time-Sensitive Networking (TSN) is a set of IEEE 802.1 enhancements that give Ethernet a transmission time that can be calculated. On a humanoid it shows up between onboard computers, or between a computer and a sensor that needs a schedule. It does not replace EtherCAT on the joints. Both aim at determinism, and the mechanisms differ.

## 1. The two standards used most often

| Standard | How to cite it now | What it specifies |
|---|---|---|
| IEEE 802.1AS | generalized Precision Time Protocol, gPTP, a restricted profile of IEEE 1588 | Bridges and end stations share one time |
| IEEE 802.1Qbv | Enhancements for Scheduled Traffic (EST), now part of IEEE 802.1Q | Open or close each egress queue at a stated time, from a gate control list |

Intel's ECI notes point EST at IEEE 802.1Q-2018, say the algorithm is §8.6.8.4 of that standard, and name the Linux queuing discipline `taprio` ([ECI · TSN overview](https://eci.intel.com/docs/3.2/development/performance/tsnrefsw/tsn-overview.html)). The IEEE 802.1AS-2020 management objects define the sync interval as a base-2 logarithm: `logSyncInterval` means an interval of two raised to that power, in seconds (IEEE 802.1AS-2020 §14.8.17–§14.8.20, as referenced by the [public YANG module](https://www.netconfcentral.org/modules/ieee802-dot1as-ptp/2022-01-31/source/raw/)). The default of that logarithm was not checked against the standard text. See the end of this page.

There is no single number for "the bandwidth of TSN". Bandwidth remains the link itself (100 Mbit/s, 1 Gbit/s, or higher). TSN specifies who may occupy that link during which microseconds.

## 2. gPTP aligns the clocks

Before a gate list can be scheduled, bridges and end stations need a shared idea of which nanosecond it is. gPTP in 802.1AS elects a Grandmaster and aligns each port with sync messages and link-delay measurement. The message interval is `logSyncInterval`, in seconds as a power of two, not a hardcoded millisecond.

A robot that only runs best-effort ROS 2 topics can usually work without microsecond alignment. As soon as the next section's gate list is used to guarantee that one stream leaves in a fixed window, the sender and every bridge along the path have to be locked in the gPTP domain. Otherwise the windows do not line up: the protected stream spills into someone else's window, or it finds its own gate shut.

## 3. The time-aware shaper

Each egress queue has a gate. The Gate Control List is a time-ordered list of open and close operations. When `operCycleTime` elapses, the list repeats. An open gate may transmit. A closed gate does not transmit even if the queue holds a frame. Intel's note calls this the former 802.1Qbv and the present 802.1Q EST: priority (PCP) sorts traffic into queues, and a schedule the network has agreed on opens and closes those queues.

```mermaid
flowchart TB
    IN["Arriving Ethernet frame"]
    QH["High-priority queue"]
    QL["Best-effort queue"]
    GH(["High-priority gate"])
    GL(["Best-effort gate"])
    TX["Egress"]
    IN --> QH
    IN --> QL
    QH --> GH
    QL --> GL
    GH -->|"open"| TX
    GL -->|"open"| TX
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class IN,QH,QL,TX hw
    class GH,GL decision
```

The schedule is designed. The switch does not compute an optimal one by itself. A window has to cover the frame length and the transmission time of that hop. More hops add store-and-forward. A window that is too narrow misses the cycle. A window that is too wide starves other traffic. The specification gives the mechanism. It does not give an application constant such as "a humanoid should use a 1 ms cycle".

## 4. This is not EtherCAT

| | EtherCAT | Ordinary Ethernet with TSN |
|---|---|---|
| How a frame moves | A subordinate device edits the datagram as the frame passes, and the frame usually returns to the main device | A switch forwards by destination address. Gates decide when a queue may send |
| Time | Distributed clocks. ETG.2200 §3.6: sync much better than 1 µs | gPTP aligns the ports, and the gate list uses that time |
| Typical place | Joint drives on one line | Computer to computer, or a computer to a sensor with a network port |
| And ROS 2 | The main-device program can be a ROS node. The wire is still EtherCAT | UDP for DDS/RTPS can use a scheduled queue. DDS itself does not create the gate list |

"Put a ROS 2 topic on TSN" means someone configured the priority and the gate list, and gPTP is locked. Plugging a cable into a TSN-capable chip does not by itself give the topic a period bound.

## 5. to be verified

- The factory default of `logSyncInterval` in IEEE 802.1AS (a common claim is −3, which is 125 ms). The public YANG confirms the base-2 definition and the clause numbers §14.8.17–§14.8.20. It does not state the default constant, so the default interval is to be verified.
- Other shapers next to EST in 802.1Q (credit-based shaping, asynchronous shaping) are not expanded here. When they are needed, read the matching clauses of 802.1Q.

## Related nodes

- [Overview](00-索引.md) · [EtherCAT](01-EtherCAT.md) · [ROS 2, DDS, and RTPS](03-ROS2与DDS.md)
