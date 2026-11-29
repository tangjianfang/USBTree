#!/bin/bash
D="$(dirname "$(readlink -f "$0")")"; cd ${USBLAB:-/workspace/usbcap}
exec "$(dirname "$(readlink -f "$0")")/run.sh" -audiodev none,id=snd \
 -device qemu-xhci,id=xhci -device usb-ehci,id=ehci \
 -drive if=none,id=stick,format=raw,file=stick.img -device usb-storage,bus=xhci.0,drive=stick,serial=QSS0001,pcap=${USBLAB:-/workspace/usbcap}/share/qemu-storage-xhci.pcap \
 -drive if=none,id=stick2,format=raw,file=stick2.img -device usb-storage,bus=ehci.0,drive=stick2,serial=QHS0002 \
 -device usb-mouse,bus=xhci.0,pcap=${USBLAB:-/workspace/usbcap}/share/qemu-mouse.pcap -device usb-audio,audiodev=snd,bus=xhci.0
