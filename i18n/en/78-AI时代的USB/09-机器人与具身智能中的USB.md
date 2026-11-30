---
title: "USB in Robotics and Embodied Intelligence"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/09-机器人与具身智能中的USB.md
---
# USB in Robotics and Embodied Intelligence

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part B · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [Four transfer types](../10-树干-USB核心/06-四种传输类型.md) · [Physical layer and electrical characteristics](../10-树干-USB核心/03-物理层与电气特性.md)

The "brain" of an embodied-intelligence robot is often a computer with a GPU/NPU. The cameras, depth sensors, IMUs, microphones, and CAN-bus converters on its body are attached in large numbers over USB — because USB is cheap, plug-and-play, and the drivers already exist. But USB was designed for desktop peripherals. Put it next to a motor, or inside a control loop, and you have to be clear about its limits.

<!-- overview -->
**Structure of this article at a glance (mind map)**

```mermaid
mindmap
  root(("USB in robotics and<br/>embodied intelligence"))
    USB timing:<br/>polling, quantization, and jitter
    Compared with EtherCAT,<br/>CAN, and Ethernet
    CAN-USB converters
    USB engineering problems on a robot
    New requirements in the AI era
```

## 1. USB timing: polling, quantization, and jitter

**[Fact]** USB is a host-scheduled polled bus. A device cannot start a transfer on its own. The polling period of an interrupt endpoint is decided by `bInterval`: the full-speed unit is 1 ms (1–255), and high speed is 2^(bInterval−1) × 125 µs (see [Four transfer types](../10-树干-USB核心/06-四种传输类型.md)). Bus time is scheduled in frames (1 ms at full speed) and microframes (125 µs at high speed).

**[Opinion]** Three engineering conclusions follow:

1. **Data from a full-speed device arrives on the host quantized at 1 ms**, and from a high-speed device at 125 µs. Use a full-speed CAN-USB converter for a control loop above 1 kHz, and the phase error is measured in milliseconds.
2. **The period at the USB layer is determinate, but end to end it is not.** After the host controller hands the completion event to the operating system, when a thread processes it depends on interrupt coalescing, the scheduler, and CPU load. General-purpose Linux/Windows does not guarantee an upper bound on that interval.
3. **Devices that share a controller affect each other.** When several cameras and a CAN converter hang off the same controller, bandwidth reservation and interrupt load add up (the `-ENOSPC` when camera bandwidth is not enough is in [article 07](07-UVC与UAC喂给模型-带宽与延迟计算.md)).

## 2. Compared with EtherCAT, CAN, and Ethernet

**[Fact]** EtherCAT's Distributed Clocks can keep the synchronization jitter of the slaves significantly below 1 µs ([EtherCAT Technology Group · technology introduction](https://www.ethercat.org/en/technology.html)). On Linux, CAN is provided as a network interface through the SocketCAN subsystem ([kernel documentation · SocketCAN](https://docs.kernel.org/networking/can.html)).

| Dimension | USB (2.0/3.x) | EtherCAT | CAN / CAN FD | Standard Ethernet (UDP/GigE cameras) |
|---|---|---|---|---|
| Topology | A host-centered tree, extended through hubs | Line/ring; a frame "reads and writes on the fly" as it passes each slave | A multi-master broadcast bus | A switched star |
| Synchronization/determinism | The frame/microframe period is determinate; end to end it depends on the host OS | Distributed-clock jitter ≪ 1 µs (official statement) | Arbitration is determinate; bandwidth is small | Best effort (needs an enhancement such as TSN) |
| Cable length | The USB 2.0 specification recommends 5 m (see [Physical layer](../10-树干-USB核心/03-物理层与电气特性.md)) | Up to the hundred-meter class between nodes (Ethernet physical layer) | Decreases as the bit rate increases | Hundred-meter class |
| Power | VBUS / PD | Generally externally powered | Externally powered | PoE can be used |
| Suited to | Cameras, depth sensors, debug ports, low-rate sensors | Joint servos, hard-real-time motion control | Motor drivers, battery management, the chassis | Multiple cameras, long distance, large bandwidth |

**[Opinion]** A common and reasonable split: **the servo control loop goes over EtherCAT or CAN, perception data goes over USB 3.x or Ethernet, and USB 2.0 is left for debug and low-rate sensors.** Putting joint-torque control inside a USB loop is the most common root of "it runs, but it does not run steadily" in an embodied-intelligence prototype.

