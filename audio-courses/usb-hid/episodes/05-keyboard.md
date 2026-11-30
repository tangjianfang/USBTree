---
id: 05-keyboard
module: cls-hid-adv
title: 第05集 Boot 键盘的八个字节
cover: 启动键盘
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md
shownotes_only:
  - tech-doc/02-hid-class-hogp.md
---

# 第05集 Boot 键盘的八个字节

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 从这一集起，看具体的启动报告。
- 先把键盘的 8 个字节记住。

### 你将学到

- 启动键盘的输入报告固定 8 字节。
- 第 0 字节是修饰键。
- 这 8 字节里没有报告号。

### 章节：八个字节

```diagram
caption: 启动键盘的输入报告固定 8 字节，不含报告号
caption_en: A boot keyboard input report is 8 bytes and has no report ID byte.
mermaid: |
  flowchart TB
  M["Byte 0 modifiers"]:::device
  R["Byte 1 reserved"]:::note
  K["Bytes 2 to 7 key codes"]:::state
  M --> R --> K
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- 子类是 1，协议是 1，这才是启动键盘。
- 启动协议下，输入报告固定 8 字节。
- 它不跟着报告描述符变长。
- 第 0 字节是 8 个修饰键的位图。
- 第 1 字节保留。
- 第 2 到第 7 字节，是最多 6 个键码。
- 这 8 字节前面，不加报告号。

### 章节：和全键无冲分开

- 6 个键码满了，再按就会冲突。
- 全键无冲要用别的报告格式。
- 常见做法是位图，或者多个报告号。
- 那已经不是启动协议的这 8 字节。
- 知识库里有一份启动键盘描述符，长度 63 字节。
- 十六进制是 3F。口播只记这个长度，不念整份。

### 回顾

- 启动键盘：8 字节，修饰键在最前。
- 没有报告号字节。
- 全键无冲是另一份报告。

### 下集预告

- 下一集是启动鼠标，和消费类按键。
- 整份描述符放在节目备注，不在口播里逐字节念。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| Boot 键盘 SubClass 1，Protocol 1 | HID 1.11 §4.2、§4.3 | 与第一集同一组接口字段 | 已核对 |
| Boot 键盘输入报告固定 8 字节 | 知识树《键盘详解》 | 与报告描述符无关 | 知识树 |
| Boot 报告不含 Report ID | 知识树《键盘详解》 | 即使描述符使用了 Report ID | 知识树 |
| 第 0 字节为修饰键位图 | 知识树《键盘详解》 | 第 1 字节保留，其后最多 6 键 | 知识树 |
| 课文中的 Boot 键盘描述符长 63 字节 | 知识树《键盘详解》，0x3F | 口播只记长度，不念描述符正文 | 知识树 |

## 节目备注

- [键盘详解](../../../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md)
- [HID 类与 HOGP 摘记](../../../tech-doc/02-hid-class-hogp.md)

HOGP 那一页只作对照。这一集不念蓝牙服务的 UUID。
