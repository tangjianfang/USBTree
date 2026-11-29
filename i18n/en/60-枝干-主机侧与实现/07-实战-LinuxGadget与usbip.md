---
title: "Hands-on: Linux USB Gadget (configfs) and usbip"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md
---
# Hands-on: Linux USB Gadget (configfs) and usbip

> 🌳 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Parent: [04-libusb与用户态访问](04-libusb与用户态访问.md)
> Tool and cached official-documentation index: [../80-参考资料/README.md](../80-参考资料/README.md)

Linux has two ways to "make USB work": one turns a board that has a UDC (USB Device Controller) into a real USB device (configfs gadget); the other uses usbip to move a USB device across the network to another machine (USB over IP). This article gives a complete runnable script for each path, and a list of the pitfalls. The background is in [02-操作系统USB支持](02-操作系统USB支持.md) and [04-libusb与用户态访问](04-libusb与用户态访问.md).

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Hands-on: Linux USB<br/>Gadget and usbip"))
    configfs gadget:<br/>turn a dev board into a USB device
      Complete script: HID keyboard<br/>+ CDC serial composite gadget
      Host-side verification
      Other functions in one sentence
      Legacy g_hid/g_serial<br/>modules and how they relate to configfs
    usbip: move a USB<br/>device across the network
      Server
      Client A: Linux
      Client B: Windows
      Latency and security notes
    Compared with QEMU<br/>usb-host passthrough
    Common pitfalls
```

## 1. configfs gadget: turn a dev board into a USB device

Kernel requirements (already present in mainstream distribution kernels): `CONFIG_USB_CONFIGFS` plus the function modules `CONFIG_USB_CONFIGFS_F_HID`, `CONFIG_USB_F_ACM` (CDC-ACM), and so on. The UDC driver follows the chip (Raspberry Pi Zero/4 uses `dwc2`, and `config.txt` needs `dtoverlay=dwc2`; other boards follow their own documentation).

The model: "build with blocks" inside configfs (the kernel configuration filesystem) — device-level attributes + functions + configs + symlink bindings, and finally write the UDC name to trigger enumeration. The whole process mirrors the descriptor structure exactly ([../10-树干-USB核心/07-描述符详解.md](../10-树干-USB核心/07-描述符详解.md)).

How the configfs directory tree corresponds to descriptors:

```
/sys/kernel/config/usb_gadget/g1/
├── idVendor / idProduct / bcdUSB / bcdDevice   ← 设备描述符字段
├── bDeviceClass / bDeviceSubClass / bDeviceProtocol
├── strings/0x409/{serialnumber,manufacturer,product}  ← 字符串描述符
├── functions/                   ← 功能（= 接口群 + 类驱动行为）
│   ├── hid.usb0/  {protocol, subclass, report_length, report_desc}
│   └── acm.usb0/
├── configs/c.1/                 ← 一个目录 = 一个配置描述符
│   ├── MaxPower / bmAttributes / strings/0x409/configuration
│   └── hid.usb0@ → ../../../functions/hid.usb0   ← 符号链接 = 把接口装进配置
└── UDC                          ← 写入控制器名 = 开始枚举
```

What that correspondence means: one gadget directory is one device; each subdirectory under `configs/` is one configuration descriptor; however many function symlinks you put into a configuration, that is how many interface groups the configuration descriptor contains (a composite device comes from this).

### Complete script: HID keyboard + CDC serial composite gadget

Run this as root **on the board** (the same recipe has been verified on boards with a device port, such as the Raspberry Pi Zero/4 and BeagleBone):

```bash
#!/bin/bash
# gadget_hid_cdc.sh —— HID 键盘 + CDC-ACM 复合 gadget
set -e

# [1] 加载复合 gadget 框架（自动带出 configfs 挂载点）
modprobe libcomposite

# [2] 进入 gadget 配置目录，新建一个 gadget "g1"
cd /sys/kernel/config/usb_gadget
mkdir -p g1
cd g1

# [3] 设备描述符级属性：VID/PID/版本/USB 版本
echo 0x1d6b > idVendor      # Linux Foundation（测试用；量产换自己的 VID）
echo 0x0104 > idProduct     # Multifunction Composite Gadget 约定值
echo 0x0100 > bcdDevice     # 设备版本号 v1.00
echo 0x0200 > bcdUSB        # USB 2.0

# [4] 字符串描述符（语言 0x0409 = 英语美国）
mkdir -p strings/0x409
echo "fedcba9876543210" > strings/0x409/serialnumber  # 序列号：Windows 对 CDC 复合设备要求非空
echo "USBTree Lab"       > strings/0x409/manufacturer
echo "Gadget HID+CDC"    > strings/0x409/product

