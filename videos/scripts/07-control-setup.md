# 控制传输与 SETUP 包 · 旁白与字幕稿

> 视频 `07-control-setup` · 时长约 2:31 · 场景源码 [../scenes/s07_control_setup.py](../scenes/s07_control_setup.py) · 成品 `site/public/videos/07-control-setup.mp4`
> 字幕由场景运行时自动记录（`USBScene.say()`），改字幕请改场景源码后重新渲染，再运行 `python3 videos/tools/gen_scripts.py`。
> 旁白：azure · zh-CN-Xiaochen:DragonHDLatestNeural；朗读稿由 `tools/voiceover.py` 从字幕自动改写（下表只列与字幕不同的读法）。

## 内容简介

控制传输的建立、数据、状态三个阶段和 DATA0/DATA1；bmRequestType 的方向、类型、接收者三段位；两字节字段的小端顺序；以 GET_DESCRIPTOR 和 HID GET_REPORT 为例读出 wValue 的高低字节。

## 旁白 / 字幕

| 时间 | 字幕 | 朗读稿（读法不同时） |
|---|---|---|
| 0:00 | 控制传输与 SETUP 包：8 个字节逐位读：方向、类型、接收者，以及 wValue 的高低字节 |  |
| 0:10 | 控制传输最多分三段：建立阶段、可选的数据阶段、状态阶段 |  |
| 0:15 | 建立阶段固定是 SETUP 令牌加 8 字节的 DATA0，设备必须收下并回应答 |  |
| 0:22 | 数据阶段方向一致，按端点 0 的最大包长切分，数据切换从 DATA1 开始 |  |
| 0:29 | 状态阶段换个方向，并且总用 DATA1：控制读时由主机发出零长度包 |  |
| 0:37 | 没有数据阶段时，状态阶段是一次输入事务，设备回一个零长度包表示完成 |  |
| 0:45 | 第一个字节按位拆开：最高位是方向，接下来两位是类型，低五位是接收者 |  |
| 0:53 | 0x80 表示设备到主机、标准请求、发给设备；读描述符都用它 | 十六进制 80 表示设备到主机、标准请求、发给设备；读描述符都用它 |
| 1:00 | 类请求把类型改成一，接收者通常是接口：所以 HID 请求是 A1 或 21 | 类请求把类型改成一，接收者通常是接口：所以 HID 请求是 A 一，或者二一 |
| 1:10 | 读设备描述符的 8 个字节是：80 06 00 01 00 00 12 00 | 读设备描述符的 8 个字节是：八零、零六、零零、零一、零零、零零、一二、零零 |
| 1:19 | 后三个字段各占两个字节，在线上按小端排列：低字节在前，高字节在后 |  |
| 1:27 | 所以 wValue 是 0x0100：高字节是描述符类型，低字节是索引 | 所以 w Value 是十六进制零一零零：高字节是描述符类型，低字节是索引 |
| 1:35 | wLength 是 18 字节；描述符更短时，设备用短包提前结束数据阶段 |  |
| 1:42 | 类请求套用同一个格式。这是 HID 的读报告请求：A1 01 00 01 00 00 08 00 | 类请求套用同一个格式。这是 HID 的读报告请求：A 一、零一、零零、零一、零零、零零、零八、零零 |
| 1:55 | 线上的 00 01 组成 0x0100：高字节 01 是输入报告，低字节 00 是报告编号 | 线上的零零、零一，组成十六进制零一零零：高字节零一是输入报告，低字节零零是报告编号 |
| 2:04 | wIndex 放接口号 0，要读 8 个字节；报告类型 2 是输出，3 是特征 |  |
| 2:10 | 最常见的错误是把高低字节读反；规范写得很清楚，类型在高字节 |  |
| 2:18 | 记住四条，任何控制请求的八个字节都能手工读出来 |  |
| 2:25 | 规范出处：USB 2.0 §8.4.6.4（SETUP 不得 NAK / STALL）、§8.5.3 图 8-37（三阶段与 DATA0/DATA1）、§8.5.3.1 表 8-7（状态阶段）；USB 2.0 §9.3 表 9-2（Setup 数据格式）、§9.4.3（GET_DESCRIPTOR：wValue 高字节类型、低字节索引；短包）；USB 2.0 §8.1（多字节字段小端，低字节先发）；HID 1.11 §7.2、§7.2.1（GET_REPORT：wValue 高字节报告类型、低字节报告 ID）、§7.2.4（SET_IDLE） | 以上数值均按官方规范原文核对，具体章节见画面。 |

## 规范核对表

画面里出现的每个数字、编码和时序都对到了规范原文；“—”表示教学示例或主机实现习惯（画面中已注明）。

| 画面说法 | 出处 | 原文要点 / 说明 |
|---|---|---|
| SETUP 令牌 + 8 字节 DATA0，设备必须接收并 ACK，不得 NAK / STALL | USB 2.0 §8.4.6.4、§8.5.3 | A function may not respond to a SETUP token with either STALL or NAK … A SETUP always uses a DATA0 PID |
| 数据阶段同方向、按最大包长切分；首个数据包 DATA1 | USB 2.0 §8.5.3 图 8-37 | All the transactions in the Data stage must be in the same direction |
| 状态阶段反向、总用 DATA1；无数据阶段时状态阶段是 IN | USB 2.0 §8.5.3 | delineated by a change in direction … always uses a DATA1 PID … followed by a Status stage consisting of an IN transaction |
| 控制写：设备在状态阶段回零长度包；控制读：主机发零长度包、设备回 ACK | USB 2.0 §8.5.3.1 表 8-7 | Function completes: Zero-length data packet / ACK handshake |
| bmRequestType：D7 方向、D6..5 类型（0 标准 1 类 2 厂商）、D4..0 接收者（0 设备 1 接口 2 端点 3 其他） | USB 2.0 §9.3 表 9-2 | 原表逐项对照 |
| 2 字节字段在线上低字节在前 | USB 2.0 §8.1 | multiple byte fields … little-endian order, i.e., LSB to MSB |
| GET_DESCRIPTOR：wValue 高字节 = 描述符类型、低字节 = 索引；描述符较短时用短包结束 | USB 2.0 §9.4.3 | descriptor type in the high byte … If the descriptor is shorter than the wLength field, the device indicates the end of the control transfer by sending a short packet |
| 80 06 00 01 00 00 12 00（读 18 字节设备描述符） | USB 2.0 表 9-4 / 9-5、§9.6.1 | GET_DESCRIPTOR = 6，DEVICE = 1，设备描述符 18 字节 |
| HID 请求 bmRequestType 只能是 0xA1 / 0x21 | HID 1.11 §7.2 | Valid values are 10100001 or 00100001 |
| GET_REPORT = 0x01；wValue 高字节 = 报告类型（1 输入 2 输出 3 特征）、低字节 = 报告 ID；wIndex = 接口 | HID 1.11 §7.2、§7.2.1 | The wValue field specifies the Report Type in the high byte and the Report ID in the low byte |
| A1 01 00 01 00 00 08 00 中 wLength = 8 | — | 教学示例：报告长度按设备的报告描述符而定 |

规范原文的官方下载地址见站点 [规范索引](https://usbtree.gumuhub.com/reference/specs/)。
