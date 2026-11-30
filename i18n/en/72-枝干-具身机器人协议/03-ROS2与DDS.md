---
title: "ROS 2, DDS, and RTPS"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/03-ROS2与DDS.md
---
# ROS 2, DDS, and RTPS

> 🌿 Knowledge-tree location: trunk → branch [embodied-robot protocols] → leaf [ROS 2 and DDS]
> ⬆️ Previous leaf: [CAN, CANopen, and CiA 402](02-CAN与CANopen与CiA402.md)

EtherCAT or CANopen on the joint loop delivers process data for one cycle. Between onboard computers, and between a teleoperation station and the robot, the usual tools are ROS 2 topics, services, and actions. The default ROS 2 middleware is DDS. The interoperability wire protocol is DDSI-RTPS. QoS decides whether a lost sample is retried and whether a late reader can see an old sample. It does not replace the servo period.

## 1. DDS and RTPS each own one layer

[OMG DDS 1.4](https://www.omg.org/spec/DDS/1.4/PDF) (formal/2015-04-10) defines data-centric publish/subscribe. A DataWriter writes samples, a DataReader reads them, and both sides declare the service they offer or require with QoS, instead of hand-writing sockets.

[DDSI-RTPS 2.5](https://www.omg.org/spec/DDSI-RTPS/2.5/PDF) (formal/2022-04-01) is the DDS interoperability wire protocol. It only requires the transport to send packets best-effort and connectionless. UDP/IP multicast is the typical transport underneath. Reliability, where it is required, is retransmission above that transport (the specification's transport model, and the behavior in §8.4). RTPS can therefore run on an unreliable network, and it can also sit on a reliable transport, but interoperability assumes best-effort.

```mermaid
flowchart TB
    APP["ROS 2 node<br/>topics / services / actions"]
    RMW["rmw interface"]
    DDS["DDS 1.4<br/>QoS and entities"]
    RTPS["DDSI-RTPS 2.5<br/>SPDP and SEDP"]
    UDP["UDP or another transport"]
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

When the DDS implementation changes (Fast DDS, Cyclone DDS, and others), node code still faces rmw. When the rmw is not DDS, the wire protocol is no longer RTPS. See section 4.

## 2. QoS: reliability, durability, history

DDS 1.4 §2.2.3 splits QoS into independent policies. The three that robot topics meet most often:

| Policy | Values | What the specification says | Clause |
|---|---|---|---|
| RELIABILITY | RELIABLE or BEST_EFFORT | RELIABLE: try to deliver every sample in the history. The DataWriter default is RELIABLE. BEST_EFFORT: retransmission is not required. The DataReader and Topic default is BEST_EFFORT | §2.2.3.14 |
| DURABILITY | VOLATILE, TRANSIENT_LOCAL, TRANSIENT, PERSISTENT | VOLATILE is the default: deliver only to readers that already exist when the sample is written. TRANSIENT_LOCAL keeps samples in the writer's memory for a late reader. The order is VOLATILE < TRANSIENT_LOCAL < TRANSIENT < PERSISTENT | §2.2.3.4 |
| HISTORY | KEEP_LAST or KEEP_ALL | KEEP_LAST is the default, and the default depth is 1: keep only the latest samples. KEEP_ALL tries to keep every sample. RESOURCE_LIMITS caps the memory | §2.2.3.18 |

A requester cannot ask for more reliability than the offerer provides: BEST_EFFORT is below RELIABLE (the compatibility rule in §2.2.3.14). A BEST_EFFORT camera topic paired with a subscription that requires RELIABLE will not match. That is a configuration error visible at discovery, not a cable fault.

ROS 2 prepares several presets in rmw. The source is [`rmw/qos_profiles.h`](https://github.com/ros2/rmw/blob/rolling/rmw/include/rmw/qos_profiles.h) (rolling):

| Preset | History | depth | Reliability | Durability |
|---|---|---|---|---|
| `rmw_qos_profile_sensor_data` | KEEP_LAST | 5 | BEST_EFFORT | VOLATILE |
| `rmw_qos_profile_default` | KEEP_LAST | 10 | RELIABLE | VOLATILE |
| `rmw_qos_profile_services_default` | KEEP_LAST | 10 | RELIABLE | VOLATILE |
| `rmw_qos_profile_parameters` | KEEP_LAST | 1000 | RELIABLE | VOLATILE |
| `rmw_qos_profile_rosout_default` | KEEP_LAST | 1000 | RELIABLE | TRANSIENT_LOCAL |

The sensor preset is BEST_EFFORT with depth 5: the next frame replaces the last one, and a lost frame should not stall the control loop. Services and parameters are RELIABLE. `rosout` also sets durability to TRANSIENT_LOCAL. The lifespan field in that header is `{10, 0}`.

These presets are still not a joint period. If a 1 kHz torque command is only a ROS topic, the latency bound is the operating-system scheduler and the network. DDS RELIABLE only promises retransmission. It does not promise delivery before the next millisecond. Cyclic servos stay on the process data of [EtherCAT](01-EtherCAT.md) or [CiA 402](02-CAN与CANopen与CiA402.md).

## 3. Discovery: SPDP and SEDP

RTPS 2.5 §8.5 makes discovery its own module. For interoperability, an implementation must at least provide the Simple Participant Discovery Protocol (SPDP) and the Simple Endpoint Discovery Protocol (SEDP). See §8.5.1. The specification allows other discovery protocols, but this pair is the interoperability floor.

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Participant A
        participant A as Participant A
    end
    box rgba(243,232,255,0.45) Participant B
        participant B as Participant B
    end
    A->>B: SPDP announces the participant
    B-->>A: SPDP announces the participant
    A->>B: SEDP exchanges DataWriters and DataReaders
    Note over A,B: User data flows only after topic, type, and QoS match
```

SPDP lets participants in a domain see each other. SEDP exchanges readers and writers, including topic, type, and QoS. When QoS is incompatible the endpoints exist, but user data does not pass. When the teleoperation computer and the robot are not in the same DDS domain, or multicast is dropped by the network, the symptom is "the nodes are up and the topics do not meet". Check discovery before the joint bus.

## 4. Zenoh and micro-ROS

Zenoh can be another ROS 2 rmw (`rmw_zenoh`). It is not the DDS wire protocol. A micro-ROS maintainer notes in [micro-ROS-Agent #243](https://github.com/micro-ROS/micro-ROS-Agent/issues/243) that DDS and Zenoh do not interoperate on the wire, and that official micro-ROS releases do not treat Zenoh as the same transport as DDS. Switching the rmw inside one process from Fast DDS to Zenoh keeps the topic API. A peer that is already speaking DDS does not automatically understand the new wire.

micro-ROS targets microcontrollers. eProsima states that [Micro XRCE-DDS](https://www.eprosima.com/middleware/add-ons/micro-xrce-dds) is its default middleware and that it implements the OMG DDS-XRCE protocol: a client with very little memory delegates reads and writes to an XRCE Agent, and the Agent is the one that appears in the DDS global data space. That is not a full RTPS participant inside the MCU. A gripper or sensor MCU that needs to join the ROS graph commonly goes through micro-ROS to an Agent, rather than running SPDP itself.

## 5. to be verified

- A particular ROS distribution changing the default rmw away from Fast DDS. Follow that distribution's release notes. This page only says that the default middleware is DDS and that the wire protocol is RTPS.
- After an access point drops multicast on Wi-Fi, discovery has to move to unicast peers. The environment variables differ by rmw implementation. This page does not copy a list that will go stale.

## Related nodes

- [Overview](00-索引.md) · [TSN](04-TSN时间敏感网络.md) · [EtherCAT](01-EtherCAT.md)
