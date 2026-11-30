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

> 口播只念「## 口播」。核对表和节目备注给文稿、字幕平台和网页播放器，不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 数字以节目备注里的规范核对表为准。
- 专辑叫 USB 3.x 与 LTSSM。这一集是第三集，也是最后一集。
- 上一集的 LGOOD 和信用，只在 U0 里跑。
- 这一集讲链路怎么进 U0，以及进不去时落在哪。

### 你将学到

- 十二个链路状态分成四组：工作、训练、测试、出错或禁用。
- U0 才能传包。U1、U2、U3 是越来越深的省电。
- Polling.LFPS 超时是 360 毫秒。
- Polling.Idle 超时是 2 毫秒。
- 这些定时器允许比表上的值多 50%，不允许更短。
- eSS.Inactive 要软件介入。eSS.Disabled 可以把超速关掉，
- 只留 USB 2.0。

### 章节：十二个状态先分成四组

```diagram
caption: 训练成功才到 U0。失败可以落到检测、禁用或错误
caption_en: Training reaches U0. Failure can fall back to detect, disabled, or inactive.
mermaid: |
  flowchart TB
  Det["Rx.Detect"]:::hw
  Pol["Polling"]:::state
  U0["U0"]:::host
  Bad["eSS.Inactive"]:::os
  Off["eSS.Disabled"]:::note
  Det --> Pol --> U0
  Pol --> Bad
  Pol --> Off
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- 第 7.5 节：链路训练和状态机有十二个链路状态。
- 工作的四个是 U0、U1、U2、U3。
- U0 里链路已经使能。可以在传包，也可以是空闲。
- U1 不传包，链路连接可以关掉，用来省电。
- U2 比 U1 更省，退出更慢。
- U3 是链路挂起，省电最深。
- 训练的四个是 Rx.Detect、Polling、Recovery、
- Hot Reset。
- 测试的两个是 Loopback 和 Compliance。
- 剩下两个：eSS.Inactive 是错误，要软件介入。
- eSS.Disabled 关掉超速连接，链路可以改在 USB 2.0 上工作。
- 旧文章里的 SS.Inactive，在 3.2 里改叫 eSS.Inactive。
- 指的是同一个错误状态。

### 章节：从找到对方，到训练完成

- 上电后的起点是 Rx.Detect。口在这里判断超速的对端在不在。
- 表 7-12：下行口的安静超时最短 12 毫秒，最长 120 毫秒，然后去主动检测。
- 上行口这个安静超时就是 12 毫秒。
- 找到对端之后进 Polling。两边训练发送和接收，对齐，准备传包。
- Polling.LFPS 超时 360 毫秒。
- 超时后可以去 Compliance、回到 Rx.Detect、
- 进 eSS.Disabled，或进 eSS.Inactive。
- 超速增强还有更短的一档：
- Polling.LFPS 到 Polling.RxEQ 的超时是 60 微秒。
- Polling.Active 和 Polling.Configuration，
- 单通道 12 毫秒，双通道 24 毫秒。
- Polling.Idle 是 2 毫秒。
- 训练成功才进 U0。失败不会“停在半训练”。表里写的下一状态就是上面那几个。
- 分析仪上若 LFPS 持续到三百多毫秒还没有训练序列，就是这条 360 毫秒，
- 不是 USB 2.0 的复位。

### 章节：U0 里的两只短定时器

- 进了 U0，链路命令和头包才按上一集的规则跑。
- 表 7-12：tU0LTimeout 是 10 微秒，超时后仍回到 U0。
- 它和上一集的 PENDING_HP_TIMER 同是 10 微秒，
- 但是链路层这张表上的另一项。
- tU0RecoveryTimeout 是 1 毫秒。U0 里出了问题，
- 去 Recovery 重训练。
- Recovery 也在从 U1、U2 退出时使用，或者对端要改工作模式。
- Recovery.Active 超时 12 毫秒，
- Recovery.Configuration 是 6 毫秒。
- Recovery.Idle 是 2 毫秒。
- 去向是 eSS.Inactive 或 Rx.Detect。
- Hot Reset 让下行口复位它的上行口。活动超时 12 毫秒，
- 退出超时 2 毫秒。
- 这些毫秒都在表 7-12。口播没有从表外再加一只。

### 章节：省电、错误，和定时器可以偏多长

- 第 7.5 节：除了 U2 不活动定时器，链路层定时器的精度是 0 到正 50%。
- 可以比表上的值更长，最多长一半。不可以更短。
- 所以 360 毫秒的实现可以到 540 毫秒。看到 370 毫秒不要判设备违规。
- U2 不活动定时器的精度另见第 10.4.1 节，不套这句 50%。
- 从 U1 唤醒若等不到 LFPS 响应，2 毫秒后进 eSS.Inactive。
- U2 也是 2 毫秒。
- U1 里的 ping 超时是 300 毫秒，去向是 Rx.Detect。
- U3 等 LFPS 响应的超时是 10 毫秒，去向仍是 U3。
- 唤醒重试延迟、U2 和 U3 的接收检测延迟，都是 100 毫秒。
- eSS.Inactive.Quiet 到断开检测是 12 毫秒。
- 软件要介入，不是设备自己再 Chirp 一次就能离开。
- 下行口可以从任何状态被上层指进 eSS.Disabled。
- 自供电的上行口在 VBUS 无效时也进这个状态。
- 这时 D+、D− 上的 USB 2.0 还可以单独工作。第一集说的并行总线，
- 在这里看见结果。

### 回顾

- U0 传包。U1、U2、U3 逐级省电。训练是检测、Polling、
- Recovery 和热复位。
- Polling.LFPS 360 毫秒，Polling.Idle 2 毫秒。
- 单通道训练 12 毫秒，双通道 24 毫秒。
- U0 到 Recovery 的超时是 1 毫秒。链路命令那只是 10 微秒。
- 定时器可以长 50%，不能短。U2 不活动定时器除外。
- 错误状态等软件。禁用状态可以只留 USB 2.0。

### 下集预告

- 超速这三集到这里结束。
- 下一张专辑是 Type-C 和供电。CC 脚上的 Rp、Rd 决定谁是源、谁是宿。
- 超速链路训练之前，连接器先要把方向和电流档定下来。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| LTSSM 有 12 个链路状态 | USB 3.2 §7.5 | U0–U3；Rx.Detect、Polling、Recovery、Hot Reset；Loopback、Compliance；eSS.Inactive、eSS.Disabled | 已核对 |
| U0 使能并可传包；U2 比 U1 更省、退出更慢；U3 为链路挂起 | 同上 | 包传输只在 U0 | 已核对 |
| Polling.LFPS 超时 360 ms；Polling.Idle 超时 2 ms | 表 7-12 | Active 与 Configuration：x1 为 12 ms，x2 为 24 ms。超速增强 LFPS 到 RxEQ 为 60 µs | 已核对 |
| 下行口 Rx.Detect 安静超时 12–120 ms；上行口 12 ms | 同上 | eSS.Inactive.Quiet 为 12 ms | 已核对 |
| tU0LTimeout 为 10 µs；tU0RecoveryTimeout 为 1 ms | 同上 | Recovery.Active 12 ms，Configuration 6 ms，Idle 2 ms | 已核对 |
| 链路定时器精度 0 到 +50%，U2 不活动定时器除外 | §7.5 | 可以更长，不可以更短。U2 的精度见 §10.4.1 | 已核对 |
| U1/U2 无 LFPS 响应则 2 ms 进 eSS.Inactive；U1 ping 为 300 ms | 表 7-12 | U3 的无响应超时为 10 ms，去向仍是 U3 | 已核对 |
| eSS.Disabled 关闭超速，链路可改在 USB 2.0 工作 | §7.5 | 下行口可从任何状态被指入。自供电上行口在 VBUS 无效时进入 | 已核对 |

## 节目备注

- [USB 3.x 与 SuperSpeed](../../../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
- [USB 3.x 包格式与 LTSSM](../../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)
- [时序参数全表](../../../90-附录/03-时序参数全表.md)

表 7-12 还有环回退出和热复位退出，口播里热复位写了，环回只在分组时点到名字。LFPS 的电气幅度没有写进这张超时表，口播没有另给电压。

超速专辑到此结束。
