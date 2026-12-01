#!/usr/bin/env bash
# walk_config.c 的回归测试：严格告警 + ASan/UBSan，正常样例与三种坏输入。
set -euo pipefail
cd "$(dirname "$0")"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
cc -std=c99 -Wall -Wextra -Werror -O2 walk_config.c -o "$T/w"
cc -std=c99 -Wall -Wextra -Werror -g -fsanitize=address,undefined -fno-omit-frame-pointer walk_config.c -o "$T/wa"
"$T/w" > "$T/out.txt"
diff -u walk_config.expected "$T/out.txt"
"$T/wa" > /dev/null
python3 - "$T" <<'PY'
import sys, pathlib
t = pathlib.Path(sys.argv[1])
good = bytes.fromhex(
    "09023B00020100A032" "090400000103010100" "092101010001223F00" "0705810308000A"
    "090401000103010200" "092101010001223200" "0705820308000A")
assert len(good) == 59, len(good)
(t / "good.bin").write_bytes(good)                                         # 与内置样例相同，走文件输入路径
(t / "short.bin").write_bytes(good[:9])                                    # 只读了 9 字节：总长 59 > 9
bad = bytearray(good); bad[9] = 0; (t / "zero.bin").write_bytes(bad)       # bLength = 0：不检查就死循环
bad = bytearray(good); bad[52] = 0x40; (t / "over.bin").write_bytes(bad)   # 最后一个描述符越过 wTotalLength
PY
for c in short:-2 zero:-3 over:-3; do
  f=${c%%:*}; want=${c##*:}
  if "$T/wa" "$T/$f.bin" > /dev/null 2> "$T/err"; then echo "FAIL $f 应失败"; exit 1; fi
  grep -q "解析失败：$want" "$T/err" || { echo "FAIL $f"; cat "$T/err"; exit 1; }
  echo "ok  $f → $want"
done
"$T/wa" "$T/good.bin" | diff -u walk_config.expected -
echo "ok  sample + file input（ASan/UBSan 无报告）"
