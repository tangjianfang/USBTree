#!/bin/bash
# 在 Debian 13 主机上构建 USBTree 抓包实验虚拟机（KVM）。产物放在 ${USBLAB:-/workspace/usbcap}。
# 宿主机本身不需要 USB 驱动：所有 USB 流量都在客体内核（Debian 6.12）里产生并用 usbmon 抓取。
set -euo pipefail
L=${USBLAB:-/workspace/usbcap}; mkdir -p $L/share; cd $L
sudo apt-get install -y qemu-system-x86 qemu-utils debootstrap e2fsprogs dosfstools
sudo debootstrap --variant=minbase --include=linux-image-amd64,tshark,usbutils,python3,kmod,iproute2,procps,util-linux,ca-certificates,xxd,psmisc,eject trixie rootfs http://deb.debian.org/debian
K=$(ls rootfs/lib/modules)
sudo chroot rootfs apt-get install -y linux-headers-$K build-essential alsa-utils python3-pip dosfstools usbip
sudo chroot rootfs pip install --break-system-packages hid-tools
# Debian 内核没有编译 Raw Gadget（CONFIG_USB_RAW_GADGET 未设置），按内核源码单文件外部编译
sudo mkdir -p rootfs/root/rg
curl -sL https://raw.githubusercontent.com/gregkh/linux/v6.12.117/drivers/usb/gadget/legacy/raw_gadget.c | sudo tee rootfs/root/rg/raw_gadget.c >/dev/null
echo 'obj-m := raw_gadget.o' | sudo tee rootfs/root/rg/Kbuild >/dev/null
sudo chroot rootfs make -C /lib/modules/$K/build M=/root/rg modules
sudo cp rootfs/root/rg/raw_gadget.ko rootfs/root/raw_gadget.ko
sudo install -m755 "$(dirname "$0")/guest-init" rootfs/sbin/guest-init
sudo /sbin/mkfs.ext4 -q -d rootfs -L root disk.img 3G
cp rootfs/boot/vmlinuz-$K vmlinuz; sudo cp rootfs/boot/initrd.img-$K initrd.img; sudo chown "$USER" disk.img vmlinuz initrd.img
qemu-img create -f raw stick.img 16M && /sbin/mkfs.vfat -n QSTICK stick.img && cp stick.img stick2.img
cp "$(dirname "$0")"/rawdev.py share/
echo "完成。运行：cp job-faults.sh share/job.sh && ./run.sh；或 cp job-qemu-devices.sh share/job.sh && ./run2.sh"
