#!/bin/bash
# 案例 13 的 Linux 侧复现：bcdUSB=0x0210 但 BOS STALL，与修复后的对照
set -x
OUT=/share/out3; rm -rf $OUT; mkdir -p $OUT
modprobe usbmon; modprobe usbhid; modprobe hid-generic; modprobe dummy_hcd; insmod /root/raw_gadget.ko
sleep 1
for sc in bosstall bosok; do
  dmesg -C
  dumpcap -q -i usbmon1 -w $OUT/$sc.pcapng 2>/dev/null & DP=$!
  cat /sys/kernel/debug/usb/usbmon/1u > $OUT/$sc.usbmon.txt & CP=$!
  sleep 1
  timeout -s INT 9 python3 /share/rawdev.py $sc 8 > $OUT/$sc.rawdev.log 2>&1 & RP=$!
  sleep 3
  lsusb -v -d 1209:0001 > $OUT/$sc.lsusb-v.txt 2>&1
  lsusb -t > $OUT/$sc.lsusb-t.txt
  sleep 3; wait $RP; sleep 2
  kill $DP $CP; sleep 1
  dmesg > $OUT/$sc.dmesg.txt
done
