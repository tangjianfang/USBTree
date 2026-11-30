---
name: usb-audio-course
description: 把 USBTree 知识库改写成带字幕的中文口语课，并生成封面、上传文本包和网站播放器数据。当用户要新增音频课、改口播稿、做合成前的 dry-run、在有 Azure 密钥的机器上合成、或检查播放器数据是否和稿子一致时使用。不要用它自动上传到喜马拉雅或任何平台，也不要改 Azure 语音资源或声音名。
---

# USB 音频课

口语课，不是把知识库文章从头念一遍。表、图和代码改成能听懂的话。关键数字必须能回到本库正文或正文已经引用的规范章节；对不上的标 `待核实`，口播不念。

现成的一门是 [《USB 基础入门》](../../audio-courses/usb-beginner/course.yaml)：通用基础路线前六个模块，顺序跟 [curriculum.yaml](../../site/data/learn/curriculum.yaml) 里 `tracks.general` 的开头一致。

工具入口：[tools/audio-course/course.py](../../tools/audio-course/course.py)。

## 0. 动手之前

- 合成只在另一台已经放好 `~/.azure-speech/env` 的机器上做。本仓库的检查、`--dry-run` 和 `export` 不需要密钥。
- 密钥文件只给当前用户读。脚本读到密钥后不会打印它。
- 中文声音锁定：`zh-CN-Xiaochen:DragonHDLatestNeural`，区域 `southeastasia`，资源保持 Speech F0。不要改成 Dragon HD Omni、Flash，也不要升付费 SKU。
- 英文声音锁定：`en-US-AvaMultilingualNeural`（标准神经语音，F0 可用）。区域仍是 `southeastasia`，不换资源。不要用 Dragon HD、Omni 或 Flash 去读英文。英文稿放在 `en/episodes/`，文件名与中文集相同。网页文件在 `/audio-courses/<课>/<集>/en/audio.mp3`，不要放到 `/en/audio-courses/`。英文界面没有英文 MP3 时不要改播中文。合成英文：`python3 tools/audio-course/course.py synth <课程 id> --lang en`。
- Dragon HD 没有 WordBoundary。字幕时间只能来自每一句 PCM 的采样数，再加上插入的静音。因此一句口播就是一条字幕，写的时候就拆到手机上一行能读完（不超过 42 个码位）。
- 需要 `ffmpeg`、`ffprobe`。封面需要 `cairosvg` 和文泉驿微米黑或 Noto Sans CJK。
- 不要提交静音或占位 MP3。不要把 WAV 放到网页上。不要把视频成片放进音频课目录或网站包。
- F0 大约每分钟 20 次 REST，不能批处理。神经语音大约每月 50 万字符。合成前看 dry-run 的占比，到 80% 会警告。

## 1. 从课程表选课

1. 打开 `site/data/learn/curriculum.yaml`，选定一条 `tracks`。
2. 复制 `audio-courses/usb-beginner/` 成新目录，改 `course.yaml` 的 `id`、`track_id`、`modules`。
3. `modules` 必须是该路线里连续的一段，顺序与路线一致。一个模块可以连续拆成多集：`modules` 仍写不重复的那一段，各集的 `module` 按这段顺序重复，不能跳过，也不能回头。
4. 文件名 `速查表` 或路径含 `tech-doc/` 的课文放进该集的 `shownotes_only`，不单独成集。
5. 专辑简介至少 50 字，并写明人工智能语音合成。分集标题不超过 40 字，用「第01集」起头。

以后要加课，就再走这一步：通用基础路线剩下的模块、HID 路线、Type-C/PD 路线，都是新的 `course.yaml`，不是把这一张专辑无限加长。

## 2. 收集课文

`python3 tools/audio-course/course.py gather <课程 id>`

它按模块列出课文，去掉知识树导航样板，并把 Mermaid 收成一句「图，口播时改述」。速查表和 tech-doc 标成节目备注。

## 3. 写口播

每集一个 Markdown，结构固定：

