# USBTree 图表规范（Mermaid）

> 来源：用户的 tech-doc skill（`references/mermaid-style.md`、`mermaid-style.json`、`palette.md`、`flowchart-conventions.md`、`sequence-rules.md`、`mermaid-syntax.md`），按 USB 知识库场景落地。
> 站点主题参数的唯一来源：[`site/src/mermaid-style.json`](../site/src/mermaid-style.json)（由 skill 的 `mermaid-style.json` 派生，补了暗色模式）。
> 自检：`python3 tools/check_diagrams.py`（包装 skill 的 `check_mermaid.py`，并用真实 Mermaid 解析器逐块解析）。

## 1. 总原则

1. **Markdown 保持干净：不写 `%%{init}%%` 头。** 字体、字号、间距、明暗两套中性色由站点全局配置统一注入（Starlight 明/暗切换时自动重绘）。`tech-doc/` 里 skill 生成的 init 头保留无妨，构建时会被剥掉。
2. **一张图只回答一个问题。** 流程图 ≤ 12 个节点（常见 5–9）；更复杂且拆开会丢全貌的，在块内写 `%% size: large`。
3. **方向默认 `TB`（自上而下）。** 只有 ≤ 4 个节点、标签很短的链路才用 `LR`，避免手机上横向溢出（站点 `useMaxWidth`，超宽会等比缩小，字会变小）。
4. **标签短：** 节点每行 ≤ 18 个汉字（36 宽），最多 3 行，用 `<br/>` 断行；第 1 行写名字，第 2 行起写细节（成员、字段、数值）。边标签只写「动作 + 数据」或结论，长内容挪到图下表格。
5. **所有节点标签、边标签都加双引号**：`A["SET_ADDRESS (n)"]`、`-->|"② 0x06"|`。节点 ID 用短英文大写（`HC`、`DEV`），别用 `end`。
6. 图下最多 3 句说明，只写图里表达不了的东西（编号范围、线型含义、出处章节）。

## 2. 颜色 = 归属边界（每张图都声明用到的 `classDef`，每个节点都有 class）

色板与 skill `palette.md` 完全一致，只是换成 USB 语义的类名：

| 类名 | 归属边界 | 填充 / 描边 / 文字 | 对应 skill 类名 |
|---|---|---|---|
| `host` | 主机侧应用与主机软件：应用、浏览器页面、用户态工具、“主机”整体 | `#dbeafe` / `#2563eb` / `#1e3a8a` | renderer |
| `os` | 主机 OS 框架、用户态库与服务（libusb、WebHID 运行时、IOKit 用户态、usbmuxd） | `#ffedd5` / `#ea580c` / `#7c2d12` | main |
| `driver` | 内核驱动、类驱动、主机控制器驱动（xHCI/EHCI HCD、usbhid、usbccgp） | `#fee2e2` / `#dc2626` / `#7f1d1d` | driver |
| `hw` | 硬件与总线：主机控制器、Hub、PHY、线缆、CC/VBUS | `#cffafe` / `#0891b2` / `#164e63` | cloud |
| `device` | 设备侧：设备固件、端点、外设 MCU | `#f3e8ff` / `#9333ea` / `#581c87` | firmware |
| `state` | 状态 / 阶段（状态机、步骤序列，无特定归属时） | `#dcfce7` / `#16a34a` / `#14532d` | service |
| `ext` | 第三方 / 外部系统：分析仪、云、AI 模型、规范组织 | `#fef9c3` / `#ca8a04` / `#713f12` | thirdparty |
| `note` | 说明、输入输出、文档、其他 | `#f3f4f6` / `#6b7280` / `#374151` | outside |
| `error` | 失败 / 错误终点（❌ 结果、STALL、超时、攻击路径） | `#fff1f2` / `#e11d48` / `#881337`，虚线框 | （USBTree 扩展） |
| `decision` | **判断节点（保留类）**：白底深色描边胶囊 | `#ffffff` / `#334155` / `#0f172a`，`stroke-width:1.5px` | decision |
| `faded` | 回退 / 失败终点（只有虚线指向它） | `opacity:0.6,stroke-dasharray:4 3` | faded |

复制用（只保留本图用到的行）：

```text
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef ext fill:#fef9c3,stroke:#ca8a04,color:#713f12
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
classDef faded opacity:0.6,stroke-dasharray:4 3
```

- 一张图只有一个归属时，所有节点同一个类即可（颜色不携带信息，没关系）。
- `tech-doc/` 下沿用 skill 原类名（renderer/main/driver/…），颜色完全相同。
- 红色实线框只表示「内核驱动」边界；错误/失败终点用 `error`（玫红、**虚线框**）并配 ❌ 文字与虚线边，两者靠线型区分。回退节点（只有虚线指向它）可再叠加 `faded`。
- 纯流程图（没有 subgraph、各步骤同属一个边界）全部节点用同一个类（通常 `state`），只把判断节点标 `decision`、失败终点标 `error`——不要按关键词给每个步骤上不同颜色。
- 有 subgraph 的架构图：一个 subgraph = 一个归属边界 = 一个类。

