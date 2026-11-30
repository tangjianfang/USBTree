---
id: 04-test-mode
module: core-timing
title: 第04集 Test Mode 的五个选择器
cover: 测试模式
sources:
  - 10-树干-USB核心/12-TestMode与调试模式.md
  - 90-附录/03-时序参数全表.md
---

# 第04集 Test Mode 的五个选择器

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 数字以节目备注里的规范核对表为准。
- 抓包能看协议对不对。眼图要的是一段已知、可重复的波形。
- USB 2.0 用测试模式把设备锁在这种波形上。节号是 7.1.20。

### 你将学到

- 进入测试模式用的是 SET_FEATURE，不是一条私有命令。
- 五个选择器放在 wIndex 的高字节。
- 设备口和集线器下行口，退出的办法不一样。
- 状态阶段完成之后，3 毫秒内必须切过去。

### 章节：请求长什么样

- bmRequestType 是 0。接收者是设备，主机到设备，没有数据阶段。
- bRequest 是 3，也就是 SET_FEATURE。
- wValue 是 2。特性选择器 TEST_MODE 等于 2，表 9-6。
- wIndex 的高字节才是测试选择器。低字节必须是 0。
- wLength 是 0。如果它不是 0，行为没有定义，口播不猜。
- Test_J 是 1，Test_K 是 2，Test_SE0_NAK 是 3。
- Test_Packet 是 4。Test_Force_Enable 是 5。
- 这两个号都写在 wIndex 的高字节。

### 章节：谁必须支持，怎么退出

- 高速设备在默认、已设地址、已配置这三种状态下，都要能接受这个请求。
- 不是“必须先配置完”。这是 9.4.9 和 7.1.20。
- 非高速设备不支持，应当 STALL。
- 选择器无效，也是请求错误，回 STALL。
- 状态阶段完成并 ACK 之后，3 毫秒内要进入测试模式。7.1.20。
- 不能早于状态阶段就切。否则主机以为请求失败了。
- 设备自己的上行口，没有一条“退出测试”的请求。
- 要断电，包括拔插，才出得来。
- 集线器的下行口走另一条类请求。端口特性 PORT_TEST 等于 21。
- 集线器的 bmRequestType 是十六进制 23。
- 退出方式是复位这台集线器。节号 11.24.2.13。

### 章节：五个模式各测什么

```diagram
caption: 测试模式选择器决定端口发出 J、K、SE0、测试包，或强制使能
caption_en: The test selector picks J, K, SE0, a test packet, or force enable.
mermaid: |
  flowchart TB
  Sel["SET_FEATURE test mode"]:::host
  J["J"]:::state
  K["K"]:::state
  Se["SE0 NAK"]:::hw
  Pkt["Test packet"]:::note
  Fe["Force enable"]:::device
  Sel --> J
  Sel --> K
  Sel --> Se
  Sel --> Pkt
  Sel --> Fe
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

- Test_J 持续发高速 J，用来看 D 正的高电平。
- Test_K 持续发高速 K，用来看 D 负的高电平。
- Test_SE0_NAK 停在高速接收，总线保持 SE0。
- 对收到的、CRC 正确的 IN 令牌，它回 NAK。
- 这是为了测输出阻抗、低电平和静噪，不是 PING 协议。
- Test_Packet 无限重复一个固定测试包，用来看眼图和抖动。
- 包的内容在表 7-9：SYNC、DATA0、若干特征序列、CRC、然后包结束。
- 包和包的间隔不小于最小间隙，并且不大于 125 微秒。7.1.18。
- 课文说整包大约 53 字节。这个“大约”口播不念。
- Test_Force_Enable 是第五个选择器。口播只确认它存在，不另编用途。

### 回顾

- 选择器在 wIndex 的高字节。
- 1 到 5 是 J、K、SE0_NAK、Packet、Force_Enable。
- 3 毫秒内切入。设备口靠断电退出，集线器口靠复位集线器。
- SE0_NAK 对合法 IN 回 NAK。测试包用来叠眼图。
- 3.x 的符合性和回环是另一套状态，不在这五个选择器里。

### 下集预告

- 协议主干的三张专辑到这里为止。
- 后面的专题不插进这个顺序。
- 下一张专题是人机接口：类代码、报告描述符，以及启动键盘。
- 感谢你跟到表这一层。合成说明在每一集开头，上传时请保留。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 进入时限：状态阶段完成后 3 ms 内 | USB 2.0 §7.1.20；时序全表 §1.5 | 不得早于状态阶段 | 已核对 |
| TEST_MODE 选择器的值是 2 | Table 9-6；知识树《Test Mode》第 2 节 | wValue = 0x0002 | 已核对 |
| 测试选择器 01H–05H 在 wIndex 高字节 | 知识树《Test Mode》第 2 节；§9.4.9 | 低字节必须为 0 | 已核对 |
| 五种名字：J、K、SE0_NAK、Packet、Force_Enable | 同上 | Force_Enable 只确认存在 | 知识树 |
| 非高速设备不支持，无效选择器 STALL | §9.4.9 / §7.1.20 | Default、Address、Configured 都要能接受 | 已核对 |
| 上行口只能断电退出 | 知识树《Test Mode》第 2 节 | 没有软件退出请求 | 知识树 |
| 集线器下行口用 PORT_TEST = 21 | §11.24.2.13 | bmRequestType 0x23；复位集线器退出 | 已核对 |
| Test_SE0_NAK 对 CRC 正确的 IN 回 NAK | 知识树《Test Mode》第 3 节 | 不是 PING 的握手 | 知识树 |
| Test_Packet 间隔不大于 125 µs | §7.1.18；§7.1.20 | 同时不小于最小包间隙 | 已核对 |
| 测试包字段顺序见 Table 7-9 | §7.1.20 | SYNC、DATA0、特征序列、CRC16、EOP | 已核对 |
| 课文写“整包约 53 字节” | 知识树《Test Mode》第 3.1 节 | 约数。口播不念 | 待核实 |
| wLength 非 0 时行为未定义 | §9.4.9 | 口播不猜具体行为 | 知识树 |

## 节目备注

- [Test Mode 与调试模式](../../../10-树干-USB核心/12-TestMode与调试模式.md)
- [时序参数全表](../../../90-附录/03-时序参数全表.md)

调试描述符和 3.x 的 Compliance、Loopback 写在同一篇课文的后半。这一集不把它们说成 2.0 的第六个选择器。
