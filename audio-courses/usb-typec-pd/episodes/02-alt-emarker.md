---
id: 02-alt-emarker
module: pwr-typec
title: 第02集 交替模式和 E-marker
cover: 交替模式
sources:
  - 30-枝干-接口与供电/05-AlternateMode与E-marker.md
---

# 第02集 交替模式和 E-marker

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- CC 只回答方向和电流档。
- 显示或更高功率，要另外谈。

### 你将学到

- 交替模式承载的是别的协议。
- 它建立在 PD 之后，不是插上就有。
- 更高电流的线，课文要求有电子标记。

### 章节：模式不是第二根 USB

```diagram
caption: 交替模式要先有 PD 契约，标记线才谈更高电流
caption_en: Alternate mode starts after a PD contract. A marked cable is required for the higher current.
mermaid: |
  flowchart TB
  Pd["PD contract"]:::state
  Alt["Alternate mode"]:::host
  Mark["E-marker"]:::hw
  Fall["No marker, lower current"]:::note
  Pd --> Alt
  Pd --> Mark
  Mark -.-> Fall
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- 交替模式让同一只插头跑别的协议。
- 比如显示。
- 它不是又发现了一台 USB 设备。
- 课文的顺序是：先有 PD，再进模式。
- 没有这一步，不要在枚举日志里找它。

### 章节：电子标记

- 课文写：超过 60 瓦，或要 5 安，线里要有标记。
- 没有标记，源端退回 3 安。
- 这一条课文没有给出规范表号。
- 所以把它当成知识树里的规则，不编章节。
- 标记芯片靠 VCONN 供电。
- VCONN 和 VBUS 不是同一路。

### 回顾

- 交替模式在 PD 之后。
- 高功率线要有标记，否则课文说退回 3 安。
- 这条没有规范表号，不要替它编一个。

### 下集预告

- 下一集离开 Type-C，看旧的 BC 1.2 充电口。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 交替模式在 PD 协商之后 | 知识树《Alternate Mode》 | 不是插上就出现的第二台设备 | 知识树 |
| E-marker 用于更高功率的线 | 知识树《E-marker》 | 课文写超过 60 W 或 5 A 需要标记 | 知识树 |
| 无标记时源端退回 3 A | 同上 | 课文没有给出规范表号，口播不编章节 | 知识树 |
| VCONN 给标记芯片供电 | 知识树《E-marker》 | 与 VBUS 不是同一路 | 知识树 |
| 这一集不念专有快充分压 | 本专辑范围 | 苹果分压和 QC 时序不在口播 | 知识树 |

## 节目备注

- [交替模式与 E-marker](../../../30-枝干-接口与供电/05-AlternateMode与E-marker.md)
