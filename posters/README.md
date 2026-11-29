# posters/ · USB 整体架构图（海报与壁纸）

一份数据模型生成全部尺寸：A4 / A3 / A2 / A1 横版海报，信息颗粒度随纸张递增；另有手机与桌面高清壁纸（浅色 / 深色）。站点页面：<https://usbtree.gumuhub.com/posters/>。

| 文件 | 作用 |
|---|---|
| `usb-architecture.yaml` | **唯一数据源**。卡片、区块、条目都带 `lvl`（1–4）；`src` 写本库出处文章 |
| `gen.py` | 排版引擎：按目标尺寸搜索栏数与字号（最小字号有下限），瀑布流排卡片，输出自包含 SVG（真实 `<text>` + 内嵌 Noto Sans CJK SC 子集） |
| `render.mjs` | 无头 Chrome：SVG → PDF（按 mm 定页面尺寸、嵌入字体）/ PNG（像素精确） |
| `postprocess.py` | 壁纸 PNG 调色板压缩、站点 WebP 预览、`manifest.json`；`--extra` 时额外输出 150 dpi PNG 与转曲 SVG |
| `build.sh` | 串起以上步骤，产物写到 `site/public/posters/` |
| `svgo.config.cjs` | 保守压缩：保留文字、样式与 viewBox |

## 颗粒度

| 级别 | 纸张 | 在上一级基础上增加 |
|---|---|---|
| L1 概览 | A4 | 分层模型、拓扑、速率与版本、Type-C、PD 功率范围、四种传输、设备类、主机软件栈 |
| L2 协议要素 | A3 | 包与事务、状态与枚举、描述符层级、SuperSpeed、USB4 隧道、PD 契约、BC 1.2、固件栈、用户态框架 |
| L3 格式与软件栈 | A2 | 包字段、PD 消息头、LTSSM、标准请求、类结构、Windows / Linux / macOS 驱动栈、电源管理 |
| L4 工程细节 | A1 | Rp/Rd 表与 CC 时序、PD 定时器、最大包长、PID 与 CRC、Setup 字段、链路层包、BLE / HOGP、工具与调试 |

壁纸：手机竖屏 1179×2556（iPhone 15 Pro / 16）与 1170×2532 只放分层模型、拓扑和设备类，顶部留出时钟区；1920×1080 用 L1，2560×1440 与 3840×2160 用 L2，5120×2880 用 L3。

## 规则

- 内容只取自本库文章（文章再溯源到官方规范）；查不到原文依据的不写，有疑问的标「待核实」。
- 改内容只改 YAML。新增条目时选好 `lvl`，所有尺寸会自动重排；`gen.py` 会报告每个目标的栏数、正文与最小字号，放不下时直接报错，不会悄悄缩小字号。
- 配色沿用 tech-doc skill 图表规范（`docs/diagram-style.md`）的色板（按领域着色），页眉为站点主色 `#0f766e`。
- 字体：Noto Sans CJK SC（SIL OFL 1.1），按用字子集化后转成 TrueType 轮廓，以 WOFF2 内嵌进 SVG；Chrome 打印 PDF 时嵌入为 CID TrueType。

## 重新生成

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools brotli pyyaml pillow
npm i --prefix .tools svgo@3 puppeteer-core@23          # .tools/ 已在 .gitignore
PY=.venv/bin/python ./build.sh                           # 写入 ../site/public/posters/
PY=.venv/bin/python ./build.sh --extra /tmp/poster-out   # 另出 150 dpi PNG 与转曲 SVG
```

需要本机有 Google Chrome（或用 `CHROME=` 指定）、poppler-utils（`pdftocairo`）和 Noto Sans CJK 字体（`POSTER_FONT_REG` / `POSTER_FONT_BOLD` 可改路径）。
