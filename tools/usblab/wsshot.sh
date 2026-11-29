#!/bin/bash
# wsshot.sh <capture> <display-filter> <goto-frame> <out.png> [toplevel-index|end|none]
export DISPLAY=:55
F=$1; FLT=$2; G=$3; OUT=$4; IDX=${5:-end}
flatpak kill org.wireshark.Wireshark 2>/dev/null; pkill -f dbus-run-session; sleep 2
( dbus-run-session -- flatpak run --env=QT_SCALE_FACTOR=${QSF:-1.35} --filesystem=/workspace org.wireshark.Wireshark -o "gui.qt.font_name:Monospace,13,-1,5,400,0,0,0,0,0" -r "$F" -Y "$FLT" -g "$G" > /tmp/ws.log 2>&1 & )
for i in $(seq 1 40); do sleep 1; pgrep -f zenity >/dev/null && break; done
sleep 1; pkill -f zenity
B=$(basename "$F")
W=""; for i in $(seq 1 90); do sleep 1; W=$(xdotool search --name "^$B" 2>/dev/null | head -1); [ -n "$W" ] && break; done
[ -z "$W" ] && { echo "NO WINDOW"; exit 1; }
sleep 4; xdotool windowmove $W 0 0; sleep 0.5; xdotool windowsize $W 1600 1000; sleep 3
if [ "$IDX" != none ]; then
  xdotool mousemove 300 ${DY:-394} click 1; sleep 0.8; xdotool key ctrl+Left; sleep 0.8; xdotool key Home; sleep 0.8
  if [ "$IDX" = end ]; then xdotool key End; else for i in $(seq 1 $IDX); do xdotool key Down; sleep 0.4; done; fi
  sleep 0.5; xdotool key shift+Right; sleep 1.5
fi
import -window root "$OUT"
flatpak kill org.wireshark.Wireshark 2>/dev/null; pkill -f dbus-run-session; sleep 2
