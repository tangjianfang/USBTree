---
id: 03-ltssm
module: hs-usb3
title: 第03集 LTSSM：从 Polling 到 U0
cover: 状态机
sources:
  - 40-枝干-高速演进/01-USB3x与SuperSpeed.md
  - 40-枝干-高速演进/04-USB3x包格式与LTSSM.md
  - 90-附录/03-时序参数全表.md
---

# 第03集 LTSSM：从 Polling 到 U0

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 包能确认之后，链路自己还有状态。
- 这一集从握手讲到 U0，再讲三种睡眠。

### 你将学到

- 先用低频脉冲，不靠高速时钟。
- U0 才是正常传数据的状态。
- U1、U2、U3 是越来越深的睡眠。

### 章节：先握手

```diagram
caption: 先用低频脉冲握手，再进 U0，睡眠靠 U1 到 U3
caption_en: Low-frequency pulses handshake first. U0 is the link. U1 to U3 are the sleep states.
mermaid: |
  flowchart TB
  Lfps["Polling.LFPS"]:::hw
  U0["U0"]:::state
  U1["U1"]:::note
  U2["U2"]:::note
  U3["U3 suspend"]:::device
  Lfps --> U0
  U0 --> U1
  U0 --> U2
  U0 --> U3
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Polling.LFPS 是一串低频脉冲。
- 双方还不必锁定高速时钟。
- 脉冲宽度 tBurst，0.6 到 1.4 微秒。
- 重复周期 tRepeat，6 到 14 微秒。
- 出处是表 6-30。
- 握手之后才训练，再进入 U0。

### 章节：四个 U

- U0 是链路在工作。
- U1 睡得浅，唤醒快。
- U2 睡得更深。
- U3 是挂起，对应设备级的睡眠。
- 从这些状态回来，仍靠 LFPS。
- 有两个旧名字，规范文本里对不上。
- 那两个超时，口播不念。

### 回顾

- 先 LFPS，再 U0。
- 脉冲 0.6 到 1.4 微秒，周期 6 到 14 微秒。
- U3 才是挂起。

### 下集预告

- 超速这一张到这里。
- USB4 的隧道不在这三集里。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| Polling.LFPS tBurst 0.6–1.4 µs | USB 3.2 表 6-30，时序附录 | 典型 1.0 µs | 已核对 |
| Polling.LFPS tRepeat 6–14 µs | USB 3.2 表 6-30 | 典型 10 µs | 已核对 |
| U0 为工作态，U1 U2 U3 为睡眠 | 知识树《USB 3.x》 | U3 对应设备级挂起 | 知识树 |
| 退出睡眠仍使用 LFPS | 同上 | 不依赖先锁住的高速时钟 | 知识树 |
| tNoCommonMode 与 tNoRxTermination | 时序附录注明规范文本未检索到这两个名字 | 口播不念 | 待核实 |

## 节目备注

- [USB 3.x 与 SuperSpeed](../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
- [包格式与 LTSSM](../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [时序参数全表](../../../90-附录/03-时序参数全表.md)