- frontmatter：`id`、`module`、`title`、`cover`、`sources`、可选 `shownotes_only`
- `## 口播`：`### 片头`、`### 你将学到`、若干 `### 章节：…`、`### 回顾`、`### 下集预告`
- 句子是 `- ` 列表。一行就是一条字幕，也是一次合成请求。
- 要在讲到某一句时出流程图，就在那一句上面放一个 `diagram` 围栏。它不进字幕，也不进 SRT。网页播放器从这一句开始显示，直到下一张图。节点和边的标签用英文，好让英文页也能画；中文说明只写 `caption`，并给 `caption_en`。颜色用 `docs/diagram-style.md` 的 classDef。不要画装饰性位图，不要把规范里没有的数字写进图。

```diagram
caption: 一台主机，经集线器接到设备
caption_en: One host, through a hub, to devices
mermaid: |
  flowchart TB
    H["Host"]:::host
    Hub["Hub"]:::hw
    D["Device"]:::device
    H --> Hub --> D
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```
- 需要特殊读法时，在下一行缩进写 `朗读：`。这一行不再套读音规则。
- `## 规范核对表`：四列「说法 / 出处 / 要点 / 状态」
- `## 节目备注`：给人看的出处链接

片头第一句要说明这是人工智能语音合成。数字范围用连接号 `–`，不要用 `~`（Markdown 会把它当删除线）。

英文稿用同样的结构，标题可以写成英文：`## Script`、`### Opening`、`### You will learn`、`### Chapter: …`、`### Recap`、`### Next`，核对表用 `## Spec check`，备注用 `## Show notes`。第一句要说明声音是 Azure Ava，是合成语音，不是真人。一句英文不超过 96 个码位。节点标签保持英文。英文页在配音生成之后可以显示这些英文字幕。

读音规则在 `tools/audio-course/spoken.py`，从 `tools/gen_tts.py` 的 `spoken()` 和 `videos/tools/voiceover.py` 复制而来。不要改那两个原文件。

## 4. 核对事实

状态只许三个：

| 状态 | 什么时候用 |
|---|---|
| 已核对 | 说法能对上库内已有的规范章节 |
| 知识树 | 课文写了，但库里没有规范章节号。可以念，不要自己编章节号 |
| `待核实` | 对不上。要点里写「口播不念」，口播正文也不许出现 `待核实` |

《USB 基础入门》里必须保持的事实：TATTDB 至少 100 ms（USB 2.0 §7.1.7.3 Fig 7-29）；PING 的回答是 ACK 或 NAK，不是 NYET；数据载荷低速最多 8、全速最多 1023、高速最多 1024（§8.4.4）；`wMaxPacketSize` 的 bit12–11 同时用于高速同步和高速中断（§9.6.6、§5.7.4）；位填充从 SYNC 最后一个 1 计到 PID 和 CRC，EOP 不填充；CRC 末尾若已连续 6 个 1，填充的 0 插在 CRC 之后、EOP 之前（§7.1.9、§8.3.5）；Setup 接收者 00000 设备、00001 接口、00010 端点、00011 其他，00100–11111 保留。

不要念这些：知识树篇数、复位后 10 ms 的固件时限、推算出来的 PID 整字节、全速帧 12500 个位时间、已经勘误的 Chirp 旧数字。

## 5. 合成前估算

```bash
python3 tools/audio-course/course.py self-test
python3 tools/audio-course/course.py --dry-run usb-beginner
```

输出每集的句子数、朗读稿字数、估算分钟（口播加停顿）、估算的 F0 REST 次数。语速默认 4.2 字/秒，只是估算。第一次真实合成后，用实测句长改 `course.yaml` 的 `chars_per_sec`。

这一步不调用 Azure。

## 6. 逐句合成

只在有密钥的机器上：

```bash
python3 tools/audio-course/course.py synth usb-beginner
python3 tools/audio-course/course.py synth usb-beginner --episode 01-core-map
```

