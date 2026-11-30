---
title: "EtherCAT: processing on the fly, distributed clocks, and the state machine"
layer: 枝干/具身机器人协议
doc-path: 72-枝干-具身机器人协议/01-EtherCAT.md
---
# EtherCAT: processing on the fly, distributed clocks, and the state machine

> 🌿 Knowledge-tree location: trunk → branch [embodied-robot protocols] → leaf [EtherCAT]
> ⬆️ Previous leaf: [Embodied-robot communication protocols](00-索引.md)

EtherCAT carries process data in an Ethernet frame. Each subordinate device reads or writes while the frame passes, and the frame returns to the main device. The specification text is the ETG.1000 series. The [EtherCAT Compendium](https://www.ethercat.org/en/downloads.html) states that it has the same content as IEC 61158 Type 12. ETG.1000 is parts 1 through 6 (overview, physical layer, data-link service and protocol, application-layer service and protocol); see the [ETG download page](https://www.ethercat.org/en/downloads/downloads_00600A7B120E41D385DC0AF19C034434.htm). The numbers below come from the public Compendium and from the [ETG.2200 implementation guide](https://www.ethercat.org/download/documents/ETG2200_V3i2i3_G_R_EtherCATImplementationGuide.pdf). Both point back at ETG.1000.

## 1. The frame is processed while it passes

The physical layer follows IEEE 802.3. Copper is commonly 100BASE-TX and fiber is 100BASE-FX, both full duplex (Compendium §2). The frame uses EtherType `0x88A4` (IEEE registration). The same content can be carried in UDP/IP, in which case the EtherType is `0x0800` and the destination port is `0x88A4`. ETG.1500 §5.3.7 notes that jitter on the UDP path depends on the protocol stack, so that path is not used for real time. Under a VLAN tag (IEEE 802.1Q) the frame may be up to 1522 bytes. A UDP/IP embedding may be up to 1518 bytes (Compendium).

One EtherCAT frame contains a frame header and one or more datagrams. Each datagram is a 10-byte header, the data, and a 2-byte Working Counter (WKC). The physical address space is 64 KiB: `0x0000`–`0x0FFF` are registers (Compendium §3.9–§3.10).

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Main device
        participant M as Main device
    end
    box rgba(243,232,255,0.45) Subordinate devices
        participant S1 as SubDevice 1
        participant S2 as SubDevice 2
    end
    M->>S1: Frame with EtherType 0x88A4
    Note over S1: Processing starts before the frame ends<br/>a success increments the WKC
    S1->>S2: The frame continues downstream
    S2-->>M: The frame returns and the main device checks the WKC
```

WKC increments (Compendium Table 7): a successful read adds 1, a successful write adds 1, and a successful read and write adds 3 (read +1, write +2). An unsuccessful interaction adds nothing. The main device compares the returned value with the expected value. On a mismatch it typically discards the inputs in that datagram and reads AL Status on each subordinate device to find the cause. The ESC processes the frame in the processing unit after port 0. A frame on the way back is not processed again (ETG.2200 §3.2).

## 2. Distributed clocks

Distributed Clocks (DC) synchronize the clocks inside the ESCs. ETG.2200 §3.6 states that synchronization time between subordinate devices can be guaranteed to much better than 1 µs. Drive subordinate devices turn DC on when several axes must move together. Before entering Pre-Operational, the main device configures System Time so that it follows the reference clock. Before Safe-Operational it writes the cycle, the start time, and the latch configuration (Compendium account of the transitions).

A nanosecond resolution for the DC register, and the cycle a particular robot actually achieves (tens of microseconds, for example), is not a single number in that section of ETG.2200. See the items to be verified.

## 3. PDO, SDO, and CoE

Process data travels in cyclic datagrams, mapped into subordinate-device memory by Sync Manager channels and FMMUs. Acyclic parameters use the mailbox.

CANopen over EtherCAT (CoE) is one of the application-layer mailbox protocols: an object dictionary, SDO upload and download, and emergency objects, all in Compendium §9.5. SDOs configure process-data mapping and application parameters in Pre-Operational. What moves every cycle is still the process data that corresponds to PDOs. The same CiA 402 drive profile can therefore sit on an EtherCAT subordinate device; see [CAN and CiA 402](02-CAN与CANopen与CiA402.md). File transfer commonly uses FoE, often in the optional Bootstrap state (ETG.2200 Table 2).

## 4. State machine

The subordinate device runs the EtherCAT State Machine (ESM). The main device writes the request to the AL Control register `0x0120`. After the configuration is valid, the subordinate device answers in AL Status `0x0130`. On failure it sets the error flag and writes the cause to AL Status Code `0x0134` (ETG.2200 §3.8 and Table 3). ETG.2200 notes that the full transition table is ETG.1000.6 Table 103.

| State | What the application layer can do | Source |
|---|---|---|
| Init (INIT) | No application-layer communication. The main device can access only the data-link information registers | ETG.2200 Table 2 |
| Pre-Operational (PREOP) | Mailbox is available (SDOs). No process data | same table |
| Safe-Operational (SAFEOP) | Mailbox is available and input process data is valid. Outputs stay in a safe state | same table |
| Operational (OP) | Inputs and outputs are both valid | same table |
| Bootstrap (BOOT) | Optional. No process data, mailbox only, commonly FoE firmware download | same table |

Register values stated in the public guide: the request for Safe-Operational is `0x0120 = 0x04`, and the request for Operational is `0x0120 = 0x08` (ETG.2200 Table 3). For Init and Pre-Operational that table only says "write AL Control" and does not give the byte. This page does not fill that in.

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> PREOP : mailbox configured
    PREOP --> SAFEOP : AL Control 0x04
    SAFEOP --> OP : AL Control 0x08
    INIT --> BOOT : optional FoE
    OP --> SAFEOP : main-device request
    SAFEOP --> PREOP : main-device request
    PREOP --> INIT : main-device request
```

The point of Safe-Operational is that inputs are already refreshing while a motor must not yet turn, and an analog output may still sit at its default (Compendium account of Safe-operational). On a joint, the power-up order is therefore: see feedback first, then allow torque.

## 5. to be verified

- The width of the ESC distributed-clock register and a 1 ns resolution need ETG.1000.4 or the ESC data sheet. ETG.2200 §3.6 only guarantees "much better than 1 µs".
- A minimum cycle claimed for one humanoid (tens of microseconds) depends on the main device, the number of subordinate devices, and the frame length. It is not a constant in the specification.
- The AL Control bytes for Init and Pre-Operational follow ETG.1000.6 Table 103. This page did not copy them from that table.

## Related nodes

- [Overview and selection](00-索引.md) · [CAN, CANopen, and CiA 402](02-CAN与CANopen与CiA402.md) · [TSN](04-TSN时间敏感网络.md)
- [USB in robots and embodied intelligence](../78-AI时代的USB/09-机器人与具身智能中的USB.md)
