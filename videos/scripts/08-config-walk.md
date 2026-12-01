# 动手写：遍历配置描述符 · 旁白与字幕稿

> 视频 `08-config-walk` · 时长约 2:22 · 场景源码 [../scenes/s08_config_walk.py](../scenes/s08_config_walk.py) · 成品 `site/public/videos/08-config-walk.mp4`
> 字幕由场景运行时自动记录（`USBScene.say()`），改字幕请改场景源码后重新渲染，再运行 `python3 videos/tools/gen_scripts.py`。
> 旁白：azure · zh-CN-Xiaochen:DragonHDLatestNeural；朗读稿由 `tools/voiceover.py` 从字幕自动改写（下表只列与字幕不同的读法）。

## 内容简介

用 20 多行 C 代码按 bLength 遍历 HID 1.11 附录 E 的 59 字节示例配置，解读配置、接口、HID、端点各字段；再喂只读一半、长度为 0、越界三种坏数据，并用 ASan/UBSan 验证不越界。源码与测试在 videos/code/。

## 旁白 / 字幕

| 时间 | 字幕 | 朗读稿（读法不同时） |
|---|---|---|
| 0:00 | 动手写：遍历配置描述符：20 多行 C 代码，按 bLength 走完一棵描述符树 | 动手写：遍历配置描述符：20 多行 C 代码，按 b Length 走完一棵描述符树 |
| 0:08 | 这是 HID 1.11 附录 E 的示例配置：一个键盘接口加一个鼠标接口，共 59 字节 |  |
| 0:16 | 每个描述符都以两个字节开头：第一个是长度，第二个是类型 |  |
| 0:22 | 配置描述符里的总长是 0x3B，也就是 59：后面整棵树都算在里面 | 配置描述符里的总长是十六进制 3 B，也就是 59：后面整棵树都算在里面 |
| 0:29 | 整个解析器只有一个循环。先看入口的两道检查 |  |
| 0:34 | 第一道：必须以配置描述符开头，类型是 2，长度至少 9 |  |
| 0:40 | 第二道：缓冲区必须装得下总长；只读了一部分，就按总长再读一次 |  |
| 0:47 | 循环里先取长度和类型；长度小于 2，或者越过总长，立即停下，不越界 |  |
| 0:54 | 再按类型分支：配置、接口、HID、端点各取自己的字段，不认识的就跳过 |  |
| 1:00 | 最关键的一行：偏移加上设备返回的长度，而不是你以为的长度 |  |
| 1:06 | 这是规范的明文要求：描述符比定义的长，多出的字节忽略，下一个照样按长度找 |  |
| 1:16 | 编译运行。输出的每一行，都对应前面的一个描述符 |  |
| 1:22 | 配置描述符：最大电流字段是 0x32，乘以 2 毫安单位得到 100 毫安 | 配置描述符：最大电流字段是十六进制 32，乘以 2 毫安单位，得到 100 毫安 |
| 1:30 | HID 描述符紧跟在接口描述符后面，这就是规范说的类描述符交错存放 |  |
| 1:38 | 端点 0x81 是输入方向的端点 1，属性低两位是 3，表示中断传输 | 端点十六进制 81 是输入方向的端点 1，属性低两位是 3，表示中断传输 |
| 1:46 | 真实设备和抓包文件都可能给出坏数据。测试脚本再喂三种： |  |
| 1:52 | 长度为 0 是经典陷阱：不检查的话，偏移永远不动，循环原地打转 |  |
| 1:58 | 开着地址检查和未定义行为检查跑一遍：三种都按预期报错，没有越界报告 |  |
| 2:08 | 记住这几条。用 libusb 也一样：类描述符放在 extra 字段，照样按长度走 |  |
| 2:16 | 规范出处：USB 2.0 §9.5（bLength 更长时忽略多余字节、按返回长度定位下一个；类描述符交错存放）；USB 2.0 §9.6.3 表 9-10（配置描述符：D7 保留置 1、D5 远程唤醒、bMaxPower 2 mA 单位）；USB 2.0 §9.6.6 表 9-13（端点描述符）；USB 3.2 §9.6.3 表 9-23（SuperSpeed bMaxPower 8 mA 单位）；HID 1.11 附录 E.2–E.9（示例配置的全部字节）；libusb 1.0 API：libusb_interface_descriptor.extra | 以上数值均按官方规范原文核对，具体章节见画面。 |

## 规范核对表

画面里出现的每个数字、编码和时序都对到了规范原文；“—”表示教学示例或主机实现习惯（画面中已注明）。

| 画面说法 | 出处 | 原文要点 / 说明 |
|---|---|---|
| 示例配置 59 字节（0x3B）：配置 + 键盘接口 / HID / 端点 + 鼠标接口 / HID / 端点 | HID 1.11 附录 E.2–E.9 | 逐字节对照原表 Sample Value |
| 下一个描述符按返回的 bLength 定位；多出的字节忽略 | USB 2.0 §9.5 | the extra bytes are ignored by the host, but the next descriptor is located using the length returned rather than the length expected |
| 类描述符交错在它扩展的标准描述符之后 | USB 2.0 §9.5 | must be returned interleaved with standard descriptors … must follow a related standard descriptor they modify or extend |
| bmAttributes 0xA0：D7 保留须为 1、D5 远程唤醒 | USB 2.0 §9.6.3 表 9-10 | D7 is reserved and must be set to one for historical reasons |
| bMaxPower 0x32 × 2 mA = 100 mA；SuperSpeed 为 8 mA 单位 | USB 2.0 §9.6.3 表 9-10；USB 3.2 §9.6.3 表 9-23 | Expressed in 2 mA units … in 8 mA units when operating at Gen X speed |
| 端点 0x81 = IN 端点 1；bmAttributes 低 2 位 3 = 中断；wMaxPacketSize 8；bInterval 10 ms | USB 2.0 §9.6.6 表 9-13；HID 1.11 附录 E.5 / E.9 | Interval … Expressed in milliseconds |
| HID 描述符 0x21，报告描述符长度 0x3F = 63 / 0x32 = 50 | HID 1.11 附录 E.4 / E.8 | — |
| 代码与输出 | videos/code/walk_config.c、walk_config.expected、test.sh | cc -Wall -Wextra -Werror 编译；ASan/UBSan 下跑正常样例与 3 种坏输入，结果见 test.sh |
| libusb 把未识别的类描述符放在 extra / extra_length | libusb 1.0 API 文档（libusb_interface_descriptor） | 非 USB-IF 规范；以 libusb 官方文档为准 |

规范原文的官方下载地址见站点 [规范索引](https://usbtree.gumuhub.com/reference/specs/)。
