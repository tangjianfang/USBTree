---
title: "CAN, CANopen, and CiA 402"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/02-CAN与CANopen与CiA402.md
---
# CAN, CANopen, and CiA 402

> 🌿 Knowledge-tree location: trunk → branch [embodied-robot protocols] → leaf [CAN and CiA 402]
> ⬆️ Previous leaf: [EtherCAT](01-EtherCAT.md)

In joints, battery management, and the chassis, CAN is a multi-master bus with short frames. CANopen (CiA 301) puts an object dictionary and network management on top of it. CiA 402 is the drives and motion-control device profile: how a drive moves from "switch on disabled" to "operation enabled", and the three cyclic modes for position, velocity, and torque. The current data-link text is ISO 11898-1:2024. The CiA 301 and CiA 402 bodies are obtained from CiA. Every sentence below that could be checked points at a public CiA page, or at a drive manual that says it implements CiA 402.

## 1. CAN CC and CAN FD

ISO 11898-1:2024 puts classic frames and FD frames in one data-link standard. Terms from the [public ISO preview](https://cdn.standards.iteh.ai/samples/86384/ca6e28c79b6b4388a5104dfda2332666/ISO-11898-1-2024.pdf):

| Format | Identifier | Data field | Bit rate |
|---|---|---|---|
| Classic base (CBFF) | 11 bits | up to 8 bytes | one bit rate |
| Classic extended (CEFF) | 29 bits | up to 8 bytes | one bit rate |
| FD base (FBFF) | 11 bits | data frame, up to 64 bytes | two bit rates are allowed |
| FD extended (FEFF) | 29 bits | data frame, up to 64 bytes | two bit rates are allowed |

[CiA on CAN FD](https://www.can-cia.org/can-knowledge/can-fd-the-basic-idea): the arbitration bit rate depends on the topology and is limited to 1 Mbit/s. The data phase can be faster, because only one node is transmitting, and the ceiling is the transceiver. The specification does not add a single global megabit number. A recessive FDF bit marks an FD frame. A recessive BRS bit is what switches to the second bit rate. CAN FD does not support remote frames.

CRC: the [CiA CRC note](https://www.can-cia.org/can-knowledge/cyclic-redundancy-check-crc-in-can-frames) matches the [CANdictionary](https://can-cia.org/fileadmin/cia/documents/brochures/can_dictionary_v13_2026.pdf). A classic frame uses a 15-bit CRC. An FD frame uses a 17-bit polynomial when the data field is up to 16 bytes, and a 21-bit polynomial for 20–64 bytes. The CRC field also has fixed stuff bits and a stuff count. Legal data-field lengths are not every byte count: 0–8, then 12, 16, 20, 24, 32, 48, and 64 (CiA's account of DLC coding). Application data of any other length is padded to the next legal length.

Non-ISO CAN FD (no stuff-bit count) is not compatible with ISO 11898-1. CiA recommends not mixing the two in a product.

## 2. CANopen: NMT, PDO, and SDO

[CiA on network management](https://www.can-cia.org/can-knowledge/network-management) (CANopen CC, CiA 301): after power-up the device enters NMT Initialization. When initialization finishes it enters Pre-operational on its own and sends the boot-up message. In Pre-operational, SDOs are allowed and PDOs must be off. PDOs are allowed only in Operational. In Stopped the device reacts only to NMT commands, and it reports its state with the error-control protocol.

The NMT message is CAN-ID 0 and 2 data bytes: a command specifier plus a node-id. Node-id 0 means every node. The [CiA 301 poster](https://www.can-cia.org/fileadmin/cia/documents/brochures/canopen_cc_poster_A1_2026.pdf) gives the command specifiers: 1 go to Operational, 2 go to Stopped, 128 go to Pre-operational, 129 application reset, 130 communication reset. Heartbeat and boot-up use `0x700 + node-ID`. The node-state byte is 4 = Stopped, 5 = Operational, 127 = Pre-operational. The default SDO is `0x600 + node-ID` client to server and `0x580 + node-ID` server to client.

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> PREOP : init done, boot-up sent
    PREOP --> OP : NMT Start
    OP --> PREOP : NMT 128
    OP --> STOPPED : NMT Stop
    PREOP --> STOPPED : NMT Stop
    STOPPED --> PREOP : NMT 128
    STOPPED --> OP : NMT Start
```

A PDO is cyclic process data. An SDO reads or writes the object dictionary. A drive accepts target position or torque on a PDO only after it is Operational. The application layer for CANopen FD is CiA 1301. It is not CiA 301 placed unchanged onto CAN FD. The NMT description on this page is for CiA 301.

## 3. CiA 402: state machine and CSP / CSV / CST

CiA 402 (drives and motion control device profile, also published as the CANopen drive profile inside IEC 61800-7) requests a state with controlword `0x6040` and reports it with statusword `0x6041`. The [Nanotec manual](https://www.nanotec.com/us/en/products/manual/m/pd2e-modbusrtu-en/p/general%2Fds402_power_state_machine.html) says this state machine is defined in CANopen standard 402 and gives the statusword masks. The mode object is `0x6060`. The mode that is actually active is `0x6061`.

| Statusword `0x6041` mask | State |
|---|---|
| `xxxx xxxx x0xx 0000` | Not ready to switch on |
| `xxxx xxxx x1xx 0000` | Switch on disabled |
| `xxxx xxxx x01x 0001` | Ready to switch on |
| `xxxx xxxx x01x 0011` | Switched on |
| `xxxx xxxx x01x 0111` | Operation enabled |
| `xxxx xxxx x00x 0111` | Quick stop active |
| `xxxx xxxx x0xx 1111` | Fault reaction active |
| `xxxx xxxx x0xx 1000` | Fault |

The [WD DRIVE CiA 402 note](https://www.wd-drive.com/en/docs/modes/cia402/) gives one set of controlword values: Shutdown `0x0006`, Switch on `0x0007`, Enable operation `0x000F`, Disable voltage `0x0000`, Quick stop `0x0002`, Fault reset `0x0080`. Those are the command values in that implementation's manual. The table number inside CiA 402 itself is to be verified.

```mermaid
stateDiagram-v2
    [*] --> SOD
    SOD --> RSO : Shutdown
    RSO --> SWON : Switch on
    SWON --> OP : Enable operation
    OP --> QS : Quick stop
    OP --> FAULT : fault
    FAULT --> SOD : Fault reset
    state "Switch on disabled" as SOD
    state "Ready to switch on" as RSO
    state "Switched on" as SWON
    state "Operation enabled" as OP
    state "Quick stop" as QS
    state "Fault" as FAULT
```

Values of `0x6060`, taken from public manuals that say they implement CiA 402 / IEC 61800-7 ([AMK](https://doku.amk-motion.com/en/Subsystems/PDK_206016_DS402_Standard_en/Content/Projekt/Interfaces/PDK_206016_DS402_Standard/Objekte/0x6060.htm), [Myostat](https://docs.myostat.ca/cm1-e/user-guide/cia-402-drives-and-motion-control-device-profile), [WD DRIVE](https://www.wd-drive.com/en/docs/modes/cia402/)):

| Value | Mode | What it means on a joint |
|---|---|---|
| 1 | Profile position (PP) | The drive plans the position trajectory itself |
| 3 | Profile velocity (PV) | The drive plans the velocity trajectory itself |
| 4 | Profile torque (PT) | A torque trajectory. Listed by WD. Not every drive implements it |
| 6 | Homing (HM) | Find the zero |
| 7 | Interpolated position (IP) | Interpolated position. Listed by WD |
| 8 | Cyclic synchronous position (CSP) | The master writes a target position every cycle |
| 9 | Cyclic synchronous velocity (CSV) | The master writes a target velocity every cycle |
| 10 | Cyclic synchronous torque (CST) | The master writes a target torque every cycle |

Cyclic servos on humanoid and legged robots usually use CSP, CSV, or CST. The master (a CANopen manager, or an EtherCAT main device via CoE) updates the target every cycle, and the drive closes the inner loop. PP and PV leave the trajectory inside the drive. That fits a point-to-point move, not a whole-body target that changes every millisecond. CST leaves the torque loop in the drive and the master sends torque. CSP leaves the position set-point with the master.

The same objects can be mapped into EtherCAT process data. See [CoE on EtherCAT](01-EtherCAT.md). The cycle is then the EtherCAT frame and the distributed clock. The NMT state machine is no longer the tick on that bus.

## 4. to be verified

- Table and clause numbers inside the CiA 402 and CiA 301 texts. The mode values and statusword masks above come from several public implementation manuals, not from a cell-by-cell copy of the paid PDF.
- The maximum bit rate of the CAN FD data phase. CiA says it is set by the transceiver and the topology. This page does not write product habits such as 5 Mbit/s or 8 Mbit/s.
- "This joint module ships in CST" is a product fact. It has to come from that module's manual. It does not follow from CiA 402.

## Related nodes

- [Overview](00-索引.md) · [EtherCAT](01-EtherCAT.md) · [RS-485 and Modbus RTU](05-RS485与Modbus-RTU.md)
