---
id: 02-packets
module: hs-usb3
title: 第02集 包、信用和重放
cover: 链路包
sources:
  - 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
  - 40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md
---

# 第02集 包、信用和重放

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 线有了，包怎么被确认？
- 这一集讲链路的确认和重发，不背整张包格式。

### 你将学到

- 收到包要回确认。
- 出错就请求重发。
- 信用用来限制还没确认的包。

### 章节：确认和重发

```diagram
caption: 链路先确认包，出错再请求重发
caption_en: The link acknowledges a packet, or asks for it again.
mermaid: |
  flowchart TB
  Hp["Header packet"]:::host
  Good["LGOOD"]:::state
  Bad["LBAD"]:::error
  Retry["Replay"]:::device
  Hp --> Good
  Hp --> Bad
  Bad --> Retry
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- 链路命令里，LGOOD 表示收好了。
- LBAD 表示这一份不对，请重发。
- 重发的是链路层的包，不是 2.0 那种三包事务。
- 课文对超速和超速加，都写了这两条命令。
- 序号能数到几，两代不一样。
- 口播不把宽度念成一个数。

### 章节：信用

- 发送方不能无限往前冲。
- 对方用信用告诉你，缓冲还够不够。
- 信用用完，就停，等对方还。
- 这和 2.0 的 NAK 不是同一个机制。
- 2.0 是事务握手。这里是链路缓冲。

### 回顾

- LGOOD 确认，LBAD 要求重发。
- 重发单位是链路包。
- 信用管的是还没被收走的缓冲。

### 下集预告

- 下一集把链路状态从握手走到 U0，再看到睡眠。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| LGOOD 确认，LBAD 要求重发 | 知识树《包格式与定时器》 | 超速与超速加都有，序号宽度不同 | 知识树 |
| 重发单位是 Header Packet | 同上 | 不是 USB 2.0 的三包事务 | 知识树 |
| 信用限制未确认的包 | 知识树《USB 3.x》 | 与 NAK 不是同一层 | 知识树 |
| 序号宽度两代不同 | 知识树《包格式与定时器》 | 口播不把宽度说成单一数字 | 知识树 |
| 表 7-12 后部若干毫秒行 | 时序附录的解析说明 | 口播不念。PDF 抽取有过错位 | 待核实 |

## 节目备注

- [包格式与 LTSSM](../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [规范级包格式与定时器](../../../40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md)
