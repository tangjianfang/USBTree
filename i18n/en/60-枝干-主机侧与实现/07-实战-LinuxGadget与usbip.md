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
├── idVendor / idProduct / bcdUSB / bcdDevice   ← device-descriptor fields
├── bDeviceClass / bDeviceSubClass / bDeviceProtocol
├── strings/0x409/{serialnumber,manufacturer,product}  ← string descriptors
├── functions/                   ← functions (= a group of interfaces + class-driver behavior)
│   ├── hid.usb0/  {protocol, subclass, report_length, report_desc}
│   └── acm.usb0/
├── configs/c.1/                 ← one directory = one configuration descriptor
│   ├── MaxPower / bmAttributes / strings/0x409/configuration
│   └── hid.usb0@ → ../../../functions/hid.usb0   ← symlink = put the interface into the configuration
└── UDC                          ← write the controller name = start enumeration
```

What that correspondence means: one gadget directory is one device; each subdirectory under `configs/` is one configuration descriptor; however many function symlinks you put into a configuration, that is how many interface groups the configuration descriptor contains (a composite device comes from this).

### Complete script: HID keyboard + CDC serial composite gadget

Run this as root **on the board** (the same recipe has been verified on boards with a device port, such as the Raspberry Pi Zero/4 and BeagleBone):

```bash
#!/bin/bash
# gadget_hid_cdc.sh — HID keyboard + CDC-ACM composite gadget
set -e

# [1] load the composite gadget framework (this also brings up the configfs mount point)
modprobe libcomposite

# [2] enter the gadget config directory and create a gadget "g1"
cd /sys/kernel/config/usb_gadget
mkdir -p g1
cd g1

# [3] device-descriptor-level attributes: VID/PID/version/USB version
echo 0x1d6b > idVendor      # Linux Foundation (for testing; use your own VID in production)
echo 0x0104 > idProduct     # the conventional value for Multifunction Composite Gadget
echo 0x0100 > bcdDevice     # device version number v1.00
echo 0x0200 > bcdUSB        # USB 2.0

# [4] string descriptors (language 0x0409 = English, United States)
mkdir -p strings/0x409
echo "fedcba9876543210" > strings/0x409/serialnumber  # serial number: Windows requires it to be non-empty for a CDC composite device
echo "USBTree Lab"       > strings/0x409/manufacturer
echo "Gadget HID+CDC"    > strings/0x409/product

# [5] HID function: the report descriptor (standard Boot keyboard, 63 bytes) must be written before the UDC is bound
mkdir -p functions/hid.usb0
echo 1 > functions/hid.usb0/protocol        # keyboard protocol
echo 1 > functions/hid.usb0/subclass        # Boot subclass (can be used from the BIOS)
echo 8 > functions/hid.usb0/report_length   # Input report, 8 bytes
# 63-byte Boot keyboard report descriptor (byte-for-byte the same as HID Keyboard in Detail)
printf '\x05\x01\x09\x06\xa1\x01\x05\x07\x19\xe0\x29\xe7\x15\x00\x25\x01\x75\x01\x95\x08\x81\x02\x95\x01\x75\x08\x81\x01\x95\x05\x75\x01\x05\x08\x19\x01\x29\x05\x91\x02\x95\x01\x75\x03\x91\x01\x95\x06\x75\x08\x15\x00\x25\x65\x05\x07\x19\x00\x29\x65\x81\x00\xc0' > functions/hid.usb0/report_desc

# [6] CDC-ACM function: no extra configuration; the node appears after binding (/dev/ttyGS0)
mkdir -p functions/acm.usb0

# [7] configuration c.1: power and the configuration string
mkdir -p configs/c.1/strings/0x409
echo 250  > configs/c.1/MaxPower                    # mA
echo 0x80 > configs/c.1/bmAttributes                # bit 7 must be 1 (bus powered)
echo "HID+CDC Config" > configs/c.1/strings/0x409/configuration

# [8] link the functions into the configuration — this step decides which interfaces the configuration descriptor contains
ln -s functions/hid.usb0 configs/c.1/
ln -s functions/acm.usb0 configs/c.1/

# [9] bind the UDC: write the controller name, and the host starts enumeration immediately
UDC=$(ls /sys/class/udc | head -n1)         # for example 20980000.usb / musb-hdrc.0 / ci_hdrc.0
echo "using UDC: $UDC"
echo "$UDC" > UDC

echo "gadget is online. device-side serial node: /dev/ttyGS0"
```

Unbind and clean up (you must take it offline before changing descriptors):

```bash
cd /sys/kernel/config/usb_gadget/g1
echo "" > UDC                        # unbind the controller; the device disappears on the host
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
lsusb                                        # you should see the 1d6b:0104 composite device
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
# [1] load the server kernel module
sudo modprobe usbip_host

# [2] list local devices and get the busid (of the form 1-1.2)
usbip list -l
#  - busid 1-1.2 (1d6b:0104) USBTree Lab :: Gadget HID+CDC (…)

# [3] mark the device as exportable
sudo usbip bind --busid=1-1.2

# [4] start the server daemon (listens on TCP 3240; newer discovery also uses UDP 3240)
sudo usbipd -D
```

### Client A: Linux

```bash
sudo modprobe vhci_hcd                    # virtual host controller
usbip list --remote=192.168.1.10          # see the devices the server exports
sudo usbip attach --remote=192.168.1.10 --busid=1-1.2
usbip port                                # show ports that are already attached
lsusb                                     # the device now shows up locally
sudo usbip detach --port=00               # detach when finished
```

### Client B: Windows

The most mature option on Windows is **usbipd-win** (recommended by Microsoft, used for WSL2 passthrough). It makes **Windows the server**:

```powershell
winget install usbipd
usbipd list                                # find the busid, such as 2-3
usbipd bind --busid 2-3                    # register the share
usbipd attach --wsl --busid 2-3            # attach to WSL; lsusb inside WSL can see it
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
- [Getting Started with Firmware](固件开发入门/00-固件开发入门索引.md): the introductory path for implementing the same kind of device on an MCU
