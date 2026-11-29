# 短视频发布包

由 `videos/publish.sh` 从 16:9 母版生成。站点只发布 `site/public/videos/` 里的横版，这里的竖版不会进 Pages。

每一集一个目录：`vertical.mp4`（1080×1920）、`cover-9x16.jpg`、`cover-3x4.jpg`、`文案.md`。上传步骤写在该集的文案页顶部。

| 顺序 | 视频 | 文案 |
|---|---|---|
| 01 | NRZI 编码与位填充 | [06-nrzi/文案.md](06-nrzi/文案.md) |
| 02 | 包、事务与数据切换 | [02-packets/文案.md](02-packets/文案.md) |
| 03 | 四种传输类型与帧调度 | [03-transfers/文案.md](03-transfers/文案.md) |
| 04 | USB 枚举全过程 | [01-enumeration/文案.md](01-enumeration/文案.md) |
| 05 | HID 报告描述符解析 | [04-hid-report/文案.md](04-hid-report/文案.md) |
| 06 | Type-C CC 检测与 PD 协商 | [05-typec-pd/文案.md](05-typec-pd/文案.md) |

重新生成：在仓库根目录运行 `videos/publish.sh`。渲染新视频时 `videos/render.sh` 会顺便做这一步。
