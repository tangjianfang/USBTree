---
id: 02-hub-split
module: core-hub-power
title: Episode 2. Split transactions
cover: Splits
sources:
  - 10-树干-USB核心/09-集线器与连接管理.md
---
# Episode 2. Split transactions

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- A high-speed hub contains a translator.
- This episode is why, and how the host uses it.

### You will learn

- A slow device must not hold the 480 megabit bus.
- A split has a start and a complete.
- One translator, or one per port, changes who waits.
- SuperSpeed does not use this path.

### Chapter: The problem

- The upstream port of a high-speed hub runs at high speed.
- A downstream port may hold a full-speed keyboard, or a low-speed mouse.
- If that device holds the upstream bus, every high-speed device waits.
- The translator turns the high-speed description into a real slow transaction.
- The slow work happens on the small bus below the hub.
- The high-speed bus is used only to start, and to collect the result.

### Chapter: Two beats

```diagram
caption: 分裂事务分开始和完成两拍，慢设备不占住高速总线
caption_en: A split has a start and a complete, so a slow device does not hold the high-speed bus.
mermaid: |
  flowchart TB
  H["Host"]:::host
  Ss["Start split"]:::state
  Tt["Translator"]:::hw
  Cs["Complete split"]:::host
  H --> Ss --> Tt --> Cs
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- The first beat is the start split. The host hands the description to the translator.
- The translator runs the real transaction on the full-speed or low-speed side.
- The second beat is the complete split. The host comes back for the result.
- The lesson draws start, then run, then collect.
- The host budgets the slow device into microframes.
- The translator also keeps a full-speed frame. The two schedules are not one table.

### Chapter: One translator, or one per port

- A single translator is shared by every downstream port.
- One busy slow device makes the other slow ports queue.
- A multi translator gives each port its own.
- A keyboard on one port then cannot stall a disk on another.
- The lesson says a multi translator sets bDeviceProtocol to 2.
- That is a lesson field. This episode invents no spec table number.

### Chapter: Why 3.x does not use it

- A USB 3.x hub is two halves.
- The SuperSpeed half routes a packet. It does not broadcast to every port.
- Full speed and low speed stay on the USB 2.0 half, and the translator stays there.
- Splits did not vanish. They no longer cover the SuperSpeed domain.

### Recap

- A split keeps a slow device off the high-speed bus.
- The host starts it, then comes back.
- Multi means per port. Single means shared.
- SuperSpeed routes. It does not split.

### Next

- Next is power: how long idle means suspend, and what remote wake must be granted.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| A split is start, then complete | Knowledge-tree hub chapter | The slow transaction runs below the hub | 知识树 |
| A single translator is shared | Knowledge-tree hub chapter | One slow device queues the other ports | 知识树 |
| Multi translator sets bDeviceProtocol to 2 | Knowledge-tree hub chapter | Lesson field. No invented table number | 知识树 |
| USB 3.x routes SuperSpeed packets | Knowledge-tree hub chapter | The translator remains on the USB 2.0 half | 知识树 |
| High speed is nominally 480 megabits per second | Knowledge-tree version chapter | The bus the slow device must not hold | 知识树 |

## Show notes

- [Hubs](../../../../10-树干-USB核心/09-集线器与连接管理.md)
