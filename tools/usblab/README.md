# tools/usblab · USB 抓包复现实验室

生成 [工具与分析仪 · 09 实战抓包数据集](../../70-枝干-调试测试与安全/工具与分析仪/09-实战抓包数据集与复现实验室.md) 里全部 ✅ 实测抓包、日志和截图的脚本。思路：宿主机不需要任何 USB 硬件或驱动，用 KVM 起一个 Debian 13 客体，在客体内核里用 `dummy_hcd` + Raw Gadget / ConfigFS gadget 造设备，或用 QEMU 的 xHCI/EHCI 模拟设备，再用 usbmon 抓包。

| 文件 | 作用 |
|---|---|
| `build-guest.sh` | debootstrap 客体根文件系统，外部编译 `raw_gadget.ko`（Debian 内核未启用 `CONFIG_USB_RAW_GADGET`），生成 `disk.img` |
| `guest-init` | 客体 PID 1：挂载 debugfs/configfs/9p 共享目录，执行 `share/job.sh` 后关机 |
| `run.sh` / `run2.sh` | 启动 QEMU；`run2.sh` 额外挂 `qemu-xhci`、`usb-ehci`、两个 `usb-storage`、`usb-mouse`、`usb-audio` |
| `rawdev.py` | Raw Gadget 故障注入设备（全速 HID）：`ok` `short8` `badmps` `cfgstall` `badhid` `feat_bug` `feat_fix` `bosstall` `bosok` |
| `job-faults.sh` | 逐个场景：dumpcap + usbmon 文本 + dmesg；再跑 ConfigFS `acm` 与 `mass_storage` |
| `job-bos.sh` | 案例 13：`bosstall` 与 `bosok` 两个场景（输出到 `share/out3/`） |
| `job-qemu-devices.sh` | QEMU 设备：`lsusb -t`/`-v`、速率、UAC1 同步播放抓包、存储读速 |
| `wsshot.sh` | 在 Xvfb 上用 Wireshark（Flathub 4.6.10）打开抓包、定位帧、展开字段并截图 |
| `annotate.py` / `term.py` | 给真实截图加红框编号标注；把真实终端输出渲染成截图并标注 |
| `logs/` | 2026-11-29 这次实测的原始输出（`faults-*` 来自 `job-faults.sh`，`bos-*` 来自 `job-bos.sh`，`qemu-*` 来自 `job-qemu-devices.sh`） |

运行环境：Debian 13（trixie）、`/dev/kvm` 可用、`sudo`。客体内核 `6.12.117+deb13-amd64`，QEMU 10.0.13。

```bash
export USBLAB=/workspace/usbcap
bash tools/usblab/build-guest.sh
cp tools/usblab/job-faults.sh $USBLAB/share/job.sh && bash tools/usblab/run.sh
cp tools/usblab/job-bos.sh $USBLAB/share/job.sh && bash tools/usblab/run.sh
cp tools/usblab/job-qemu-devices.sh $USBLAB/share/job.sh && bash tools/usblab/run2.sh
ls $USBLAB/share/out $USBLAB/share/out2
```

限制：dummy_hcd 与 QEMU 不模拟电气和线上时序，抓到的是 usbmon（URB 级）视角；时间间隔不代表真实硬件。Raw Gadget 内核文档明确它只用于调试与测试。
