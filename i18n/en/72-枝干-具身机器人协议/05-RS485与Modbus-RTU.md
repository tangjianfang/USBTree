---
title: "RS-485 and Modbus RTU"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/05-RS485与Modbus-RTU.md
---
# RS-485 and Modbus RTU

> 🌿 Knowledge-tree location: trunk → branch [embodied-robot protocols] → leaf [RS-485 and Modbus RTU]
> ⬆️ Previous leaf: [TSN](04-TSN时间敏感网络.md)

A gripper, a simple valve island, or some force sensors do not need 64 bytes every millisecond. The usual wiring is the TIA/EIA-485 differential multipoint bus, with Modbus RTU on top. 485 specifies the electrical layer. It does not specify newtons or millimetres inside a register. Those meanings live in the Modbus application, and many devices still use a vendor-defined register map.

## 1. TIA/EIA-485 specifies the electrical layer, not a baud rate

The account of TIA/EIA-485-A in [Analog Devices AN-960](https://www.analog.com/en/resources/app-notes/an-960.html) matches the "485 specification highlights" in [TI SLLA036](https://www.ti.com/lit/an/slla036d/slla036d.pdf). Electrical limits that can be checked:

| Item | Limit | Source |
|---|---|---|
| Receiver differential threshold | ±200 mV. A difference of at least +200 mV is one logic level, and at most −200 mV is the other. The region in between is not guaranteed | AN-960. TI lists receiver sensitivity as ±200 mV |
| Common-mode range | −7 V to +12 V | TI SLLA036 highlights table |
| Unit load | A 1-unit-load receiver has an input impedance of at least 12 kΩ. A line allows at most 32 unit loads | AN-960. TI SLLA036 §2.1 |
| Lighter receivers | A 1/4 unit load allows 128 nodes, and a 1/8 unit load allows 256 nodes | AN-960 Table 1. That is the arithmetic for a lighter device, not a change of the standard's node count to 256 |

The standard does not specify one maximum baud rate or one maximum cable length. How long the cable is, and how fast the signal is, depends on the driver, the termination, and the topology (TI SLLA036 §2.1: whether to terminate depends on maximum length and signaling rate). The selection table therefore does not say "485 means 115200 baud and 1200 metres". Those two numbers often appear on an application-note curve. They are not a specification constant this page will freeze.

A and B are a differential pair. AN-960: when the driver input is a logic 1, A is positive with respect to B. When the receiver sees A−B of at least 200 mV, its output is a logic 1. Noise that lands on both wires is rejected because the receiver looks at the difference.

## 2. The Modbus RTU frame

The application protocol and the serial mapping are two public documents: the [MODBUS Application Protocol](https://www.modbus.org/file/secure/modbusprotocolspecification.pdf) and the [MODBUS over Serial Line Specification and Implementation Guide V1.02](https://www.modbus.org/file/secure/modbusoverserial.pdf) (20 December 2006).

The serial PDU length comes from the application protocol's account of the historical limit: the RS-485 ADU is at most 256 bytes, so the PDU is 256 minus 1 address byte minus 2 CRC bytes, which is 253 bytes. The ADU is 253 + 1 + 2 = 256 bytes.

Addressing (serial specification §2.2): 0 is the broadcast address, 1–247 are individual slave addresses, and 248–255 are reserved. The master has no address. Only one master transmits at a time, and a slave does not speak first. A unicast transaction is a request plus a reply. A broadcast has no reply.

RTU is the transmission mode every device must implement. ASCII is optional. The default is RTU (§2.5). An RTU frame is binary: address, function code, data, CRC. The CRC low byte is sent first.

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Master
        participant M as Master
    end
    box rgba(243,232,255,0.45) Slave
        participant S as Gripper or sensor
    end
    Note over M,S: At least 3.5 character times idle before the frame
    M->>S: Address + function + data + CRC
    S-->>M: Same address + function + data + CRC
    Note over M,S: At least 3.5 character times idle after the frame
```

Timing (§2.5.1): frames are separated by a silent interval of at least 3.5 character times (t3.5). If the silence between two characters is more than 1.5 character times (t1.5), the frame is incomplete and is discarded. At baud rates up to 19200 bit/s the two timers must follow the real character time. Above 19200 bit/s the specification recommends a fixed t1.5 of 750 µs and a fixed t3.5 of 1.750 ms.

The function code selects reading holding registers, writing one register, or writing several registers. A gripper's open/close command or torque limit usually lives at a register number the vendor defined. The Modbus specification only says how to move those registers. It does not say that 0x0100 is an opening percentage. Changing grippers changes the register map. It does not change the frame format.

## 3. Where this sits on a robot

Modbus RTU fits an end effector that is asked once and answers once: open, close, read a temperature, read a limit switch. It does not fit as the cyclic bus for every joint in the body. The master has to poll, a slave cannot jump the queue, and each frame also pays for 3.5 characters of silence. A force loop or a 1 kHz position loop stays on [CiA 402](02-CAN与CANopen与CiA402.md) or [EtherCAT](01-EtherCAT.md).

Compared with CAN, 485 is an electrical standard. Modbus can run on it, and so can some other private byte stream. A differential pair does not by itself mean function codes and a CRC. Compared with a USB adapter, the timing on the bus is still the 485 character time. Jitter on the USB side is covered in [USB in robots and embodied intelligence](../78-AI时代的USB/09-机器人与具身智能中的USB.md). The moment the host receives an URB is not proof that t3.5 was met.

## 4. to be verified

- Eye-diagram margin at one length and one baud rate. TIA-485 does not give a single pair. Read the transceiver data sheet and the cable.
- "Register 0x0100 is the opening percentage" on one gripper belongs to that product manual, not to the Modbus application protocol.

## Related nodes

- [Overview](00-索引.md) · [CAN, CANopen, and CiA 402](02-CAN与CANopen与CiA402.md)
- [USB in robots and embodied intelligence](../78-AI时代的USB/09-机器人与具身智能中的USB.md)
