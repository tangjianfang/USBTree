---
id: 03-report-id
module: cls-hid
title: Episode 3. Report items and report ID
cover: Items
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md
---
# Episode 3. Report items and report ID

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- A report descriptor is not another device descriptor.
- It is a stream of short items.

### You will learn

- Global items stick. Local items cover one step.
- Report ID 0 means there is no id.
- If one report uses an id, every report on that interface does.

### Chapter: Three kinds of item

- A global item remembers the page, the report size, and the report count.
- Later items inherit those values.
- A local item, such as a usage, covers only the next step.
- A main item is what actually lands in input, output, or feature.

### Chapter: An id is for the whole interface

```diagram
caption: 用了报告号，每一份报告都要带号
caption_en: If any report has an ID, every report on that interface has one.
mermaid: |
  flowchart TB
  None["ID 0 means none"]:::note
  Q1(["Any report uses an ID?"]):::decision
  All["Every report has an ID"]:::state
  Boot["Boot report has no ID byte"]:::device
  None --> Q1
  Q1 -->|"yes"| All
  Boot -.-> None
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Report id 0 means this interface does not use ids.
- The data then has no id byte in front.
- If any report uses a non-zero id, every report on that interface needs one.
- A boot-protocol report does not carry that byte.
- Even if the descriptor uses ids, the boot format does not.

### Recap

- Global items remain. Local items cover one step.
- Use an id, and every report on the interface has one.
- The boot report does not add an id byte.

### Next

- Next is usage pages, and the three kinds of collection.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Items are main, global, and local | Knowledge-tree report descriptor | Global items inherit forward | 知识树 |
| Report ID 0 means no id | Knowledge-tree report descriptor | No id byte in front of the data | 知识树 |
| If one report has an id, all of them do | Knowledge-tree report descriptor | Same interface | 知识树 |
| A boot report has no report-id byte | Knowledge-tree keyboard chapter | The boot format is fixed | 知识树 |
| Input, output, and feature are main items | Knowledge-tree report descriptor | Same three paths as episode 1 | 知识树 |

## Show notes

- [Report descriptor items](../../../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)
