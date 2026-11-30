---
name: usbtree-iterate
description: "对 USBTree 全站做一轮已核实的小改动。当用户要完善、健全或迭代知识树、图谱、学习看板、工具库、视频、音频课与播放器、海报、英文站、站点外观，或线上 https://usbtree.gumuhub.com 时使用。先复核再核实、实现并验证；上线由协调者在独立复核之后做。不要用它一次改完所有问题，不要复活 evolve 驱动，不要启动 EP-4 通信控制台。"
---

# USBTree 内部迭代

一次调用只做一轮：一个已经核实的小批次。不要在一个 PR 里改完所有问题，也不要开无限循环或上千轮自动驱动。不要在 `scripts/` 里再写驱动。写出本技能的那次变更只加入技能，不合并、不部署。

实现者做第 1–4 步，开出 PR，把通过验证的完整 40 位 HEAD 交给协调者，然后停下。协调者不改这个 SHA，先独立复核（亲自读该提交的 CI 日志），再做第 5 步。除下面写明要停的情况外，核实之后按建议直接做，不要停下来问。

必须先得到用户明确同意才能做的事：改写 git 历史或强推、删除数据、对外发送消息、付费。需要付费 SKU 的声音也停下来告诉用户。

## 范围

一轮里，下面用得上的都要看：

- 知识树正文、`graph/`、学习看板与测验、工具库、视频、音频课与播放器、海报
- `i18n/en/` 与站点 `/en/`
- 站点外观，以及 iPhone 上的 Safari（维护者用 iPhone 15 Pro Safari，含无痕；版面约 393×852 CSS 像素）
- `bash tools/validate.sh`、站点构建和链接检查
- 线上 <https://usbtree.gumuhub.com> 的中文和英文

