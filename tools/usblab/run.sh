#!/bin/bash
# usage: run.sh [extra qemu args...]
cd ${USBLAB:-/workspace/usbcap}
sudo timeout 600 qemu-system-x86_64 -enable-kvm -cpu host -smp 2 -m 2048 -nographic -no-reboot \
  -kernel vmlinuz -initrd initrd.img -append "root=/dev/vda rw init=/sbin/guest-init console=ttyS0 quiet loglevel=4 panic=1" \
  -drive file=disk.img,if=virtio,format=raw \
  -virtfs local,path=${USBLAB:-/workspace/usbcap}/share,mount_tag=share,security_model=none,id=share \
  "$@"