# [5] HID 功能：写报告描述符（标准 Boot 键盘，63 字节）必须在绑 UDC 前完成
mkdir -p functions/hid.usb0
echo 1 > functions/hid.usb0/protocol        # 键盘协议
echo 1 > functions/hid.usb0/subclass        # Boot 子类（可进 BIOS）
echo 8 > functions/hid.usb0/report_length   # Input 报告 8 字节
# 63 字节 Boot 键盘报告描述符（与《HID 键盘详解》逐字节一致）
printf '\x05\x01\x09\x06\xa1\x01\x05\x07\x19\xe0\x29\xe7\x15\x00\x25\x01\x75\x01\x95\x08\x81\x02\x95\x01\x75\x08\x81\x01\x95\x05\x75\x01\x05\x08\x19\x01\x29\x05\x91\x02\x95\x01\x75\x03\x91\x01\x95\x06\x75\x08\x15\x00\x25\x65\x05\x07\x19\x00\x29\x65\x81\x00\xc0' > functions/hid.usb0/report_desc

# [6] CDC-ACM 功能：无需额外配置，节点出现在绑定后（/dev/ttyGS0）
mkdir -p functions/acm.usb0

# [7] 配置 c.1：功率与配置字符串
mkdir -p configs/c.1/strings/0x409
echo 250  > configs/c.1/MaxPower                    # mA
echo 0x80 > configs/c.1/bmAttributes                # bit7 必须为 1（总线供电）
echo "HID+CDC Config" > configs/c.1/strings/0x409/configuration

# [8] 把功能链接进配置——这一步才决定配置描述符里有什么接口
ln -s functions/hid.usb0 configs/c.1/
ln -s functions/acm.usb0 configs/c.1/

# [9] 绑定 UDC：写入控制器名，主机立刻开始枚举
UDC=$(ls /sys/class/udc | head -n1)         # 例如 20980000.usb / musb-hdrc.0 / ci_hdrc.0
echo "使用 UDC: $UDC"
echo "$UDC" > UDC

echo "gadget 已上线。设备侧串口节点: /dev/ttyGS0"
```

Unbind and clean up (you must take it offline before changing descriptors):

```bash
cd /sys/kernel/config/usb_gadget/g1
echo "" > UDC                        # 解绑控制器，主机侧设备消失
rm configs/c.1/hid.usb0 configs/c.1/acm.usb0
rmdir functions/hid.usb0 functions/acm.usb0
cd /sys/kernel/config/usb_gadget && rmdir g1
```

### Host-side verification

After the host is plugged in with an OTG cable:

```bash
dmesg | tail
# [ 5432.10] usb 1-1.2: new full-speed USB device number 6 using xhci_hcd
# [ 5432.35] usb 1-1.2: New USB device found, idVendor=1d6b, idProduct=0104
# [ 5432.40] cdc_acm 1-1.2:1.0: ttyACM0: USB ACM device
# [ 5432.45] hid-generic 1-1.2:1.2: hiddev0,hidraw2: USB HID v1.11 Keyboard
lsusb                                        # 应看到 1d6b:0104 复合设备
lsusb -v -d 1d6b:0104 | grep -E "bInterfaceClass|iProduct"
```

Functional check: on the host, `sudo cat /dev/hidraw2 | hexdump -C` (wait for a key). On the board, send an HID report with `printf '\0\0\x08\0\0\0\0\0' > /dev/hidg0` (0x08 = the E key pressed, an 8-byte Boot keyboard report; send `\0\0\0\0\0\0\0\0` first to release). For the serial port, `echo hi > /dev/ttyGS0` on the board and `cat /dev/ttyACM0` on the host should receive it. To check with a capture, use [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md).

### Other functions in one sentence

- **MSD (mass storage)**: `functions/mass_storage.usb0`, `echo /path/file.img > functions/mass_storage.usb0/lun.0/file`, and the image file acts as a USB drive.
- **UAC2 sound card**: `functions/uac2.usb0`. The board becomes a USB sound card; parameters (sample rate / channels) are configured in its subdirectory.
- **Network class**: `functions/ecm.usb0` (a Linux/macOS network interface), `rndis.usb0` (a legacy Windows RNDIS network interface). They are often linked into the same configuration for compatibility on every platform.

### Legacy g_hid/g_serial modules and how they relate to configfs

`g_hid`, `g_serial`, `g_mass_storage`, `g_multi`, and similar are "prepackaged" gadget modules: at modprobe time, module parameters fix the function combination. That is convenient but rigid (changing a function means rebuilding the kernel or changing parameters and rebooting). configfs **shares the same underlying function drivers** with them (f_hid, f_acm, …); it only moves the right to combine them from compile time to run time. The two are mutually exclusive: one UDC can serve only one gadget at a time. If `lsmod | grep g_` shows an old module, `rmmod` it before using configfs.

## 2. usbip: move a USB device across the network

usbip (USB over IP) is kernel modules plus the `usbip` tool. The server wraps the local device's URBs into TCP (port 3240) and sends them to the client. The client's virtual host controller (vhci) turns the URBs back into the local USB stack. A class driver on the client sees exactly what it would see if a real device were plugged in.

### Server (Linux, the device is plugged into this machine)

```bash
# [1] 加载服务端内核模块
sudo modprobe usbip_host

# [2] 列出本地设备，拿到 busid（形如 1-1.2）
usbip list -l
#  - busid 1-1.2 (1d6b:0104) USBTree Lab :: Gadget HID+CDC (…)

