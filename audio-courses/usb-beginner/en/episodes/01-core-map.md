---
id: 01-core-map
module: core-map
title: Episode 1. The USB map
cover: Map
sources:
  - 00-知识树总图.md
  - 10-树干-USB核心/01-概述与版本演进.md
  - 10-树干-USB核心/02-体系架构与分层模型.md
  - 30-枝干-接口与供电/01-接口形态演进.md
  - 40-枝干-高速演进/03-各版本对比速查.md
---

# Episode 1. The USB map

> Only the Script section is spoken.

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This album is a first pass through USB, in six episodes.
- This episode draws the map. It does not ask you to memorize tables.

### You will learn

- On this bus, the host speaks first.
- Read the speed, not only the version number.
- There are three roles, and a limit on how many devices fit.
- Host and device each have three layers, lined up.

### Chapter: The host speaks first

- USB is a polled bus. A device does not grab the wire.
- Every transaction starts with a token from the host.
- A keyboard looks like it interrupts the computer.
- The computer is asking it, on a schedule.
- The device is more active only for remote wake after suspend.
- NAK, interrupt transfers, and PING still follow this rule.
- When something fails, ask first whether the host asked.

### Chapter: What it replaced

- The back of an old PC had a row of ports.
- Serial, parallel, PS/2, and a game port.
- USB wanted one plug, hot-plug, and power on the cable.
- Several devices can share the bus through a hub.
- Type-C and USB PD later raise the power.
- Alternate modes can carry other protocols.
- Display and PCIe can use the cable. That is a later course.
- Data and power are not the same version number.

### Chapter: Read the speed

- Low speed is about 1.5 megabits per second. Full speed is about 12.
- Both were already common in USB 1.1.
- USB 2.0 adds high speed, nominally 480 megabits per second.
- High speed still uses NRZI and bit stuffing, not 8b/10b.
- 8b/10b starts with SuperSpeed.
- USB 3.0 line rate is 5 gigabits per second.
- After encoding, the lesson puts the payload near 4 gigabits per second.
- Later rates include 10, 20, 40, and 80.
- A box that says USB 3.2 may be 5, 10, or 20.
- Marketing names became USB 5Gbps and USB 10Gbps.
- Old Gen 1 and Gen 2 names have to be mapped back to a rate.

### Chapter: Plugs changed, the pair stayed

- The plug shape has changed across generations.
- USB 2.0 data is still the D+ and D- pair.

### Chapter: Three roles and a tree

```diagram
caption: 一台主机，经集线器，接到多台设备
caption_en: One host, through a hub, to devices.
mermaid: |
  flowchart TB
  H["Host"]:::host
  Hub["Hub"]:::hw
  A["Device"]:::device
  B["Device"]:::device
  H --> Hub
  Hub --> A
  Hub --> B
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- One bus has one host.
- The host assigns addresses, starts transactions, and budgets power.
- A device answers requests and delivers its function.
- A hub is an expander: one upstream port, many downstream ports.
- In the protocol, a hub is also a device.
- Its class code is hex 0 9.
- Physically this is a tree, rooted at the host.
- Logically the host treats each device as point to point.
- Function software does not see the hubs in between.
- The address is 7 bits. Zero is for a device that has no address yet.
- That allows 127 addressable devices, and hubs count.
- Including the root hub, the tree is at most 7 tiers.
- Between host and device, at most 5 external hubs in a chain.
- That limit is about propagation delay, not a product slogan.
- USB 3 later uses a route string. High-speed packets are not broadcast.
- For USB 2.0, remember the tree and 127.

### Chapter: Three layers

```diagram
caption: 主机和设备各三层，只有最底下真的在线上
caption_en: Host and device each have three layers. Only the bottom one is on the wire.
mermaid: |
  flowchart TB
  App["Client software"]:::host
  Fn["Function"]:::device
  Sys["USB system software"]:::os
  Log["USB logical device"]:::device
  Hc["Host controller"]:::hw
  Bus["Bus interface"]:::hw
  App --> Fn
  Sys --> Log
  Hc --> Bus
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- Host and device each have three layers, lined up.
- Only the bottom layer is actually on the wire.
- The upper two are peers in logic, not extra cables.
- The top is the function layer.
- On the host, that is the class driver and the application.
- On the device, that is an interface and its endpoints.
- The middle is the device layer.
- The host enumerates, sends standard requests, and sets address and configuration.
- The device side is endpoint zero, descriptors, and the default pipe.
- The bottom is the bus interface.
- On the host, that is the host controller and the root hub.
- On the device, that is the serial interface engine and the transceiver.
- The engine handles NRZI, bit stuffing, sync, end of packet, CRC, address, and PID.
- Firmware usually sees data only after the checks pass.
- Clock and bit-stuffing faults often leave an empty firmware log.

