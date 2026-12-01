# UVC 探测与提交 · 旁白与字幕稿

> 视频 `10-uvc-probe` · 时长约 2:29 · 场景源码 [../scenes/s10_uvc_probe.py](../scenes/s10_uvc_probe.py) · 成品 `site/public/videos/10-uvc-probe.mp4`
> 字幕由场景运行时自动记录（`USBScene.say()`），改字幕请改场景源码后重新渲染，再运行 `python3 videos/tools/gen_scripts.py`。
> 旁白：azure · zh-CN-Xiaochen:DragonHDLatestNeural；朗读稿由 `tools/voiceover.py` 从字幕自动改写（下表只列与字幕不同的读法）。

## 内容简介

为什么同步视频接口要有零带宽的备用设置 0；48 字节探测 / 提交结构里主机填什么、设备填什么；SET_CUR(PROBE) → GET_CUR(PROBE) → SET_CUR(COMMIT) → SET_INTERFACE 的完整请求字节；载荷头的 FID、EOF、PTS、SCR、ERR、EOH。

## 旁白 / 字幕

| 时间 | 字幕 | 朗读稿（读法不同时） |
|---|---|---|
| 0:00 | UVC 探测与提交：摄像头和主机怎么谈好格式、帧率和总线带宽 |  |
| 0:07 | 同步传输要预留总线带宽，所以视频流接口准备了多个带宽不同的备用设置 |  |
| 0:14 | 规范要求：备用设置 0 是默认设置，不带同步端点，也就不占带宽 |  |
| 0:20 | 先谈好格式和帧率，设备算出每次最多传多少字节，主机再挑一个够用的备用设置 |  |
| 0:29 | 谈判用的是一个 48 字节的结构，探测控制和提交控制共用同一个格式 |  |
| 0:36 | 主机填前面这些：格式序号、帧序号、帧间隔。帧间隔以 100 纳秒为单位 |  |
| 0:44 | 每秒 30 帧，帧间隔就是 333333 | 每秒 30 帧，帧间隔就是三十三万三千三百三十三 |
| 0:49 | 设备填后面两个：一帧最多多少字节，以及一次载荷传输最多多少字节 |  |
| 0:59 | 第一步，主机把想要的参数写进探测控制：类请求设置当前值 |  |
| 1:06 | wValue 的高字节放控制选择子：1 是探测，2 是提交；wIndex 放视频流接口号 |  |
| 1:13 | 第二步，主机读回探测控制：设备把不支持的值改成最接近的，并填好最大载荷 |  |
| 1:21 | 第三步，把读回的这组值原样写进提交控制，设备真正切换到这组参数 |  |
| 1:28 | 最后选一个包长够用的备用设置，同步端点才开始出图像数据 |  |
| 1:35 | 如果带宽不够，设备会拒绝，主机就降低分辨率或帧率，从头再谈一次 |  |
| 1:43 | 每一次载荷传输都以一个头开始：第一个字节是头长度，第二个字节是标志位 |  |
| 1:50 | 0x8D 拆开：最低位帧标识是 1，有显示时间戳和源时钟参考，最高位表示头到此结束 | 十六进制 8 D 拆开：最低位帧标识是 1，有显示时间戳和源时钟参考，最高位表示头到此结束 |
| 1:59 | 最要紧的是帧标识：每开始新的一帧就翻转一次，主机靠它把载荷拼成完整的帧 |  |
| 2:07 | 结束标志可选；错误位置 1，表示这一块数据出了问题 |  |
| 2:14 | 记住顺序：先探测，再提交，最后选带宽；看抓包时，先找这三个请求 |  |
| 2:23 | 规范出处：UVC 1.5 §2.4.3（同步视频接口必须有零带宽的备用设置 0，且为默认）、§2.4.3.1（带宽选择）；UVC 1.5 §2.4.3.3 表 2-5 / 2-6（载荷头：bHeaderLength、FID/EOF/PTS/SCR/ERR/EOH，SCR 6 字节）；UVC 1.5 §4.3.1 表 4-74（wValue 高字节为控制选择子）、§4.3.1.1 表 4-75（探测 / 提交结构 48 字节）；UVC 1.5 表 4-76 / 4-77、§4.3.1.1.2 图 4-5；附录 A.8 表 A-8（请求码）、A.9.8 表 A-16（选择子 1 / 2） | 以上数值均按官方规范原文核对，具体章节见画面。 |

## 规范核对表

画面里出现的每个数字、编码和时序都对到了规范原文；“—”表示教学示例或主机实现习惯（画面中已注明）。

| 画面说法 | 出处 | 原文要点 / 说明 |
|---|---|---|
| 同步视频接口必须有零带宽的备用设置 0，且为默认，不含同步端点 | UVC 1.5 §2.4.3 | must incorporate a zero-bandwidth alternate setting … must be the default alternate setting (alternate setting zero) |
| 探测 / 提交结构 48 字节（UVC 1.5） | UVC 1.5 §4.3.1.1 表 4-75 | wLength 48；旧版本长度更短，主机须按设备的 bcdUVC 用对长度 |
| bmHint D0 = dwFrameInterval；bFormatIndex / bFrameIndex 从 1 开始 | UVC 1.5 表 4-75 | — |
| dwFrameInterval 单位 100 ns；30 帧/秒 → 333333（0x00051615） | UVC 1.5 表 4-75（单位） | 333333 为计算值：10⁷ / 30 取整 |
| dwMaxVideoFrameSize（偏移 18）、dwMaxPayloadTransferSize（偏移 22）由设备填写 | UVC 1.5 表 4-75 | This field is set by the device and read only from the host |
| SET_CUR 0x01、GET_CUR 0x81；VS_PROBE_CONTROL 0x01、VS_COMMIT_CONTROL 0x02 | UVC 1.5 附录 A.8 表 A-8、A.9.8 表 A-16 | — |
| wValue 高字节 = 控制选择子、低字节 0；wIndex = 接口号；bmRequestType 0x21 / 0xA1 | UVC 1.5 §4.3.1 表 4-74 | The wValue field specifies the Control Selector (CS) in the high byte |
| 21 01 00 01 01 00 30 00 等请求中视频流接口号取 1 | — | 教学示例：实际接口号以设备描述符为准 |
| 提交的值必须来自一次成功的 GET_CUR(PROBE) | UVC 1.5 表 4-77 | The field values must be the result of a successful VS_PROBE_CONTROL(GET_CUR) request |
| PROBE SET_CUR → GET_CUR → COMMIT SET_CUR → SET_INTERFACE；带宽不够回 STALL（Wrong State）后降参重谈 | UVC 1.5 §4.3.1.1.2 图 4-5 及失败示例 | — |
| 按 dwMaxPayloadTransferSize 挑包长够用的备用设置 | UVC 1.5 §2.4.3.1 | The host will use the bandwidth information to identify the optimal alternate interface（具体挑法为主机实现） |
| 载荷头：bHeaderLength、bmHeaderInfo D0 FID / D1 EOF / D2 PTS / D3 SCR / D4 载荷相关 / D5 STI / D6 ERR / D7 EOH；PTS 4 字节、SCR 6 字节 | UVC 1.5 §2.4.3.3 表 2-5 / 2-6 | — |
| 示例头 0C 8D：12 = 2 + 4 + 6 | — | 教学示例（按表 2-5 / 2-6 计算） |

规范原文的官方下载地址见站点 [规范索引](https://usbtree.gumuhub.com/reference/specs/)。
