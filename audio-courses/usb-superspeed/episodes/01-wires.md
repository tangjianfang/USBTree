---
id: 01-wires
module: hs-usb3
title: 第01集 超速的线和编码
cover: 超速线
sources:
  - 40-枝干-高速演进/01-USB3x与SuperSpeed.md
---

# 第01集 超速的线和编码

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 专辑叫 USB 3.x 与 LTSSM，一共三集。
- 这一集只讲多出来的线，和两种编码。

### 你将学到

- 超速是另两对线，不是把 D 正 D 负加速。
- 5 吉比特用 8b/10b。
- 10 吉比特用 128b/132b。

### 章节：线还在，又加了两对

```diagram
caption: 超速多了两对单向线，USB 2.0 那一对还在
caption_en: SuperSpeed adds two unidirectional pairs. The USB 2.0 pair stays.
mermaid: |
  flowchart TB
  Dp["D+ and D-"]:::hw
  Tx["SSTX"]:::host
  Rx["SSRX"]:::device
  Link["SuperSpeed link"]:::state
  Dp --> Link
  Tx --> Link
  Rx --> Link
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- USB 2.0 的 D 正和 D 负还在。
- 超速另加 SSTX 和 SSRX。
- 它们是单向的，一发一收。
- 所以链路是全双工。
- 拔掉超速对，设备还可以掉回 2.0。

### 章节：速率和编码

- 第一代线路速率 5 吉比特每秒。
- 编码是 8b/10b。
- 课文写有效大约 4 吉比特每秒。
- 第二代线路速率 10 吉比特每秒。
- 编码换成 128b/132b。
- 双路 10 吉比特，是 20。只在 Type-C 上。
- 包装上的 3.2，可能是这三档里的一档。
- 还是那句：看速率，别只看版本号。

### 回顾

- 旧的一对还在，新的两对单向。
- 5 配 8b/10b，10 配 128b/132b。
- 20 是两路，而且要 Type-C。

### 下集预告

- 下一集讲链路怎么确认一个包，出错怎么重发。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 超速增加 SSTX 与 SSRX，D+ D− 仍在 | 知识树《USB 3.x》，USB 3.2 物理层的讲法 | 两对单向，全双工 | 知识树 |
| Gen1 5 Gbps，8b/10b | 知识树《USB 3.x》速率表 | 课文写有效约 4 Gbps | 知识树 |
| Gen2 10 Gbps，128b/132b | 同上 | 开销低于 8b/10b | 知识树 |
| Gen2x2 为 2 路 10 Gbps | 同上 | 仅 Type-C | 知识树 |
| 这一集不念 USB4 的隧道速率 | 本专辑范围 | USB4 不在 hs-usb3 这一模块 | 知识树 |

## 节目备注

- [USB 3.x 与 SuperSpeed](../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
