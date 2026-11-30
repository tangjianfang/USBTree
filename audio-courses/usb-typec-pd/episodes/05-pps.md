---
id: 05-pps
module: pwr-pd
title: 第05集 PD 定时器，含 PPS
cover: PPS定时
sources:
  - 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
  - 90-附录/03-时序参数全表.md
shownotes_only:
  - tech-doc/03-usb-pd-messages-timers.md
---

# 第05集 PD 定时器，含 PPS

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 上一集的契约谈完，电压就定了。
- PPS 不一样。它要不停地续约。

### 你将学到

- 用电方要在时限内重发请求。
- 供电方另有一个更长的超时。
- 这两个数都在表 7.10。

### 章节：两个钟

```diagram
caption: PPS 要在时限内不断重发请求，超时就退出
caption_en: PPS stays up only while requests keep arriving inside the timeout.
mermaid: |
  flowchart TB
  Req["Request again"]:::device
  Win["Inside tPPSRequest"]:::state
  Tout["tPPSTimeout elapsed"]:::error
  Exit["Leave PPS"]:::note
  Req --> Win
  Win --> Req
  Tout --> Exit
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- tPPSRequest 是用电方的钟。
- 最大 10 秒，之内要再发一次请求。
- tPPSTimeout 是供电方的钟。
- 最小 12 秒，典型 13.5 秒，最大 15 秒。
- 超时还没有新请求，就退出 PPS。
- 出处是 PD R3.3 表 7.10。
- 不要用 tSenderResponse 代替它们。

### 章节：表上还有别的行

- 源端重发能力，也有 100 到 200 毫秒一档。
- 那是 tTypeCSendSourceCap，不是 PPS。
- 名字像，窗口完全不同。
- 听到秒级，先问是不是 PPS。

### 回顾

- 请求最晚 10 秒再发一次。
- 供电方 12 到 15 秒还没听到，就退出。
- 应答毫秒，不是这只钟。

### 下集预告

- Type-C 和 PD 这一张到这里。
- 超速链路在另一张专题。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| tPPSRequest 最大 10 s | PD R3.3 Table 7.10 | Sink 重发 Request 的上限 | 已核对 |
| tPPSTimeout 最小 12.0 s | PD R3.3 Table 7.10 | 典型 13.5 s，最大 15.0 s | 已核对 |
| 超时未收到 Request 则退出 PPS | 同上，知识树状态机 | 不要改用 tSenderResponse | 已核对 |
| tTypeCSendSourceCap 100–200 ms | 知识树消息全表 | 重发 Source_Cap，不是 PPS | 已核对 |
| tSenderResponse 不作为 PPS 窗口 | PD R3.3 与时序附录 | 口播明确分开 | 已核对 |

## 节目备注

- [状态机与消息全表](../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [时序参数全表](../../../90-附录/03-时序参数全表.md)
- [PD 消息与定时器摘记](../../../tech-doc/03-usb-pd-messages-timers.md)