## 3. CAN-USB converters

**[Fact]** The Linux mainline kernel has two common kinds of CAN-USB driver (see `drivers/net/can/usb/Kconfig`):

| Driver | Devices supported | Notes |
|---|---|---|
| `gs_usb` | Geschwister Schneider and candleLight-compatible devices (open-source firmware [candleLight_fw](https://github.com/candle-usb/candleLight_fw)) | An open-source hardware/firmware ecosystem, suited to further development |
| `peak_usb` | The PEAK-System PCAN-USB series, covering CAN 2.0b and CAN FD | A commercial product line |

Both expose the converter as a SocketCAN network interface (such as `can0`). The layer above configures the bit rate with `ip link` and reads and writes with `candump`/`cansend` or a program.

```bash
sudo ip link set can0 type can bitrate 1000000
sudo ip link set can0 up
candump can0
```

**[Calculation]** Classic CAN at 1 Mbit/s: a standard-format frame with 8 bytes of data is about 108 bits not counting bit stuffing (44 bits of frame-format overhead + 64 bits of data), plus a 3-bit interframe gap, about 111 bits, that is about 111 µs/frame, at most about 9,000 frames/second. By comparison, a full-speed USB frame period of 1 ms may pile up about 9 frames — that is where the "arrives in a batch" behavior of a full-speed converter comes from.

**[Experience]** When choosing a CAN-USB converter, prefer a high-speed (480 Mbit/s) model and confirm it can stamp every frame with a hardware timestamp. Use the timestamp, not the host's receive time, to align control and logs.

## 4. USB engineering problems on a robot

**[Fact]** USB-IF has published the *USB Type-C Locking Connector Specification*, which defines the mechanical requirements of a Type-C plug with a locking structure and guidance for mounting the receptacle ([USB-IF document library](https://www.usb.org/document-library/usb-type-cr-locking-connector-specification)), aimed at cases that need to resist coming loose.

**[Experience]**

1. **Device names must be stable**: for several cameras/converters of the same model, bind the name with a udev rule by serial number or physical port path (`/dev/v4l/by-path/`, `/dev/serial/by-id/`). Do not depend on the enumeration order of `/dev/video0` or `ttyACM0`.
2. **Motor noise causes disconnects**: when a motor driver and USB share a bad ground, the usual symptom is the device disconnecting and reconnecting over and over. The order of treatment: cable shield and grounding → add isolation (a USB isolator) → shorten the cable → switch to an industrial hub.
3. **Vibration causes poor contact**: a desktop-grade Type-C plug loosens easily under long-term vibration. Use a locking connector or a mechanical fixture.
4. **Power redundancy**: a sensor that takes VBUS from the main board may reset in the voltage sag at the instant a motor starts. Power critical sensors separately, or use a powered hub.
5. **Recover from a disconnect automatically**: the software must handle "the device disappears and comes back" — listen for udev events and reopen the device, rather than relying on restarting the whole node.

## 5. New requirements in the AI era

**[Opinion]** Embodied intelligence has changed the USB load on a robot in two ways:

- **Multiple cameras + depth + audio enter the model at the same time**, and the bandwidth of a single USB 3.x controller fills up quickly. Compute it first with the formulas in [article 07](07-UVC与UAC喂给模型-带宽与延迟计算.md), then decide whether to spread the load across several controllers or switch to Ethernet cameras.
- **Data collection for training**: teleoperation collection needs the time alignment of many sensor streams. The timestamp precision of USB devices is uneven. Prefer cameras and converters that can provide a hardware timestamp or support an external trigger. The PTS/SCR fields in the UVC payload header (UVC 1.5 §2.4.3.3) can map frame time onto the device clock.

## Related nodes

- [Hubs and connection management](../10-树干-USB核心/09-集线器与连接管理.md) · [Error handling and reliability](../10-树干-USB核心/11-错误处理与可靠性.md)
- [Feeding models with UVC and UAC](07-UVC与UAC喂给模型-带宽与延迟计算.md) · [Lessons and pitfalls](12-经验与坑.md)
- [Embodied-robot communication protocols](../72-枝干-具身机器人协议/00-索引.md): the articles for EtherCAT, CAN/CANopen, ROS 2, TSN, and Modbus live there. This page keeps only the USB boundary.
