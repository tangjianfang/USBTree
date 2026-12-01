# videos/ · USBTree 代码视频

用 [Manim Community Edition](https://www.manim.community/)（Python）把核心知识点写成动画。每个视频都是一份可读、可改、可复现的源码：画面里的数值、时序和字节都按官方规范原文核对，片尾列出章节号；只有主机实现差异（例如“先读 64 字节”）会在字幕里注明“非规范要求”。每个视频都配有中文旁白（Azure AI Speech · zh-CN-Xiaochen:DragonHDLatestNeural），字幕烧录在画面里，与旁白逐句同步。

在线观看：<https://usbtree.gumuhub.com/videos/>（也嵌在对应的知识树正文里）。

| # | 视频 | 场景源码 | 旁白 / 字幕稿 | 嵌入页面 |
|---|---|---|---|---|
| 01 | USB 枚举全过程 | [scenes/s01_enumeration.py](scenes/s01_enumeration.py) | [scripts/01-enumeration.md](scripts/01-enumeration.md) | [08-枚举流程与标准请求](../10-树干-USB核心/08-枚举流程与标准请求.md) |
| 02 | 包、事务与数据切换 | [scenes/s02_packets.py](scenes/s02_packets.py) | [scripts/02-packets.md](scripts/02-packets.md) | [05-包格式与事务](../10-树干-USB核心/05-包格式与事务.md) |
| 03 | 四种传输类型与帧调度 | [scenes/s03_transfers.py](scenes/s03_transfers.py) | [scripts/03-transfers.md](scripts/03-transfers.md) | [06-四种传输类型](../10-树干-USB核心/06-四种传输类型.md)、[13-总线带宽与调度计算](../10-树干-USB核心/13-总线带宽与调度计算.md) |
| 04 | HID 报告描述符解析 | [scenes/s04_hid_report.py](scenes/s04_hid_report.py) | [scripts/04-hid-report.md](scripts/04-hid-report.md) | [02-报告描述符与Item编码](../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md)、[06-鼠标详解](../20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md) |
| 05 | Type-C CC 检测与 PD 协商 | [scenes/s05_typec_pd.py](scenes/s05_typec_pd.py) | [scripts/05-typec-pd.md](scripts/05-typec-pd.md) | [04-USBPD协议](../30-枝干-接口与供电/04-USBPD协议.md)、[02-USBType-C详解](../30-枝干-接口与供电/02-USBType-C详解.md) |
| 06 | NRZI 编码与位填充 | [scenes/s06_nrzi.py](scenes/s06_nrzi.py) | [scripts/06-nrzi.md](scripts/06-nrzi.md) | [04-信号编码与比特流](../10-树干-USB核心/04-信号编码与比特流.md) |
| 07 | 控制传输与 SETUP 包 | [scenes/s07_control_setup.py](scenes/s07_control_setup.py) | [scripts/07-control-setup.md](scripts/07-control-setup.md) | [08-枚举流程与标准请求](../10-树干-USB核心/08-枚举流程与标准请求.md) |
| 08 | 动手写：遍历配置描述符 | [scenes/s08_config_walk.py](scenes/s08_config_walk.py) · C 源码与测试 [code/](code/) | [scripts/08-config-walk.md](scripts/08-config-walk.md) | [07-描述符详解](../10-树干-USB核心/07-描述符详解.md) |
| 09 | xHCI：TRB 环、门铃与事件 | [scenes/s09_xhci_rings.py](scenes/s09_xhci_rings.py) | [scripts/09-xhci-rings.md](scripts/09-xhci-rings.md) | [01-主机控制器栈全景](../60-枝干-主机侧与实现/01-主机控制器栈全景.md) |
| 10 | UVC 探测与提交 | [scenes/s10_uvc_probe.py](scenes/s10_uvc_probe.py) | [scripts/10-uvc-probe.md](scripts/10-uvc-probe.md) | [00-UVC详解](../20-枝干-设备类协议/Video-UVC/00-UVC详解.md) |
| 11 | BLE HOGP：蓝牙键鼠的 HID | [scenes/s11_ble_hogp.py](scenes/s11_ble_hogp.py) | [scripts/11-ble-hogp.md](scripts/11-ble-hogp.md) | [07-HOGP-HIDoverGATT](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md)、[10-HID跨传输I2C与BLE](../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md) |

## 目录

```
videos/
├── videos.yaml        视频清单：id、分组、学习顺序、场景类、封面时间、嵌入页面、摘要、规范出处（render.sh、publish.sh 与站点共用）
├── usbstyle.py        共享样式：配色（与站点深色主题一致）、字体、字幕条、章节标签、片头片尾、时序图 / 状态条组件
├── scenes/            每个主题一个场景文件
├── code/              视频里出现的真实代码（08 集的 walk_config.c）、期望输出与 test.sh（编译 + ASan/UBSan + 坏输入）
├── scripts/           每个视频的旁白 / 字幕稿与规范核对表
├── render.sh          旁白合成 + 渲染 + 混音 + 压缩 + 封面 + 字幕 → site/public/videos/，并生成发布包
├── publish.sh         只从已有 16:9 母版生成短视频发布包（不重渲染、不重新配音）
├── cues2vtt.py        场景运行时记录的字幕时间轴 → WebVTT；汇总 manifest.json
├── tools/voiceover.py 字幕 → 朗读稿 → 逐句 TTS → 时长表；按最终时间轴混音、loudnorm、AAC
├── tools/publish_kit.py  竖版画面、封面、各平台文案
├── voice/timing/      每个视频的旁白时长表（入库，场景据此放慢画面）
├── publish/<id>/      短视频发布包（入库）：vertical.mp4、两张封面、文案.md
├── requirements.txt
└── out/               中间产物（gitignore）
```

成品放在 `site/public/videos/<id>.{mp4,png,thumb.jpg,vtt}` 与 `manifest.json`，**随仓库提交**，站点构建时原样发布，CI 不需要渲染。

## 渲染

```bash
# Debian / Ubuntu
sudo apt-get install -y ffmpeg fonts-noto-cjk libcairo2-dev libpango1.0-dev pkg-config
python3 -m venv .venv && . .venv/bin/activate
pip install -r videos/requirements.txt

videos/render.sh                         # 全部（1920×1080 · 30 fps · H.264 CRF 30），并写发布包
videos/render.sh 05-typec-pd             # 只渲染一个
QUALITY=draft videos/render.sh 02-packets  # 480p 草稿，输出到 videos/out/，不覆盖站点文件，也不做发布包
PUBLISH=0 videos/render.sh 01-enumeration  # 正式渲染，但跳过短视频发布包
WEBM=1 videos/render.sh                  # 额外生成 VP9 WebM（默认不生成，站点只用 MP4）
NARRATION=0 videos/render.sh             # 无声版（按阅读速度的原时间轴）
```

- 不需要 LaTeX：文字全部用 `Text` / `MarkupText`（Pango）渲染。中文字体 Noto Sans CJK SC；等宽字体 JetBrains Mono，缺失时 Pango 会自动回退。
- 每个视频目标 2–5 MB（上限 8 MB）。超了就调高 `CRF`（如 `CRF=32 videos/render.sh …`）。
- 字幕：`USBScene.say()` 在切换底部字幕时记录时间，渲染结束写出 `out/<id>.cues.json`，`render.sh` 再转成 WebVTT。画面里已经烧录了字幕，站点**不挂** `<track>`（否则 iOS Safari 等会再叠一层字幕）；`.vtt` 只用来生成 `/videos/` 页的「字幕全文」。

## 旁白

声音在 `videos.yaml` 顶部的 `voice:` 段配置，换声音或换引擎只改这里，再跑一次 `videos/render.sh`：

```yaml
voice:
  engine: azure                               # 或 edge-tts（免费、无需密钥，可用 zh-CN-XiaoxiaoNeural 等）
  name: zh-CN-Xiaochen:DragonHDLatestNeural   # 如 zh-CN-Yunfan:DragonHDLatestNeural、zh-CN-YunyangNeural
  rate: "+0%"                                 # 建议 -5% ～ +5%
  style: ""                                   # 仅普通神经语音，如 YunyangNeural 的 narration-professional
  region: southeastasia                       # Dragon HD 语音需选有 HD 的区域（如 southeastasia、eastus）
```

- 流程：干跑场景拿字幕 → `tools/voiceover.py tts` 把每句字幕改写成朗读稿（`ms`→毫秒、`D+`→D 正、驼峰字段名拆词、位串逐位读等，规则在脚本里）并逐句合成，写 `voice/timing/<id>.json` → 正式渲染时 `USBScene.hold()` 让每条字幕停留到「开口延迟 0.25 s + 旁白时长 + 0.45 s」→ `voiceover.py mix` 按最终字幕时间轴摆放每句旁白，两遍 `loudnorm` 到 −16 LUFS（真峰值 −2 dBTP），AAC 48 kHz 128 kbps。**不压缩语速**：念得慢，画面就等。
- 片尾「规范出处」不逐条朗读，改读“以上数值均按官方规范原文核对，具体章节见画面”。
- 调读法：`python3 videos/tools/voiceover.py say "字幕原文"` 打印朗读稿；整句改写放在脚本的 `EXACT` 表。
- azure 引擎：需要一个 Speech 资源（`az cognitiveservices account create --kind SpeechServices --sku F0 …`，F0 每月 50 万字符免费，11 个视频一次约 1 万计费字符）。密钥写到 `~/.azure-speech/env`（`AZURE_SPEECH_KEY=…`、`AZURE_SPEECH_REGION=…`，`chmod 600`，**不要入库**），或用同名环境变量。没有密钥的贡献者把 `engine` 改成 `edge-tts` 即可，但时长会变，画面时间轴随之重排。
- 合成缓存在 `out/voice/`（gitignore）；同一句话、同一声音不会重复请求。
- 发布到站点：渲染后提交 `site/public/videos/` 的改动，站点按 [site/README.md](../site/README.md) 构建 / 部署。竖版不要放进 `site/public/`。

## 新增一个视频

站点首页和 `/videos/` 只读取「清单里有、并且 `site/public/videos/<id>.mp4` 已经存在」的条目。加一集就是改清单再渲染，不用改页面模板。

1. 在 `scenes/` 新建 `sNN_xxx.py`，继承 `usbstyle.USBScene`，设好 `TITLE` / `SLUG`；用 `intro()`、`chapter()`、`say()`、`outro([...出处])` 组织画面。
2. 在 `videos.yaml` 的 `videos:` 加一条。`pages` 写要嵌入的知识树正文（仓库相对路径），`specs` 写规范章节，`group` 用已有分组或在 `groups:` 里加一组，`order` 填下一个学习顺序，`short`（≤16 字）、`hook`（封面一句）、`tags`（话题，不要带 `#`）给短视频发布包用。
3. `QUALITY=draft videos/render.sh <id>` 看草稿（含旁白），用 ffmpeg 抽帧检查重叠、裁切、缺字（豆腐块）；没问题再正式渲染。正式渲染结束会调用 `publish.sh`。
4. 在 `scripts/` 写旁白稿和“规范核对表”，每个数字都要能对到规范原文的章节 / 表号；查不到的标 **待核实**。
5. 画面里出现代码时，代码放进 `code/`，场景从文件读取（不要在场景里另抄一份），并配一个能在 CI 外单独跑的 `test.sh`：画面里的代码和输出就是测试过的那一份。
6. 每条字幕里中文字数不少于拉丁字母数，否则 `voiceover.py` 会按句切到英文声音；字节串、十六进制和缩写的读法写进 `EXACT` 表，不要改通用规则（会改变已有成片的读法和时长）。

## 短视频发布包

母版是 16:9，字幕烧在画面底部。短视频平台要 9:16。不要把横版黑边一垫就传，也不要在竖版上再叠一层字幕。

```bash
videos/publish.sh                    # 清单里每一个已有母版
videos/publish.sh 01-enumeration     # 只做一集
```

依赖 ffmpeg、Pillow（`python3-pil` 或 `pip install pillow`）和中文字体（`fonts-noto-cjk`）。不需要 Manim，也不需要 Azure 密钥：它只读 `site/public/videos/<id>.mp4` 和同名 `.vtt`。

每一集写到 `videos/publish/<id>/`（入库，不进 `site/public/`，避免 Pages 体积翻倍）：

| 文件 | 用途 |
|---|---|
| `vertical.mp4` | 1080×1920，H.264 + AAC。底部字幕条已裁掉，按 WebVTT 在画面下方重写一行更大的字幕，落在平台按钮和底部文案上面 |
| `cover-9x16.jpg` | 抖音、视频号、B站、YouTube Shorts 的封面 |
| `cover-3x4.jpg` | 小红书常用的 3:4 封面 |
| `文案.md` | 各平台可直接粘贴的标题、正文、话题，链到配套文章和 `https://usbtree.gumuhub.com/videos/#<id>` |
| `kit.json` | 时长、分辨率、体积和同一份文案 |

文案只复述该集摘要和 `videos.yaml` 里的规范出处，不写互动引导。字数超过平台常见上限时命令会失败，不会截成半句。片尾「规范出处」在竖版字幕里收成「规范出处见画面」，章节仍留在画面上。

上传时用竖版 MP4，按平台选封面，打开 `文案.md` 复制对应代码块。不要再打开平台自动字幕。

## 计划中的主题

下面这些还没有成片。站点不展示，也不要做成「即将上线」的空卡片。做成片时按上面的「新增一个视频」走。

| 主题 | 可能对上的正文 |
|---|---|
| LTSSM | USB 3.x 链路训练 |

## 许可

视频与脚本遵循本仓库的 MIT 许可证（见 [LICENSE](../LICENSE)）。
