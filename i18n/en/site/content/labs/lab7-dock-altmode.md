---
title: Lab7 · USB-C / USB4 Dock
description: "An outline-level experiment: it splits a dock into six blocks — the PD controller, the display subsystem, the USB3 hub, attached devices, Billboard, and the power tree — and gives a starting point for selection, a direction for debug, and a topology-style production test."
level: 4
---

:::caution[Implementation depth: outline (an architecture map)]
Directory [labs/lab7-dock-altmode](labtree:labs/lab7-dock-altmode) · usb-labs @ `c990292`. The experiment says so itself: a commercial dock involves USB4/Thunderbolt controller licensing, full-stack certification, DP bandwidth debug, and a multi-PC compatibility matrix, which is engineering work of person-months to person-years, so **it gives only an architecture map, a starting point for selection, and a direction for debug, and it does not provide firmware**.
:::

## What it demonstrates

In one sentence: **a dock = a PD controller (the negotiator) + display/data distribution chips (the ones that do the work) + Billboard (the interpreter) + a pile of standard USB devices hanging under a hub**. Understanding it strings Type-C, PD, Alt Mode, USB4 tunnels, and the hub onto one line.

## Architecture

```mermaid
flowchart TB
  host["PC / phone<br/>full-featured Type-C"] -- "USB4 / USB3.2 Gen2 cable<br/>≥5A needs an E-marker" --> pd
  subgraph dock["Dock"]
    pd["① PD controller<br/>CC · PD 3.1 SPR/EPR · SOP′ reads the E-marker · VDM"]
    disp["② Display subsystem<br/>A: DP Alt Mode straight out + MST<br/>B: USB4 controller tunnels DP"]
    hub["③ USB3 hub<br/>downstream USB-A / USB-C"]
    dev["④ Ethernet · card reader · audio<br/>GbE/2.5GbE · UASP · UAC"]
    bb["⑤ Billboard device<br/>tells the system why when Alt Mode fails"]
    pwr["⑥ Power tree<br/>PD pass-through to the host + its own multi-rail DC-DC"]
  end
  pd -- "Enter Mode (VDM)" --> disp
  pd --> pwr
  host --> hub --> dev
  hub --> bb
```

## Knowledge map

| Layer | Contents | Matching concept |
|---|---|---|
| Connector / cable | Full-featured Type-C, E-marker, mating life | [Alt Mode and E-marker](page:30-枝干-接口与供电/05-AlternateMode与E-marker.md) |
| PD / CC | PD 3.1 SPR/EPR, Source/Sink, SOP′/SOP″, VDM | [USB PD protocol](page:30-枝干-接口与供电/04-USBPD协议.md) · [PD in depth](page:30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md) |
| Alt Mode / display | DP Alt Mode enter/exit, lane assignment, SST/MST, DSC | [Alt Mode and E-marker](page:30-枝干-接口与供电/05-AlternateMode与E-marker.md) |
| USB4 / tunnels | Router, adapter layer, USB3/DP tunnels, connection manager | [USB4 and Thunderbolt integration](page:40-枝干-高速演进/02-USB4与雷电整合.md) · [USB4 routing and tunnels](page:40-枝干-高速演进/05-USB4深入-路由隧道与配置.md) |
| USB devices | Hub, Ethernet, card reader, Billboard enumeration | [Hubs and connection management](page:10-树干-USB核心/09-集线器与连接管理.md) · [long-tail device classes (including Billboard)](page:20-枝干-设备类协议/其他设备类/09-长尾设备类-AV-Billboard-Healthcare-I3C.md) |

## Production test and capture

[host/autotest.yaml](labsrc:labs/lab7-dock-altmode/host/autotest.yaml): topology check (downstream high-speed ports ≥ 2) → hub-port plug/unplug cycle 5 times (expected ID `2341`, pass rate 100%). A topology example is in [capture/Dock enumeration topology.md](labsrc:labs/lab7-dock-altmode/capture/Dock%20枚举拓扑.md); production experience (compatibility matrix, DP bandwidth, heat) is in [experience.md](labsrc:labs/lab7-dock-altmode/experience.md).
