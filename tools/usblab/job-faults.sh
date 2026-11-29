#!/bin/bash
set -x
OUT=/share/out; rm -rf $OUT; mkdir -p $OUT
modprobe usbmon; modprobe usbhid; modprobe hid-generic; modprobe hidraw 2>/dev/null; modprobe dummy_hcd; insmod /root/raw_gadget.ko
sleep 1; ls /sys/bus/usb/devices > $OUT/buses.txt
uname -r > $OUT/kernel.txt; tshark --version | head -1 >> $OUT/kernel.txt; lsusb --version >> $OUT/kernel.txt
cat > /tmp/feat.py <<'PY'
import fcntl, os, glob, sys, errno
n = int(sys.argv[1])
dev = sorted(glob.glob('/dev/hidraw*'))[-1]
fd = os.open(dev, os.O_RDWR)
buf = bytearray([5] + list(range(n - 1)))
req = (3 << 30) | (n << 16) | (0x48 << 8) | 6
try:
    r = fcntl.ioctl(fd, req, buf); print(dev, 'HIDIOCSFEATURE', n, 'bytes -> ok, returned', r)
except OSError as e:
    print(dev, 'HIDIOCSFEATURE', n, 'bytes -> failed:', e.errno, errno.errorcode[e.errno], os.strerror(e.errno))
PY
for sc in ok short8 badmps cfgstall badhid feat_bug feat_fix; do
  dmesg -C
  dumpcap -q -i usbmon1 -w $OUT/$sc.pcapng 2>/dev/null & DP=$!
  cat /sys/kernel/debug/usb/usbmon/1u > $OUT/$sc.usbmon.txt & CP=$!
  sleep 1
  timeout -s INT 9 python3 /share/rawdev.py $sc 8 > $OUT/$sc.rawdev.log 2>&1 & RP=$!
  sleep 3
  if [ $sc = ok ]; then
    lsusb > $OUT/ok.lsusb.txt; lsusb -t > $OUT/ok.lsusb-t.txt; lsusb -v -d 1209:0001 > $OUT/ok.lsusb-v.txt 2>&1
    usb-devices > $OUT/ok.usb-devices.txt
    D=$(grep -l 1209 /sys/bus/usb/devices/*/idVendor | head -1 | xargs dirname)
    for a in speed bMaxPacketSize0 version idVendor idProduct bcdDevice devnum busnum product; do echo "$a: $(cat $D/$a)"; done > $OUT/ok.sysfs.txt
    RD=$(ls /sys/bus/hid/devices/*/report_descriptor | tail -1); hid-decode $RD > $OUT/ok.hid-decode.txt 2>&1
    timeout 1 xxd -c 3 /dev/hidraw0 > $OUT/ok.hidraw.txt 2>&1
  fi
  if [ $sc = badhid ]; then lsusb -t > $OUT/badhid.lsusb-t.txt; fi
  if [ $sc = feat_bug ] || [ $sc = feat_fix ]; then
    python3 /tmp/feat.py 65 > $OUT/$sc.host.txt 2>&1; python3 /tmp/feat.py 65 >> $OUT/$sc.host.txt 2>&1
  fi
  sleep 3
  wait $RP; sleep 2
  kill $DP $CP; sleep 1
  dmesg > $OUT/$sc.dmesg.txt
done

# ---- ConfigFS gadgets: CDC ACM + Mass Storage ----
modprobe libcomposite; modprobe usb_f_acm; modprobe usb_f_mass_storage; modprobe cdc_acm; modprobe usb-storage; modprobe sd_mod
dd if=/dev/zero of=/tmp/msc.img bs=1M count=8 2>/dev/null; mkfs.vfat -n UTLAB /tmp/msc.img >/dev/null
gadget() { # $1 name $2 func
  G=/sys/kernel/config/usb_gadget/$1; mkdir -p $G; cd $G
  echo 0x1209 > idVendor; echo 0x0001 > idProduct; echo 0x0100 > bcdDevice; echo 0x0200 > bcdUSB
  mkdir -p strings/0x409; echo "USBTree Lab" > strings/0x409/manufacturer; echo "cfgfs-$1" > strings/0x409/product; echo UT0002 > strings/0x409/serialnumber
  mkdir -p configs/c.1/strings/0x409; echo "$1" > configs/c.1/strings/0x409/configuration; echo 100 > configs/c.1/MaxPower
  mkdir -p functions/$2
  if [ $1 = msc ]; then echo /tmp/msc.img > functions/$2/lun.0/file; echo 1 > functions/$2/lun.0/removable; fi
  ln -s functions/$2 configs/c.1/; cd /
}
ungadget() { G=/sys/kernel/config/usb_gadget/$1; echo "" > $G/UDC; rm $G/configs/c.1/$2; rmdir $G/configs/c.1/strings/0x409 $G/configs/c.1 $G/functions/$2 $G/strings/0x409 $G; }
for sc in acm msc; do
  dmesg -C
  dumpcap -q -i usbmon1 -w $OUT/$sc.pcapng 2>/dev/null & DP=$!
  sleep 1
  [ $sc = acm ] && F=acm.GS0 || F=mass_storage.0
  gadget $sc $F; echo dummy_udc.0 > /sys/kernel/config/usb_gadget/$sc/UDC; sleep 3
  lsusb -t > $OUT/$sc.lsusb-t.txt; lsusb -v -d 1209:0001 > $OUT/$sc.lsusb-v.txt 2>&1
  if [ $sc = acm ]; then
    stty -F /dev/ttyGS0 raw -echo; stty -F /dev/ttyACM0 raw -echo 115200
    timeout 2 cat /dev/ttyGS0 > $OUT/acm.gadget-rx.txt & sleep 0.3
    printf 'AT+USBTREE\r\n' > /dev/ttyACM0; sleep 1
  else
    sleep 2; lsblk -o NAME,SIZE,TRAN,MODEL > $OUT/msc.lsblk.txt
    D=$(lsblk -dno NAME,TRAN | awk '$2=="usb"{print $1}' | head -1)
    mkdir -p /mnt/u; mount /dev/$D /mnt/u && echo "hello usbtree" > /mnt/u/HELLO.TXT && sync && umount /mnt/u
    dd if=/dev/$D of=/dev/null bs=64k count=4 iflag=direct 2>> $OUT/msc.dd.txt
  fi
  sleep 1; ungadget $sc $F; sleep 1; kill $DP; sleep 1
  dmesg > $OUT/$sc.dmesg.txt
done
ls -la $OUT
