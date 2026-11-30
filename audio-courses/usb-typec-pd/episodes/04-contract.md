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

> 口播只念「## 口播」。核对表和节目备注给文稿、字幕平台和网页播放器，不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 数字以节目备注里的规范核对表为准。
- 专辑叫 Type-C 与 USB PD。这一集是第四集。
- 上一集的充电口最高只是 5 伏上的电流。
- PD 在 CC 上谈电压和电流。谈成之前，宿仍停在 Type-C 的 5 伏默认档。

### 你将学到

- 比特率名义 300 kbps，允许 270 到 330。
- 前导是 64 位交替的 0 和 1，不做 4b5b。
- 16 位头：扩展位、数据对象个数、消息序号、功率角色、规范版本、数据角色、消息类型。
- GoodCRC 把序号抄成刚收到的那条。没有 GoodCRC，对端会重发。
- 第一份功率对象必须是 5 伏固定档。固定档的电流单位是 10 毫安。
- 显式契约在 PS_RDY 之后才成立。标准功率范围最高 100 瓦，
- 扩展是 240 瓦。

### 章节：CC 上的比特，不是 USB 的包

```diagram
caption: 每一条消息都要等 GoodCRC。功率切换要等 PS_RDY
caption_en: Every message waits for GoodCRC. The new supply is not explicit until PS_RDY.
mermaid: |
  flowchart TB
  Cap["Source_Capabilities"]:::host
  Req["Request"]:::device
  Acc["Accept"]:::state
  Rdy["PS_RDY"]:::hw
  Cap --> Req --> Acc --> Rdy
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- PD 用 BMC，跑在 CC 上，半双工。
- 表里的比特率 fBitRate：最小 270，名义 300，最大 330，
- 单位是 kbps。
- 前导是 64 位，0 和 1 交替，从 0 开始。第 5 章写明前导不做 4b5b。
- 前导之后才是 4b5b 的符号，用来形成 SOP。
- 消息头 16 位。表 6.2。
- 第 15 位是扩展。0 是控制或数据消息，1 是扩展消息。
- 第 14 到 12 位是 32 位数据对象的个数。
- 第 11 到 9 位是消息序号，发送方自己的滚动计数。
- 第 8 位是功率角色：0 宿，1 源。接收方不得因为这一位不对就做软复位。
- 第 7 到 6 位是规范版本。10 二进制表示 3.x。00 已弃用，
- 收到要按 2.0 理解。
- 第 5 位是数据角色：0 上行，1 下行。
- 若收到的数据角色和自己现在的一样，而且这条不是 GoodCRC，
- 要做 Type-C 错误恢复。
- 第 4 到 0 位是消息类型。扩展位和对象个数决定去查哪一张表。

### 章节：控制消息里先认四条

- 对象个数是 0，查表 6.4。
- GoodCRC 是 1。Accept 是 3。Reject 是 4。
- PS_RDY 是 6。
- GoodCRC 表示上一条正确收到。序号必须抄成收到的那条。第 6.3.1 节。
- 发送方从自己的包结束开始等 GoodCRC。
- 收方要在 tTransmit 内开始发前导。
- 线缆插头不重试。没分块的大扩展消息也不重试。
- 其余消息可以重试。重试次数的计数上限是 2。
- 表 7.12 的 nRetryCount。
- 对象个数大于 0 且不是扩展，查表 6.5。
- Source_Capabilities 是 1。Request 是 2。
- 厂商定义是 15。
- 第 6.4.1 节：第一份功率对象必须是 vSafe5V 的固定档。
- 固定档的最大电流以 10 毫安为单位。第 6.4.1 节的字段表。
- 标准功率范围最高 100 瓦。扩展功率范围最高 240 瓦。术语表。
- 口的能力超过 100 瓦、但线不是扩展功率线时，当前能力不得超过 100 瓦。

### 章节：从第一包到显式契约

- 第一份显式契约之前，源用 SourceCapabilityTimer 周期发送能力。
- 间隔是 tTypeCSendSourceCap：最短 100，名义 150，
- 最长 200 毫秒。
- 收到这条能力的 GoodCRC，定时器停下，然后等 Request。
- 连续 50 次都没有 GoodCRC，
- 源可以改成 tTypeCSendSourceCapIdle。
- 这个空闲间隔最短 100 毫秒，最长 5 秒。nCapsCount 就是 50。
- 要求对方回答的消息，用 SenderResponseTimer。
- tSenderResponse 最短 27 毫秒，最长 50 毫秒。
- 规范举的例子是 Get_Source_Cap。
- 这个窗不是 PPS 的保活。保活是秒级，在下一集。
- 源接受新的请求之后，要在 tPSTransition 内等到 PS_RDY。
- 标准功率：最短 450，名义 500，最长 550 毫秒。
- 计时从 Accept 对应的 GoodCRC 的包结束开始。
- 到 PS_RDY 对应的 GoodCRC 的包结束停止。第 7.31.5.1 节。
- 超时就硬复位，回到 USB 默认操作。
- 硬复位最多再试 nHardResetCount 次，这个数是 2。
- 没有响应的定时器是 4.5 到 5.5 秒，名义 5 秒。
- 显式契约在 PS_RDY 被确认之后才建立。在此之前，
- 宿用的是 Type-C 广告的 5 伏电流。
- 分析仪上若只有 Source Capabilities 和 GoodCRC，
- 没有 Request，契约还没开始。
- 有 Accept 没有 PS_RDY，电压不该已经跳到 9 伏或 15 伏。

### 回顾

- 比特率 270 到 330 kbps。前导 64 位，不做 4b5b。
- GoodCRC 抄序号。固定档电流单位是 10 毫安。第一档必须是 5 伏。
- 能力包间隔 100 到 200 毫秒。50 次没人理，可以放到最长 5 秒一次。
- 回答窗是 27 到 50 毫秒。功率切换窗是 450 到 550 毫秒。
- 没有 PS_RDY，就还没有显式契约。标准功率 100 瓦，扩展 240 瓦。

### 下集预告

- 下一集是 PPS。
- 宿请求的电压以 20 毫伏为单位。源广告的电压范围以 100 毫伏为单位。
- 保活是 10 秒内再请求一次。源若 12 到 15 秒没听到，就硬复位。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| BMC 比特率 270 / 300 / 330 kbps | PD R3.3 物理层参数表，fBitRate | 前导 64 位交替，不做 4b5b | 已核对 |
| 消息头 16 位：扩展、对象个数、序号、功率角色、版本、数据角色、类型 | 表 6.2 | 功率角色错误不得导致软复位。数据角色与自己相同且不是 GoodCRC，则做错误恢复 | 已核对 |
| GoodCRC=1，Accept=3，Reject=4，PS_RDY=6 | 表 6.4 | GoodCRC 的序号等于被确认的消息。§6.3.1 | 已核对 |
| Source_Capabilities=1，Request=2，Vendor_Defined=15 | 表 6.5 | 第一份 PDO 必须是 vSafe5V 固定档。固定档电流单位 10 mA | 已核对 |
| 契约前每 100–200 ms 发一次能力；50 次无 GoodCRC 可改空闲间隔 | §7.31.3.1，表 7.10、表 7.12 | tTypeCSendSourceCap 名义 150 ms。空闲间隔 100 ms–5 s | 已核对 |
| tSenderResponse 为 27–50 ms | 表 7.10，§7.31.2 | 用于要求回答的消息，例子是 Get_Source_Cap。不是 PPS 保活 | 已核对 |
| SPR 的 tPSTransition 为 450 / 500 / 550 ms | 表 7.10，§7.31.5.1 | 从 Accept 的 GoodCRC 到 PS_RDY 的 GoodCRC。超时则硬复位 | 已核对 |
| 硬复位最多 2 次；无响应定时器 4.5–5.5 s | 表 7.12、表 7.10 | nHardResetCount、tNoResponse | 已核对 |
| SPR 最高 100 W，EPR 最高 240 W | 术语表 | 线不是 EPR 时，当前能力不得超过 100 W | 已核对 |

## 节目备注

- [USB PD 协议](../../../30-枝干-接口与供电/04-USBPD协议.md)
- [USB PD 深入：状态机与消息全表](../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [PD 消息与定时器（文稿）](../../../tech-doc/03-usb-pd-messages-timers.md)

扩展功率的 tPSTransition 是 830 到 1020 毫秒，留在下一集和 PPS 的秒级定时器放在一起，避免和 550 毫秒混用。

下一集是 PPS 和保活。
