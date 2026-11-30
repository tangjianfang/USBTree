---
id: 03-report-id
module: cls-hid
title: 第03集 报告项和 Report ID
cover: 报告项
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md
---

# 第03集 报告项和 Report ID

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 报告描述符不是又一张设备描述符。
- 它是一串短项，告诉主机每个字节是什么。

### 你将学到

- 主项、全局项、局部项，各管一件事。
- Report ID 为 0，表示没有编号。
- 只要一份报告用了编号，其余都要有。

### 章节：三项各管一段

- 全局项记住页、报告大小、报告数量。
- 后面的项会继承这些值。
- 局部项只管眼前这一笔，比如用途。
- 主项才真正放进输入、输出或特性。
- 解析的时候，按这个顺序往下收。
- 不要把用途页写进每一个主项里再念一遍。

### 章节：编号是全家的事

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

- 报告号 0，表示这个接口不用编号。
- 数据里也就没有那一个字节。
- 只要有一份报告用了非 0 的号。
- 同一接口上的每一份报告都要有号。
- 启动协议的报告本身不带这个字节。
- 即使描述符里用了编号，启动格式也不带。

### 回顾

- 全局项会留下来，局部项只管一笔。
- 用了报告号，就不能只给其中一份。
- 启动报告不在数据前再加一字节编号。

### 下集预告

- 下一集讲用途页，和三种集合。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 报告由主项、全局项、局部项组成 | 知识树《报告描述符与 Item》 | 全局项向后继承 | 知识树 |
| Report ID 0 表示没有编号 | 知识树《报告描述符》 | 数据前不加 ID 字节 | 知识树 |
| 一份报告用了 ID，全部都要有 | 知识树《报告描述符》 | 同一接口上的每一份报告 | 知识树 |
| Boot 报告不含 Report ID 字节 | 知识树《键盘详解》 | 启动格式由规范固定 | 知识树 |
| Input、Output、Feature 由主项落地 | 知识树《报告描述符》 | 与上一集的三条路对应 | 知识树 |

## 节目备注

- [报告描述符与 Item](../../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)
