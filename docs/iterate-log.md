# USBTree 迭代记录

[usbtree-iterate](../skills/usbtree-iterate/SKILL.md) 的轮次记录。不是 [evolve 日志](evolve-log.md)。该驱动已于 2026-09-10 终止，指针作废。

一轮一行。写下发现、核实后留下或丢弃的项、合入内容、核实过的 40 位 HEAD、线上短 SHA，以及 Asia/Shanghai 时间。不要在这里写驱动脚本。

| 轮次 | 日期（Asia/Shanghai） | 发现与取舍 | 合入 | 核实 HEAD | 线上短 SHA |
|---|---|---|---|---|---|
| 播放器 | 2026-11-30 | iPhone 15 Pro 上播约 33 秒后没有声音：页面停在 0:33 和「暂停」，系统正在播放卡片仍按上一次 setPositionState 往前推（0:53，剩余 10:30）。timeupdate 停是因为 currentTime 不再增加，paused 仍是 false；没有 waiting / stalled / error 恢复，元素还被 clip 成 0 像素。元数据赋值不在 try 里，封面只声明 1400，控制中心是没有标题的通用喇叭。窄屏悬浮条高于写死的 9.5rem，挡住正文。排除第二枚 Audio（本页只有一个，朗读组件没有渲染）、33 秒时的 mermaid（第一张图在 201 秒）、sessionStorage 抛错（原本就有 try）、每拍写入 currentTime（paint 不写）。线上该 MP3 返回 206 Range。 | 同一 audio 超时后先小幅回退，再 load 回原进度；运输条旁三行实时字幕并滚动高亮；悬浮条按实测高度留白，页面播放条在视口内则隐藏，关闭不暂停；锁屏标题随当前句更新 | 93a6291784d5f0cba86d043c32447f6ad823859e | 94b976f（本次未部署） |