# [3] 把设备标记为可导出
sudo usbip bind --busid=1-1.2

# [4] 启动服务守护进程（监听 TCP 3240；新版本发现流程另用 UDP 3240）
sudo usbipd -D
```

### Client A: Linux

```bash
sudo modprobe vhci_hcd                    # 虚拟主机控制器
usbip list --remote=192.168.1.10          # 看服务端导出的设备
sudo usbip attach --remote=192.168.1.10 --busid=1-1.2
usbip port                                # 查看已 attach 的端口
lsusb                                     # 设备已出现在本地
sudo usbip detach --port=00               # 用完解绑
```

### Client B: Windows

The most mature option on Windows is **usbipd-win** (recommended by Microsoft, used for WSL2 passthrough). It makes **Windows the server**:

```powershell
winget install usbipd
usbipd list                                # 找到 busid，如 2-3
usbipd bind --busid 2-3                    # 注册共享
usbipd attach --wsl --busid 2-3            # 附给 WSL；WSL 内 lsusb 可见
```

"Windows as a usbip client connecting to a Linux server" needs the third-party usbip-win project (the driver needs test signing; stability follows that project's README). **Watch the direction**: usbipd-win is the server; usbip-win is the client. Do not mix them up.

### Latency and security notes

| Item | Notes |
|---|---|
| Latency | Each URB is one network round trip (RTT). Bulk throughput ≈ buffer size / RTT. Synchronous transfers, HID, and other low-rate devices feel nothing; cameras and audio (isochronous transfers) feel poor |
| Encryption / authentication | The usbip protocol is **plaintext and unauthenticated**: use it only on a trusted LAN or inside a VPN. Across the public internet, put it in a WireGuard/SSH tunnel |
| Exclusivity | One device can be attached to only one client at a time |
| Firewall | Open **TCP 3240** on the server (the newer discovery mechanism also needs UDP 3240) |

## 3. Compared with QEMU usb-host passthrough

Example QEMU passthrough command: `qemu-system-x86_64 -device qemu-xhci -device usb-host,vendorid=0xcafe,productid=0x4004`.

| Dimension | configfs gadget | usbip | QEMU usb-host |
|---|---|---|---|
| What it is | The board's hardware really plays the USB device | Raw URBs go over the network; the client class driver works as usual | A host process proxies a real device to the virtual machine's controller |
| Needs | A dev board with a UDC | A real device + two machines | A real device + a host machine + a virtual machine |
| Platforms | Linux (on the board) | The server is mainly Linux; the Linux client is solid, and the Windows client depends on the project | Best with a Linux host; a Windows host is limited |
| Latency | None | One network RTT per URB | Very small (between processes on the same machine) |
| Encryption | — | None (bring your own tunnel) | None (local machine) |
| Typical use | Firmware/protocol experiments, a homemade peripheral | Remotely sharing a dongle, WSL2 passthrough | Reproducing driver development inside a VM |

## 4. Common pitfalls

| Pitfall | Symptom | What to do |
|---|---|---|
| Wrong UDC name | `echo xxx > UDC` reports No such device | `ls /sys/class/udc` for the real name. No output means the UDC driver is not loaded (dwc2/ci_hdrc and so on) or there is no device port |
| UDC is busy | Writing UDC reports Device or resource busy | An old module such as g_hid is loaded, or g1 is already bound: `rmmod g_*`, or `echo "" > UDC` before changing the configuration |
| Descriptor changes do not take effect | report_desc/idProduct was written but nothing changed | You must **unbind the UDC before changing it**, then write the UDC again. The HID report descriptor may be written only before binding |
| Windows does not accept the gadget | Device Manager shows an exclamation mark / enumeration fails | Windows checks strictly: the serial-number string cannot be empty, a composite device must have an IAD, and bmAttributes bit 7 must be 1. Compare the full descriptor on Linux with `lsusb -v` first |
| The host sees a single interface | CDC only produced half an interface | The IAD is missing, or `idVendor` is a value Windows has a built-in driver for. Switch to the 0x1d6b:0x0104 combination and get that working first |
| usbip attach fails | `usbip: error: unable to attach` | The server did not bind / usbipd is not running / the firewall blocks 3240. Probe the port first with `nc -vz <ip> 3240` |
| "Device busy" after the USB device is attached | A client kernel driver bound first | This is normal: the device has been taken over by the local class driver. For user-space access, see [04-libusb与用户态访问](04-libusb与用户态访问.md) |

## Related nodes

- [04-libusb与用户态访问](04-libusb与用户态访问.md): how to access the "local device" once the usbip client has it
- [02-操作系统USB支持](02-操作系统USB支持.md): where gadget and vhci sit in the kernel
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): the full enumeration triggered at the moment the UDC is written
- [../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md](../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md): the protocol basis of acm.usb0 in this example
- [../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md](../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md): a line-by-line explanation of the 63-byte report descriptor in the script
- [固件开发入门](固件开发入门/00-固件开发入门索引.md): the introductory path for implementing the same kind of device on an MCU