[usb-labs](https://github.com/tangjianfang/usb-labs) 只在发现涉及本仓库真正发布的实验室页时才动：`site/content/labs/`、`site/data/labs.yaml`、线上 `/labs/`。不要从本技能启动 EP-4，也不要做 usb-labs 的工程师通信控制台（见 [epics](../../docs/epics.md)）。

不要复活 [evolve 日志](../../docs/evolve-log.md)。状态是 2026-09-10 终止，指针作废，脚本在 `scripts/retired/`。轮次记在 [迭代记录](../../docs/iterate-log.md)。某一项的状态变了，就改 [路线图](../../docs/platform-roadmap.md) 第 5 节「正在进行的工作」。

## 1. 复核

找出真实问题，或提出功能。下面每一项，用得上的都要看：

- 线上中文站和 `/en/`
- [platform-roadmap.md](../../docs/platform-roadmap.md) 与 [epics.md](../../docs/epics.md)
- 本仓库未关闭的 issue
- [COVERAGE.md](../../COVERAGE.md) 和正文里的 `待核实` 标记
- `bash tools/validate.sh`，以及 `cd site && npm ci && npm run build` 的链接检查
- iPhone 宽度和 iOS Safari（播放器拖动、缓存、无痕）
- 播放器、音频课、学习看板的界面
- 用户最近的反馈

每条标成缺陷或功能，并带证据：URL、文件、截图说明、命令输出或规范章节。没有证据的不算。不要顺手扩大成新的专题专辑、新的发布平台，或付费的 Azure SKU，除非用户这次明确要求。

一轮只带走能放进一个小 PR 的批次。先收已复现的缺陷。其余核实过的条目记下来，留给后面的轮次。不要改别人已经打开的 PR 分支。

## 2. 核实

缺陷要复现。功能要确认现在确实没有，并且路线图、用户要求或明显的产品缺口说明它该有。核实不了的丢掉，记一笔原因。

规范数字必须和本库已有的 USB-IF / Bluetooth SIG / 平台引用一致，或从本地规范缓存用 `bash tools/spec_extract.sh` 抽出来。对不上就标 `待核实`，不要编。下面这些已经锁定，不要改写：

| 事实 | 出处 |
|---|---|
| TATTDB ≥ 100 ms | USB 2.0 §7.1.7.3 Fig 7-29 |
| PING 的响应是 ACK 或 NAK，不是 NYET | USB 2.0 §5.8.4 / §8.5.1 |
| 数据载荷 LS ≤8 / FS ≤1023 / HS ≤1024 | USB 2.0 §8.4.4 |
| `wMaxPacketSize` 的 bit 12–11 同时用于高速同步和高速中断；附加事务 0/1/2 = 每微帧 1/2/3 次 | USB 2.0 §9.6.6 / §5.7.4 |
| 位填充从 SYNC 的最后一个 1 算到 PID 和 CRC，EOP 不填充。CRC 末尾若已连续 6 个 1，填充的 0 插在 CRC 之后、EOP 之前 | USB 2.0 §7.1.9 / §8.3.5 |
| `tPPSRequest` 最大 10 s。`tPPSTimeout` 最小 12.0 / 典型 13.5 / 最大 15.0 s。不要把 `tSenderResponse` 当成保活窗口 | PD R3.3 Table 7.10 |
| Setup `bmRequestType`：D6–D5 是类型，D4–D0 是接收者。00000 设备，00001 接口，00010 端点，00011 其他，00100–11111 保留 | USB 2.0 Setup |
| Type-C `tCCDebounce` ≈100–200 ms | Type-C Table 4-34 |

范围用连接号 `–`（U+2013），不要用 `~`（Markdown 会当成删除线）。

## 3. 实现

知识写在仓库目录里，不要只放进一个 zip。图沿用现有的 mermaid 或 SVG：节点标签用英文；已经有中文 `caption` 和 `caption_en` 的地方两处一起写，不要新造图注格式。

不要削弱 `tools/validate.sh` 的编号。第 16 项保持 `python3 tools/check_en_locale.py`。第 17 项保持 `tools/audio-course/course.py validate`。不要削弱 `tools/audio-course/validate.py` 里的 `_check_measured`，也不要削弱英文站检查（不要靠扩大 `tools/en-locale-fallbacks.txt` 把漏译藏起来）。英文界面另见 [en-locale-visible-zh](../en-locale-visible-zh/SKILL.md)。改了 README 里的统计句时跑 `python3 tools/gen_stats.py --check`，不要另造篇数。

不要提交规范 PDF 或 ZIP。不要把密钥打进日志、命令行或提交说明。不要改 Azure 语音资源：资源名 `usbtree-speech`，SKU SpeechServices F0，区域 `southeastasia`。中文声音锁定 `zh-CN-Xiaochen:DragonHDLatestNeural`。英文课程和站点朗读只用标准神经语音 `en-US-AvaMultilingualNeural`，不要用 Dragon HD、Omni 或 Flash。若某把声音必须付费 SKU，停下来告诉用户。

不要重新合成已经在库里的《USB 基础入门》中文 mp3（`site/public/audio-courses/usb-beginner/` 下 `01-core-map` 到 `06-core-enum` 的 `audio.mp3`）。不要自动上传到喜马拉雅或短视频平台。

英文课程音频目前优先级最低（用户，2026-11-30）。一轮不要被它堵住。尚未生成的英文课：没有假 SRT、没有静音 mp3、没有 `<audio>`，是合法状态。

站点媒体 URL 不加语言前缀：`/img`、`/audio`、`/assets`、`/audio-courses/...`。不要写成 `/en/audio-courses/` 或 `/en/img/`。若有英文课程文件，路径是 `/audio-courses/<course>/<ep>/en/audio.mp3`。Pages 单文件上限 25 MiB。不要把 WAV 或 `vertical.mp4` 放上网站。Cloudflare Pages 只动项目 `usbtree`。

## 4. 验证

实现者在自己的 HEAD 上做完这些，再把完整 40 位 SHA 交给协调者：

1. `bash tools/validate.sh` 为 17/17。
2. `cd site && npm ci && npm run build` 成功，断链为 0（`npm run check`，以及站点工作流里的检查）。
3. 亲自读这个 PR HEAD 上的 CI 日志（`.github/workflows/validate.yml` 与 `.github/workflows/site.yml`）。绿勾必须属于这一个 SHA。
4. 改动在窄屏和中英两种语言上能看见的地方都要看。播放器、缓存、无痕相关的改动，按 iPhone 15 Pro Safari 的行为核对。
5. 若树里仍有入门中文课的 mp3，`sha1sum site/public/audio-courses/usb-beginner/*/audio.mp3` 与本轮开始时一致。
6. 原来的缺陷按修复后的步骤走一遍，或把功能演示出来。

有一项不过，就不要请协调者部署。

## 5. 上线部署

只由协调者做，并且只在独立复核了那个 40 位 HEAD 之后。实现者不合并、不部署。

1. 确认 PR HEAD 仍是复核过的那 40 位，中途没有新提交。Squash-merge 这一个 PR。不要强推，不要改写已经推送的提交。
2. 从 `main` 上的这个合并提交部署，不要从 PR 分支部署。在该提交上执行：

```bash
cd site && npm ci && npm run build
npx wrangler@4 pages deploy dist --project-name=usbtree --branch=main
```

`dist` 与 `.github/workflows/site.yml`、`site/README.md` 相同。构建会把合并提交的 7 位短 SHA 写进 `/version.json`（`site/scripts/build-info.mjs` 的 `sha`、`time`、`iso`）。

3. 清 Cloudflare 缓存。前缀只写主机，请求体是 `{"prefixes":["usbtree.gumuhub.com/"]}`。不要写成 `https://usbtree.gumuhub.com/`，那会得到错误 1119。不要把 API token 打出来。
4. 用浏览器 User-Agent 核对线上。裸的 Python urllib 会收到 403。`/version.json` 的 `sha` 等于该合并提交的 `git rev-parse --short=7`。`/` 与 `/en/` 上的构建号是同一个 SHA。`/en/version.json` 不是一份版本文件。改过的页面在两种语言下都打开。
5. 给用户一份中文报告，标题用下面这四个字。

### 最终结果

发现了什么、核实后留下或丢弃了什么、合入了什么、线上短 SHA、Asia/Shanghai 时间。不要把「PR 已开」「CI 已绿」或「还在等」写成结果。

线上核对失败就不要报成功。用新的提交向前修，或重新部署上一个已知良好的 `main` 构建。不要强推，不要修改已经推送的合并提交。

## 记录

实现者在 PR 里给 [迭代记录](../../docs/iterate-log.md) 追加一行：发现、核实后留下或丢弃的项、核实过的 40 位 HEAD。协调者在「最终结果」里写上线上短 SHA 和 Asia/Shanghai 时间，并把这两项补进同一行。补记若要进仓库，单独一个只改这份日志的提交，不要为了它重新部署，也不要强推。线上 SHA 以 `/version.json` 为准。

## 回退

核实失败的条目丢掉并记下来，不实现。一整轮全部丢弃时，只更新迭代记录，不开空 PR，不部署。
