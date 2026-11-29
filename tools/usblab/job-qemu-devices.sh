#!/bin/bash
set -x
OUT=/share/out2; rm -rf $OUT; mkdir -p $OUT
modprobe usbmon; modprobe xhci-pci; modprobe ehci-pci; modprobe usb-storage; modprobe sd_mod; modprobe uas; modprobe usbhid; modprobe hid-generic; modprobe snd-usb-audio
sleep 3
dmesg > $OUT/boot.dmesg.txt
lsusb > $OUT/lsusb.txt; lsusb -t > $OUT/lsusb-t.txt; usb-devices > $OUT/usb-devices.txt
for d in $(lsusb | awk '{print $6}' | sort -u); do lsusb -v -d $d > $OUT/lsusb-v-$(echo $d|tr : _).txt 2>&1; done
for p in /sys/bus/usb/devices/[0-9]*-[0-9]*; do [ -f $p/speed ] && echo "$(basename $p) speed=$(cat $p/speed) version=$(cat $p/version) product=$(cat $p/product 2>/dev/null)"; done > $OUT/speeds.txt
# 鼠标：轮询间隔
B=$(for p in /sys/bus/usb/devices/[0-9]*-[0-9]*; do grep -q "QEMU USB Mouse" $p/product 2>/dev/null && cat $p/busnum; done | head -1)
echo "mouse bus=$B" >> $OUT/speeds.txt
# 音频：同步传输
aplay -l > $OUT/aplay-l.txt 2>&1
AB=$(for p in /sys/bus/usb/devices/[0-9]*-[0-9]*; do grep -q "Audio" $p/product 2>/dev/null && cat $p/busnum; done | head -1)
echo "audio bus=$AB" >> $OUT/speeds.txt
CARD=$(aplay -l | awk '/USB|Audio/{print $2}' | tr -d : | head -1)
dumpcap -q -i usbmon$AB -w $OUT/audio.pcapng 2>/dev/null & DP=$!
sleep 1
speaker-test -D plughw:$CARD,0 -c 2 -r 48000 -t sine -f 1000 -l 1 -p 10000 > $OUT/speaker-test.txt 2>&1 &
SP=$!; sleep 3; kill $SP; sleep 1; kill $DP
cat /proc/asound/card*/stream* > $OUT/asound-stream.txt 2>&1
# 存储：SuperSpeed vs High-Speed
D=$(for b in /sys/block/sd*; do readlink -f $b | grep -q usb && basename $b; done)
echo "$D" > $OUT/disks.txt; lsblk -o NAME,SIZE,TRAN,MODEL,HCTL >> $OUT/disks.txt
for d in $D; do dd if=/dev/$d of=/dev/null bs=1M count=16 iflag=direct 2>> $OUT/dd-$d.txt; readlink -f /sys/block/$d >> $OUT/dd-$d.txt; done
dmesg > $OUT/all.dmesg.txt
ls -la $OUT