## 3. 线型、编号与符号（flowchart）

| 写法 | 含义 |
|---|---|
| `-->` 实线 | 主路径 |
| `-.->` 虚线 | 回退 / 失败 / 旧路径 / 可选 / 计划中 |
| `-->|"① …"|` | 主路径编号 ①②③，正文按编号引用 |
| ✅ ❌ ⛔ ↩ 🔜 | 成功 · 失败 · 丢弃/阻断 · 回退/转发 · 计划 |
| `[("设备")]` 圆柱 | 物理设备 / 存储 |
| `Q1(["模块 · 问题？"])` 胶囊 + `decision` | 判断（不用菱形 `{}`）；多个 ❌ 汇到同一个回退节点 |

## 4. 时序图（sequenceDiagram）

1. 第二行写 `autonumber`；显式声明参与者 `participant H as 主机`，左→右按调用方向，≤ 6 个（复杂交互写 `%% size: large`）。
2. 归属边界用 `box rgba(R,G,B,0.45) 标题`，颜色取上表填充色（主机 `rgba(219,234,254,0.45)`、设备 `rgba(243,232,255,0.45)`、硬件 `rgba(207,250,254,0.45)`、驱动 `rgba(254,226,226,0.45)`）；标题里不写括号。
3. 箭头语义固定：`->>` 请求、`-->>` 返回、`-)` 异步投递、`--)` 异步回调/事件、`-x` 失败。
4. 消息文本不加引号；`;` `#` 写成 `#59;` `#35;`；不支持 `<b>`，只支持 `<br/>`。
5. 时间与约束写进 `Note over A,B: …`（如「≤ 50 ms，USB 2.0 §9.2.6.3」）；分支用 `alt`（成功在前）/`opt`/`loop`，不嵌套，不用 `rect` 上色。

## 5. 状态图（stateDiagram-v2）

- 状态名有空格用 `state "Default 默认态" as DEF`；迁移标签不加引号：`DEF --> ADDR : SET_ADDRESS`。
- 方向默认 TB；超过 10 个状态考虑拆分。

## 6. 概览图：脑图（mindmap）与概览流程图

| 场景 | 用法 |
|---|---|
| 分区索引页（`00-索引`） | 文首「本分区一览」放一张 `mindmap`：根 = 分区名，一级分支 = 子主题（≤ 7），二级 = 文章短名 |
| 长文（> 150 行正文，或 > 4 个 H2 且没有图） | 在第一个 H2 前放「概览」：讲流程/因果用 `flowchart TB`；讲构成/分类用 `mindmap` |

- 脑图只表达「包含/分类」，不表达顺序和调用；根节点用 `root(("名称"))`。
- 一级分支 ≤ 7、层级 ≤ 4、节点 ≤ 40、每行 ≤ 12 个汉字；带括号等符号的文本写成 `n1["..."]`。
- 一级分支颜色由全局主题按 skill 色板自动着色（蓝、橙、绿、紫、青、灰，第 7 支回到蓝），不写 classDef、不加图例；根节点用站点主色青绿 `#0f766e`。
- 概览内容必须来自本文正文，不新增事实。

## 7. 站点全局主题（实现）

- `site/astro.config.mjs` 使用 astro-mermaid 只做 Markdown → `<pre class="mermaid">` 转换；渲染由 `site/src/components/MermaidRender.astro` 接管：`theme: "base"` + `site/src/mermaid-style.json` 的 `light` / `dark` 两套 `themeVariables`，随 Starlight 明暗切换重绘。
- 浅色：中性灰节点、深灰连线、白色边标签底（skill 原值）；暗色：深灰节点 `#1f2937`、浅灰连线 `#9ca3af`、深色边标签底；`classDef` 的浅色填充 + 深色文字在两种模式下都保持可读。
- 字体 14px，`Segoe UI, PingFang SC, Microsoft YaHei, Noto Sans CJK SC`；flowchart `nodeSpacing 40 / rankSpacing 50 / padding 12 / wrappingWidth 360`；sequence `width 120 / actorMargin 40 / mirrorActors false`；`useMaxWidth: true`（不截断，宽图等比缩小，可点「⤢ 放大」查看）。

## 8. 提交前检查

```bash
python3 tools/check_diagrams.py            # 风格 + 真实解析，0 error 才算通过
cd site && npm run build                   # 0 断链
bash tools/validate.sh                     # 16/16
```