### Chapter: Endpoints, pipes, and power

- An endpoint number is 4 bits, 0 to 15, plus a direction.
- Every device has endpoint zero. It is bidirectional and uses control.
- Endpoint zero is a message pipe. The format is fixed.
- After reset the device uses default address 0. That is the default state.
- In USB 2.0 a unit load is 100 milliamps.
- After configuration, the high-power cap is 500 milliamps.
- About 3 milliseconds of idle, and the device should be ready to suspend.
- Do not glue those power numbers to a speed name.
- USB 3 changes the unit load to 150 milliamps, and 900 after configuration.
- The lesson calls that 4.5 watts, still in the 5 volt world.
- BC 1.2 lets a device draw more. The lesson states a charge up to 1.5 amps.
- Type-C advertises current with resistors. One common step is 5 volts at 3 amps, 15 watts.
- USB PD negotiates on CC. In the 2.0 and 3.0 era that reached 100 watts.
- PD 3.1 extended power range is written as 240 watts, 48 volts times 5 amps.
- 480 megabits per second is a data rate.
- 100 watts or 240 watts is a different negotiation.
- A cable marked 240 watts is not automatically USB4.

### Chapter: A keyboard on the map

- The host resets the port. The device returns to address 0.
- Address 0 is not reserved for your keyboard. It is the temporary door for every new device.
- The host reads the device descriptor on endpoint zero.
- Then it assigns an address from 1 to 127.

### Recap

- The host speaks first.
- USB 2.0 on the wire is not 8b/10b.
- One host, at most 127 addresses, and a limit on tiers.
- Endpoint zero is the default control pipe.

### Next

- Next episode is the four wires, the pull-up that announces speed, and NRZI.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Host polls. The device does not start a transfer | Knowledge-tree overview | Remote wake is the later exception | 知识树 |
| Low speed about 1.5, full speed about 12, high speed 480 | Knowledge-tree version chapter | 8b/10b is not the USB 2.0 encoding | 知识树 |
| USB 3.0 line rate 5 Gbit/s, payload near 4 | Knowledge-tree rate table | Spoken as the lesson's figure, not a new section number | 知识树 |
| Hub class hex 09, 127 addresses, 7 tiers, 5 external hubs | Knowledge-tree architecture | Same limits as the hub episode | 知识树 |
| USB 2.0 unit load 100 mA, configured cap 500 mA | Knowledge-tree power notes | USB 3 uses 150 and 900 | 知识树 |
| PD 3.1 extended range written as 240 W, 48 V times 5 A | Knowledge-tree interface chapter | Do not treat 240 W as a data-rate claim | 知识树 |

## Show notes

- [Overview and versions](../../../../10-树干-USB核心/01-概述与版本演进.md)
- [Architecture and layers](../../../../10-树干-USB核心/02-体系架构与分层模型.md)
- [Connector shapes](../../../../30-枝干-接口与供电/01-接口形态演进.md)
- [Version cheat sheet](../../../../40-枝干-高速演进/03-各版本对比速查.md)
