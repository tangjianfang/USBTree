---
id: 04-contract
module: pwr-pd
title: 第04集 PD：契约是怎么谈成的
cover: 供电契约
sources:
  - 30-枝干-接口与供电/04-USBPD协议.md
  - 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
shownotes_only:
  - tech-doc/03-usb-pd-messages-timers.md
---

# 第04集 PD：契约是怎么谈成的

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- BC 1.2 只分辨口的种类。
- PD 才谈电压和电流。这一集讲契约的顺序。

### 你将学到

- 先有能力列表，再有请求。
- 接受以后还要等电源准备好。
- PPS 的保活不是这条消息的应答时限。

### 章节：四步

```diagram
caption: 供电方先给能力，用电方回请求，两边才算订约
caption_en: The source offers capabilities. The sink requests one. That is the contract.
mermaid: |
  flowchart TB
  Src["Source_Capabilities"]:::host
  Req["Request"]:::device
  Acc["Accept"]:::state
  Ps["PS_RDY"]:::hw
  Src --> Req --> Acc --> Ps
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- 供电方先发出自己能给的档。
- 用电方选一档，发请求。
- 供电方接受，或者拒绝。
- 电源真正好了，再发 PS_RDY。
- 在 PS_RDY 之前，不要当成新电压已经加上。
- SPR 换档的时间，课文给出最大 550 毫秒。
- EPR 那一档更长，最大 1020 毫秒。
- 图上如果只写 550，那是 SPR，不是全部。

### 章节：别拿错定时器

- 有一个 tSenderResponse。
- 它是消息应答，毫秒级。
- 它不是 PPS 的保活窗口。
- 保活留到下一集。

### 回顾

- 能力，请求，接受，然后 PS_RDY。
- 550 毫秒是 SPR 的上限。
- 应答时限不是 PPS 的寿命。

### 下集预告

- 下一集把 PPS 的两个定时器分开念。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 契约顺序：能力、请求、接受、PS_RDY | 知识树《USB PD》 | PS_RDY 之前电压还没切换完成 | 知识树 |
| tPSTransition SPR 最大 550 ms | PD 时序，知识树状态机一节 | 450、500、550。图上的 550 只指 SPR | 已核对 |
| EPR 的 tPSTransition 最大 1020 ms | 同上 | 830、925、1020 | 已核对 |
| tSenderResponse 不是 PPS 保活 | PD R3.3 与课文对照 | 27 到 50 毫秒量级的应答，口播不把它当成 PPS | 已核对 |
| 这一集不念 tErrorRecovery 的通行值 | 课文标过表内错位 | 口播不念 | 待核实 |

## 节目备注

- [USB PD 协议](../../../30-枝干-接口与供电/04-USBPD协议.md)
- [状态机与消息全表](../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [PD 消息与定时器摘记](../../../tech-doc/03-usb-pd-messages-timers.md)
