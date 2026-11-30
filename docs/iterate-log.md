# USBTree 迭代记录

[usbtree-iterate](../skills/usbtree-iterate/SKILL.md) 的轮次记录。不是 [evolve 日志](evolve-log.md)。该驱动已于 2026-09-10 终止，指针作废。

一轮一行。写下发现、核实后留下或丢弃的项、合入内容、核实过的 40 位 HEAD、线上短 SHA，以及 Asia/Shanghai 时间。不要在这里写驱动脚本。

| 轮次 | 日期（Asia/Shanghai） | 发现与取舍 | 合入 | 核实 HEAD | 线上短 SHA |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | 用户要求补具身机器人用到的通信协议。核实：站内只有 78/09 写 USB 在机器人上的边界，没有 EtherCAT、CAN/CANopen、ROS 2、TSN、Modbus 正文。相机链路速率、CiA 402 付费正文条款号、802.1AS 默认同步间隔无法对上公开原文，标待核实，不编数字。不改音频课，不复活 evolve，不上线。 | `72-枝干-具身机器人协议/` 6 篇及 `i18n/en/` 孪生；侧栏主题、总图、覆盖度、图谱 14 个实体与 10 条边；待核实角标锚点按标题可见文字计算 | a1aae95d6dbbea188e50d083d264a9d1021dcf70 | |
