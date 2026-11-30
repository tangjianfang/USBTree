# USBTree 迭代记录

[usbtree-iterate](../skills/usbtree-iterate/SKILL.md) 的轮次记录。不是 [evolve 日志](evolve-log.md)。该驱动已于 2026-09-10 终止，指针作废。

一轮一行。写下发现、核实后留下或丢弃的项、合入内容、核实过的 40 位 HEAD、线上短 SHA，以及 Asia/Shanghai 时间。不要在这里写驱动脚本。

| 轮次 | 日期（Asia/Shanghai） | 发现与取舍 | 合入 | 核实 HEAD | 线上短 SHA |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | 留下：① `/skills/usbtree-iterate/` 页头「⚠ 2 处待核实」是 `prepare.mjs` 把说明文字里的「待核实」算进去，不是未核实事实。中英技能页改成行内代码后计数为 0。同一计数也命中 `usb-audio-course`、`en-locale-visible-zh` 和路线图里对这个标记的说明，一并改成行内代码。② 锁定的位填充句没有写：CRC 末尾连续 6 个 1 时，填充 0 插在 CRC 之后、EOP 之前。对照本地 `usb_20.pdf`（`usb_20_20250603.zip` 内 2024-09-27 文本）§7.1.9（EOP 前仍可能插入最后一位填充 0；高速 EOP 除外）与 §8.3.5（“insert a zero at the end of a CRC if the preceding six bits were all ones”），并与《信号编码与比特流》已有句子一致，补进 `usbtree-iterate` 与 `usb-audio-course` 的中英锁定句。③ `COVERAGE.md`、`00-知识树总图.md` 及 ai-kb 对总图的摘录仍写 4 个技能包；`skills/` 下有 7 个 `SKILL.md`，README 已写七个。④ 英文难度名有两套：`LEVEL_EN` 与页头 `PageTitle.astro`、侧栏图例 `Sidebar.astro` 写 Intro / Core / Advanced / Expert，学习阶段英文是 Beginner / Foundation / Intermediate / Expert，中文已是入门 / 基础 / 进阶 / 专家。英文名改成与阶段同一套，页头和侧栏改为引用 `LEVEL_EN`。⑤ 路线图质量条仍写 `validate.sh` 16 项，脚本头是 17 项（第 17 项是音频课校验）。⑥ 正文朗读条 `ReadAloud.astro` 初始化时直接读写 `localStorage`，无痕抛错会让整条绑不上事件；读写改为捕获异常。丢弃：`03-transfers` 的 “1.0 ms???” 在 `videos/scripts/03-transfers.md`、`videos/scenes/s03_transfers.py`、`site/public/videos/03-transfers.vtt` 和成片抽帧（约 40s、63s、68s、72s、78s）里都没有；画面是 “1 ms” 与 “1 ms = 8 × 125 µs”。入门课口播核对表仍是较短的位填充句，本轮不改口播、不重合成。ai-kb 快照头仍是旧篇数与旧检查项数，没有整库重生。播放器未改，本轮没有复现出要移交的播放器缺陷：handed to player fix（`audio-float.ts`、集页播放器、Media Session、浮动条、滚动字幕不在本 diff）。 | 上述留下项 | 见本 PR head（完整 40 位写在 PR 正文；写进本行会改提交哈希） | 协调者填写 |
| 2 | 2026-11-30 | 用户要求补具身机器人用到的通信协议。核实：站内只有 78/09 写 USB 在机器人上的边界，没有 EtherCAT、CAN/CANopen、ROS 2、TSN、Modbus 正文。相机链路速率、CiA 402 付费正文条款号、802.1AS 默认同步间隔无法对上公开原文，标待核实，不编数字。不改音频课，不复活 evolve，不上线。 | `72-枝干-具身机器人协议/` 6 篇及 `i18n/en/` 孪生；侧栏主题、总图、覆盖度、图谱 14 个实体与 10 条边；待核实角标锚点按标题可见文字计算 | a1aae95d6dbbea188e50d083d264a9d1021dcf70 | |
