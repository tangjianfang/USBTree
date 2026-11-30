---
id: 02-alt-emarker
module: pwr-typec
title: 第02集 交替模式和 E-marker
cover: 交替模式
sources:
  - 30-枝干-接口与供电/05-AlternateMode与E-marker.md
---

# 第02集 交替模式和 E-marker

> 口播只念「## 口播」。核对表和节目备注给文稿、字幕平台和网页播放器，不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 数字以节目备注里的规范核对表为准。
- 专辑叫 Type-C 与 USB PD。这一集是第二集。
- 上一集的 Rp 最高只广告到 3 安。
- 线若要承载更多，或者本身是全功能线，插头里要有一颗能回答询问的芯片。

### 你将学到

- 全功能线，以及额定电流超过 3 安的线，都是电子标记线。
- 标记芯片用 SOP 撇回答。端口用 SOP。线的另一端用 SOP 两撇。
- 显式契约谈成之前，源可以主动问线。谈成之后，只有 VCONN 源能问。
- 交替模式用厂商定义消息：先问身份和模式，再进入。
- 单纯的 5 安标准功率线已经弃用，改成扩展功率能用的线。

### 章节：谁必须带标记

```diagram
caption: 问线用 SOP 撇。问端口用 SOP。契约谈成后只有 VCONN 源能问线
caption_en: SOP prime addresses the cable. After the contract, only the VCONN source may ask.
mermaid: |
  flowchart TB
  Src["Source"]:::host
  Sop["SOP to port"]:::state
  Prime["SOP prime to eMarker"]:::hw
  Src --> Sop
  Src --> Prime
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

- 第 4.9 节：所有全功能 Type-C 线都必须电子标记。
- USB 2.0 的 Type-C 线可以有，不是必须有。
- 另一句在引言里：全功能，或者额定超过 3 安，都是电子标记线。
- 所以“不超过 3 安就可以没有芯片”只对不是全功能的线成立。
- 超速线是全功能，哪怕电流不到 3 安，也要有标记。
- 标记芯片回答的是发给 SOP 撇的 Discover Identity。
- 它报告电流能力、性能和厂商。
- 现有的标准功率 5 安线已经弃用，由扩展功率线代替。
- 注解写明：希望所有 5 安线都是能做扩展功率的版本。
- 分析仪上只有 SOP、没有 SOP 撇，说明没人问线，或者线里没有芯片。

### 章节：契约前后，谁可以跟线说话

- 显式契约之前，供电的设备允许用 SOP 撇去发现线的身份。
- 契约谈成之后，只有 VCONN 源可以跟 SOP 撇和 SOP 两撇通信。
- 第 4.9 节，并指向第 6.1.1 节。
- 数据角色换成了下行口，并不自动获得问线的权利。
- 要问线，先成为 VCONN 源。VCONN 交换是一条单独的消息。
- 线一旦能用到 VCONN，就只能用 VCONN 供电，不能继续靠 VBUS。
- 若 VCONN 比 VBUS 来得晚，线要在 tVCONNSwitch 里切过去。
- 这一集不背 tVCONNSwitch 的毫秒数，表不在刚才那一节里。
- 没有 VCONN 时，带电的线不得干扰 CC 上的宿检测、电流广告和 PD。

### 章节：交替模式是把超速脚借出去

- 交替模式让超速用的那几对脚改传别的协议。
- USB 2.0 的 D+ 和 D− 仍留着，所以没有进交替模式时，
- 设备还能被当成普通 USB。
- 进入用的是厂商定义消息，类型值是 15。供电那一集会把消息类型表再对一次。
- 常用的几条命令是：发现身份、发现厂商标识、发现模式、进入模式。
- 问线用 SOP 撇。问端口用 SOP。
- 端口接受进入模式之后，两边才把开关拨到新协议。
- 没有 ACK 就拨开关，对端还在等超速训练，链路会直接进错误状态。
- 知识库把 DisplayPort 的厂商标识写成 FF01。
- Type-C 正文把 DisplayPort 当成附录里的例子，
- 没有在正文里规定这个十六进制数。
- 核对表把它标成知识树。抓包对得上就可以用，不要当成条款编号。

### 章节：和电流的关系

- Rp 的 3 安是 Type-C 电流广告的顶。再往上是 PD 的功率对象。
- 功率对象里的电流若大于 3 安，源必须先知道线允不允许。
- 不知道线的电流能力就按 5 安输出，是把没有标记的线用超了。
- 扩展功率的源在进入第一份显式契约之后，还要在限定时间内发现线缆插头。
- 那个时限在供电的定时器里，是 2 秒。
- 名字是 tEPRSourceCableDiscovery。
- 从承认 PS_RDY 的 GoodCRC 算起。
- PD 规范第 7.31.18.4 节。
- 所以电子标记不是插上就问一次就结束。扩展功率的契约本身要求再问一次。

### 回顾

- 全功能线，或额定超过 3 安的线，必须有电子标记。
- SOP 给端口，SOP 撇给线。契约之后只有 VCONN 源能问线。
- 交替模式先发现身份、厂商标识和模式，接受之后才改接脚。
- DisplayPort 的 FF01 是知识库里的值。
- 标准功率的 5 安线已弃用。扩展功率问线的时限是 2 秒。

### 下集预告

- 下一集离开 Type-C 的 CC，回到旧的 A 型口充电。
- BC 1.2 的初次检测不是“看 D+ 和 D− 短没短”这一句话。
- 设备在 D+ 上放 0.5 到 0.7 伏，
- 再拿 D− 和 0.25 到 0.4 伏比。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 全功能 Type-C 线必须电子标记；USB 2.0 Type-C 线可以有 | USB Type-C R2.5 §4.9 | 超过 3 A 的线也是电子标记线 | 已核对 |
| 标记芯片响应发往 SOP′ 的 Discover Identity | 同上 | 报告电流、性能和厂商 | 已核对 |
| 显式契约前，源可以用 SOP′ 问线；契约后只有 VCONN 源可以 | §4.9 | SOP″ 同样只留给 VCONN 源 | 已核对 |
| 有 VCONN 之后，电子标记线只能用 VCONN 供电 | 同上 | 无 VCONN 时不得干扰 CC 上的检测和 PD | 已核对 |
| 标准功率 5 A 线已弃用，改为扩展功率线 | Type-C 引言 | 希望 5 A 线都是 EPR 版本 | 已核对 |
| EPR 源在第一份显式契约后 2 s 内发现线缆插头 | PD R3.3 §7.31.18.4 | tEPRSourceCableDiscovery。从 PS_RDY 的 GoodCRC 算起 | 已核对 |
| DisplayPort 的 SVID 为 FF01 | 知识树《Alternate Mode 与 E-marker》 | Type-C 正文未把这个数写成条款。口播已说明是知识库的值 | 知识树 |
| 被动 40 Gbps 线一般不超过 0.8 米 | 知识树未给出可核对的条款数字 | 口播不念 | 待核实 |

## 节目备注

- [Alternate Mode 与 E-marker](../../../30-枝干-接口与供电/05-AlternateMode与E-marker.md)

tVCONNSwitch 的数值不在第 4.9 节的这段叙述里，口播没有给毫秒数。

下一集是 BC 1.2。
