---
id: 04-usage
module: cls-hid
title: Episode 4. Usages and collections
cover: Usages
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md
---
# Episode 4. Usages and collections

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- Last episode grouped the bytes.
- This one says what those bytes mean.

### You will learn

- A usage is a page plus an id on that page.
- A collection wraps usages into one function.
- Several top-level collections need report ids.

### Chapter: Page plus id

```diagram
caption: 用途是页加编号，顶层集合把功能圈起来
caption_en: A usage is a page plus an ID. A top-level collection wraps one function.
mermaid: |
  flowchart TB
  Page["Usage page"]:::note
  Id["Usage ID"]:::note
  Use["Usage"]:::state
  App["Application collection"]:::device
  Phy["Physical collection"]:::hw
  Page --> Use
  Id --> Use
  Use --> App
  App --> Phy
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- A usage is not a lone small number.
- The lesson teaches it as 32 bits: page in the high half, id in the low half.
- The keyboard page and the LED page can reuse an id. The page makes them different.
- Do not name a control from the id alone.

### Chapter: Three collections

- An application collection is the frame of one function.
- A keyboard is one. A mouse is another.
- A physical collection means they share one piece of hardware.
- A logical collection is only a group inside the descriptor.
- One device may have several top-level application collections.
- Report ids separate those reports. That is the same rule as last episode.

### Recap

- Page first, then the id on that page.
- Application collections wrap functions. Physical collections wrap hardware.
- Several top-level collections use report ids.

### Next

- Next episode walks the eight bytes of a boot keyboard.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| A usage is a page plus an id | Knowledge-tree usage chapter | Taught as 32 bits. No extra table number is invented | 知识树 |
| An application collection wraps one function | Knowledge-tree collections | Keyboard and mouse are separate top-level collections | 知识树 |
| A physical collection is one piece of hardware | Knowledge-tree collections | Not the same as a logical collection | 知识树 |
| Several top-level collections use report ids | Knowledge-tree collections | Same rule as the report-id episode | 知识树 |
| The same id on two pages is not the same control | Knowledge-tree usage chapter | LED page and keyboard page stay apart | 知识树 |

## Show notes

- [Usages and collections](../../../../20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md)
