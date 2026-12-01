# BLE HOGP：蓝牙键鼠的 HID · 旁白与字幕稿

> 视频 `11-ble-hogp` · 时长约 2:16 · 场景源码 [../scenes/s11_ble_hogp.py](../scenes/s11_ble_hogp.py) · 成品 `site/public/videos/11-ble-hogp.mp4`
> 字幕由场景运行时自动记录（`USBScene.say()`），改字幕请改场景源码后重新渲染，再运行 `python3 videos/tools/gen_scripts.py`。
> 旁白：azure · zh-CN-Xiaochen:DragonHDLatestNeural；朗读稿由 `tools/voiceover.py` 从字幕自动改写（下表只列与字幕不同的读法）。

## 内容简介

HID 服务 0x1812 的报告映射、报告、协议模式、控制点特征如何对应 USB HID；报告引用描述符的报告 ID 与类型；绑定加密、写 CCCD 开通知、句柄值通知的字节；通知不带报告 ID，由主机补回。

## 旁白 / 字幕

| 时间 | 字幕 | 朗读稿（读法不同时） |
|---|---|---|
| 0:00 | BLE HOGP：蓝牙键鼠的 HID：同一份报告描述符，从 USB 端点搬到 GATT 特征 |  |
| 0:10 | 蓝牙键鼠没有 USB 端点，HID 那一套被搬到了 GATT 服务的特征上 |  |
| 0:16 | 服务编号是 0x1812；报告描述符原封不动，放进报告映射特征里 | 服务编号是十六进制一八一二；报告描述符原封不动，放进报告映射特征里 |
| 0:23 | USB 的中断输入，变成报告特征的通知；读报告和设置报告，变成读和写 |  |
| 0:30 | 协议模式特征切换启动协议和报告协议；控制点特征告诉设备主机要挂起还是恢复 |  |
| 0:39 | USB 用报告编号区分报告；蓝牙则给每个报告特征单独挂一个报告引用描述符 |  |
| 0:47 | 两个字节：报告编号和报告类型。类型和 USB 一样，1 输入、2 输出、3 特征 |  |
| 0:55 | 同一类型的报告特征不止一个时，报告编号必须非零，主机才分得清 |  |
| 1:05 | 连接以后先配对并绑定：规范要求读、写和通知都必须在加密链路上进行 |  |
| 1:13 | 然后发现服务和特征，读报告映射，拿到完整的报告描述符 |  |
| 1:19 | 再给每个输入报告的客户端特征配置写入 01 00，打开通知 | 再给每个输入报告的客户端特征配置，写入零一、零零，打开通知 |
| 1:25 | 之后每动一下鼠标，设备就发一条句柄值通知：操作码 1B，加句柄和报告数据 | 之后每动一下鼠标，设备就发一条句柄值通知：操作码十六进制 1 B，加句柄和报告数据 |
| 1:33 | 一条通知最多装最大传输单元减 3 个字节；默认是 23，也就是 20 字节 |  |
| 1:41 | 和 USB 最大的不同：通知里没有报告编号这个字节 |  |
| 1:46 | 主机查这个特征的报告引用，把编号补到最前面，再交给 HID 驱动；发给设备时反过来去掉 |  |
| 1:53 | 所以同一份报告描述符，在 USB 和蓝牙上都能直接用，驱动看到的字节一样 |  |
| 2:02 | 记住：描述符不变，端点换成特征；报告编号不进通知，由主机补回 |  |
| 2:10 | 规范出处：HIDS 1.1 §2.2（特征一览）、§2.4.1.1 表 2.2（协议模式 0/1）、§2.5.1 表 2.5（报告特征与 GET/SET_REPORT 的对应）；HIDS 1.1 §2.5.3.2 表 2.7（报告引用：报告 ID + 类型 1/2/3）、§2.11.2（控制点 0 挂起 / 1 退出挂起）；HOGP 1.1 §4.8.1（报告 ID 由主机补回 / 去掉）、§7（绑定与加密要求）；Core 6.0 Vol 3 Part F §3.4.7.1（通知 0x1B，最多 ATT_MTU−3）；Part G §3.3.3.3（CCCD）、§5.2.1（LE 默认 ATT_MTU 23）；Assigned Numbers（UUID） | 以上数值均按官方规范原文核对，具体章节见画面。 |

## 规范核对表

画面里出现的每个数字、编码和时序都对到了规范原文；“—”表示教学示例或主机实现习惯（画面中已注明）。

| 画面说法 | 出处 | 原文要点 / 说明 |
|---|---|---|
| HID 服务 0x1812；Report Map 0x2A4B、Report 0x2A4D、Protocol Mode 0x2A4E、HID Control Point 0x2A4C、Report Reference 0x2908、CCCD 0x2902 | Bluetooth Assigned Numbers | — |
| 输入报告：读 / 通知（写可选）；读 ↔ GET_REPORT、写 ↔ SET_REPORT、通知 ↔ Data Input | HIDS 1.1 §2.5.1 表 2.4 / 2.5 | — |
| 只有输入报告有 CCCD | HIDS 1.1 §2.5.1、§2.5.3.1 | No Client Characteristic Configuration descriptor shall exist for a Report characteristic containing Output Report data or Feature Report data |
| 协议模式 0 = 启动、1 = 报告（默认） | HIDS 1.1 §2.4.1.1 表 2.2 | — |
| 控制点 0 = 挂起、1 = 退出挂起 | HIDS 1.1 §2.11.2 | — |
| 报告引用 2 字节：报告 ID + 类型（0 禁用、1 输入、2 输出、3 特征）；同类型多个报告时 ID 非零 | HIDS 1.1 §2.5.3.2 表 2.7 | Report ID shall be nonzero … where there is more than one instance of the Report characteristic for any given Report Type |
| 设备须可绑定、主机须绑定；HID 服务特征读写通知都要求加密 | HOGP 1.1 §7 | HID Service characteristics shall require an encrypted link for reading, writing, and notification |
| 主机向 HID 驱动转交数据时补上报告 ID，发给设备前去掉 | HOGP 1.1 §4.8.1 | the Report ID is prepended to data received by the Report Host … the Report ID is removed |
| CCCD 位 0 = 通知、位 1 = 指示；写 01 00 | Core 6.0 Vol 3 Part G §3.3.3.3 表 3.11 | — |
| 通知操作码 0x1B，数据 0 到 ATT_MTU−3 字节 | Core 6.0 Vol 3 Part F §3.4.7.1 表 3.38 | — |
| LE 默认 ATT_MTU = 23 → 通知最多 20 字节 | Core 6.0 Vol 3 Part G §5.2.1 表 5.1 | — |
| 报告 01 05 FB、报告 ID 2 | — | 教学示例，非规范数据 |

规范原文的官方下载地址见站点 [规范索引](https://usbtree.gumuhub.com/reference/specs/)。
