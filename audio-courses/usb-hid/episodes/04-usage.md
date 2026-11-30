---
id: 04-usage
module: cls-hid
title: 第04集 Usage 和集合
cover: 用途页
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md
---

# 第04集 Usage 和集合

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 字节怎么分组，上一集讲过。
- 这一集讲这些字节在语义上是什么。

### 你将学到

- 用途是页，加上页里的编号。
- 集合把一组用途圈成一个功能。
- 多个顶层集合，就要用报告号分开。

### 章节：页加编号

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

- 一个用途不是一个孤立的小数。
- 知识库按 32 位来讲：高半是页，低半是号。
- 键盘页和灯页，号可以一样，页不一样。
- 所以不能只拿一个字节去对名字。
- 先问它在哪一页。

### 章节：三种集合

- 应用集合是一个功能的外框。
- 键盘是一个，鼠标是另一个。
- 物理集合表示它们长在同一块硬件上。
- 逻辑集合只是描述符里的分组。
- 一台设备可以有多个顶层应用集合。
- 报告之间用报告号区分。
- 这和上一集的规矩是同一条。

### 回顾

- 先有页，再有页里的号。
- 应用集合圈功能，物理集合圈硬件。
- 多个顶层集合靠报告号分开。

### 下集预告

- 下一集把启动键盘的 8 个字节按位走完。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| Usage 是 32 位的页加编号 | 知识树《Usage 体系》，HID 1.11 §5.5 的讲法 | 课文按页加标识来教，不另编表号 | 知识树 |
| 应用集合圈一个功能 | 知识树《Usage 与集合》 | 键盘、鼠标各是一个顶层集合 | 知识树 |
| 物理集合表示同一块硬件 | 同上 | 和逻辑集合不是一回事 | 知识树 |
| 多个顶层集合用 Report ID 区分 | 知识树《Usage 与集合》 | 指回报告号那一集 | 知识树 |
| 同一编号在不同页不是同一个键 | 同上 | 灯页和键盘页要分开看 | 知识树 |

## 节目备注

- [Usage 与集合](../../../20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md)