优先请求 `riff-48khz-16bit-mono-pcm`。若这个格式或这把声音返回 HTTP 400、401 或 403，改用 `riff-24khz-16bit-mono-pcm`（与 `gen_tts.py` 相同），并把结果写进该集的 `synth-format.json`。不要为此换声音或换 SKU。

`course.yaml` 里的 `format_status: preferred-not-yet-tried` 表示 48 kHz 还没对这把声音试过。试过之后改成实际采用的格式。

缓存目录是 `~/.cache/usbtree-audio-course`。请求之间按 F0 的每分钟 20 次留出间隔。同一句在缓存命中时不重复计费。

## 7. 串成一集

合成器在句与句之间、章与章之间插入 `course.yaml` 的 `gaps`（片头前、句间、章间、片尾）。时间轴是这些静音加上每句 PCM 的时长。没有词级时间戳。

WAV 母带写到 `audio-courses/<id>/masters/`，已 gitignore。

## 8. 导出成品

`python3 tools/audio-course/course.py export <课程 id>` 在没有音频时也可以跑。它会：

- 光栅化正方形封面：1400 与 960，PNG 入库，小于 3 MB。深色底 `#0e1116`，青色 `#0f766e` / `#2dd4bf`。不要二维码、微信号或「精品」角标。
- 写 `publish/` 里的专辑简介、上传清单、每集文稿和简介。
- 尚无音频时写 `timing.json`，`start`/`end` 为 null。不写假的 SRT。
- 图写进播放器数据，也写进该集 `文稿.md` 对应章节。SRT、VTT、LRC 仍然只是句子。
- 打一个不含音频的 `album-text.zip`。整张专辑的 128 kbps 音频包会超过网页单文件上限，不要放到 Pages。
- 若单集已合成且低于 24 MiB，把 `audio.mp3` 和字幕复制到 `site/public/audio-courses/`。
- 更新 `site/src/data/audio-courses/catalog.json`。播放器数据不含朗读稿。

编码：平台和网页优先同一条 CBR 128 kbps，`-write_xing 0`，ID3v2，艺人 USBTree。超过 24 MiB 时网页改 96 kbps，再不行 64 kbps。若 iPhone Safari 拖动不准，再退到 `gen_tts.py` 用过的做法：24 kHz、40 kbps，并同时加 `-write_xing 0` 和 `-id3v2_version 0`。

标签：建议 USB、硬件、计算机、协议、入门。官方帮助常见说法是每张专辑最多 5 个标签、每个不超过 8 个汉字；另有第三方写成 10 个、15 个汉字。两条都未在这次打开表单复核，上传时以眼前的表单为准。

## 9. 检查

```bash
python3 tools/audio-course/course.py validate usb-beginner
```

检查口播、核对表、标题长度、人工智能声明、封面尺寸、字幕长度、播放器数据和稿子的哈希是否一致。已有 MP3 时再对 ffprobe 时长和最后一条字幕，并拒绝平均音量过低的占位文件。没有音频、且没有假字幕，是合法的「待生成」状态。

`tools/validate.sh` 的第 17 项会跑这一检查，而且不带课程 id，所以 `audio-courses/` 里的每一门都会查，并要求 `catalog.json`、首页分组和英文专辑文案是同一组课。第 16 项仍是英文站可见中文扫描，不要改它的编号，也不要放宽它。

## 10. 网站播放器

导出之后：

```bash
cd site && npm run build
python3 scripts/check_links.py dist
```

播放器在 `/audio-courses/` 和 `/audio-courses/usb-beginner/`。英文站是 `/en/audio-courses/…`。那边的控件、下载和状态都是英文，不把中文口播、节目备注或核对表印在页面上，只链回中文页。配音未生成时不渲染 `<audio>`。

`site/src/learn/locale.ts` 的 `withLocale`，以及 `site/scripts/prepare.mjs` 的 `prefixHref`，都按扩展名跳过 mp3、wav、srt、lrc，避免英文站把这些文件改写成 `/en/audio-courses/…`。HTML 页面本身仍要加 `/en` 前缀。

不要自动上传。`export` 和 `synth` 都不会登录任何平台。
