#!/usr/bin/env python3
"""USBTree 音频课：从口播稿到字幕、母带和网页数据。

  python3 tools/audio-course/course.py --dry-run
  python3 tools/audio-course/course.py --dry-run usb-beginner
  python3 tools/audio-course/course.py gather usb-beginner
  python3 tools/audio-course/course.py export usb-beginner
  python3 tools/audio-course/course.py covers usb-beginner
  python3 tools/audio-course/course.py synth usb-beginner
  python3 tools/audio-course/course.py validate usb-beginner
  python3 tools/audio-course/course.py self-test

合成需要本机 ~/.azure-speech/env，本脚本不会打印密钥。没有密钥时不要用 synth。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from parse import (  # noqa: E402
    discover,
    estimate,
    fmt_min,
    gather_lines,
    load_course,
)
from spoken import self_test  # noqa: E402


def _course_arg(argv: list[str]) -> str | None:
    args = [a for a in argv if not a.startswith("-")]
    return args[0] if args else None


def cmd_dry(course_id: str | None) -> int:
    paths = discover(course_id)
    grand_chars = 0
    grand_calls = 0
    for path in paths:
        course = load_course(path)
        month = int((course.raw.get("budget") or {}).get("neural_chars_per_month") or 500_000)
        per_min = int((course.raw.get("budget") or {}).get("f0_rest_per_min") or 20)
        print(f"课程 {course.id} · {course.raw.get('album_title_mark') or course.raw.get('album_title')}")
        print(f"  语速假设 {float((course.raw.get('estimate') or {}).get('chars_per_sec') or 4.2)} 字/秒（估算，不是实测）")
        total_c = 0
        total_n = 0
        total_s = 0.0
        for ep in course.episodes:
            st = estimate(course, ep)
            total_c += st["chars"]
            total_n += st["sentences"]
            total_s += st["total_sec"]
            wall = st["f0_calls"] / per_min
            print(f"  {ep.id}")
            print(f"    标题 {ep.title}（{len(ep.title)} 字）")
            print(f"    句子 {st['sentences']}")
            print(f"    朗读稿 {st['chars']} 字")
            print(f"    估算时长 {fmt_min(st['total_sec'])} 分钟（口播 {fmt_min(st['speech_sec'])} + 停顿 {st['gap_sec']:.0f} 秒）")
            print(f"    估算 F0 REST {st['f0_calls']} 次（约 {per_min} 次/分钟，墙钟至少 {wall:.1f} 分钟）")
        share = 100.0 * total_c / month if month else 0
        print(f"  合计 {len(course.episodes)} 集，{total_n} 句，朗读稿 {total_c} 字，估算 {fmt_min(total_s)} 分钟")
        print(f"  约占神经语音月额度 {month} 字的 {share:.1f}%。合成前请再看一眼剩余额度。")
        if share >= 80:
            print("  警告：这一课会吃掉月额度的一大部分。确认之后再合成。")
        grand_chars += total_c
        grand_calls += total_n
    print("未调用语音服务。WAV 和 MP3 要等 synth。")
    return 0


def cmd_gather(course_id: str | None) -> int:
    for path in discover(course_id):
        course = load_course(path)
        print("\n".join(gather_lines(course)))
    return 0


def main(argv: list[str]) -> int:
    if "--self-test" in argv or (argv and argv[0] == "self-test"):
        bad = self_test()
        if bad:
            print("\n".join(bad))
            return 1
        print("spoken 自测通过")
        if argv == ["self-test"] or argv == ["--self-test"]:
            return 0
    if "--dry-run" in argv or (argv and argv[0] == "dry-run"):
        return cmd_dry(_course_arg([a for a in argv if a not in {"--dry-run", "dry-run"}]))
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    course_id = _course_arg(rest)
    if cmd == "gather":
        return cmd_gather(course_id)
    if cmd == "export":
        from build import export_course
        for path in discover(course_id):
            export_course(load_course(path))
        return 0
    if cmd == "covers":
        from build import write_covers
        for path in discover(course_id):
            write_covers(load_course(path))
        return 0
    if cmd == "synth":
        from build import synth_course
        only = None
        if "--episode" in rest:
            i = rest.index("--episode")
            only = rest[i + 1]
        lang = "zh"
        if "--lang" in rest:
            i = rest.index("--lang")
            lang = rest[i + 1]
        for path in discover(course_id):
            synth_course(load_course(path), only, lang)
        return 0
    if cmd == "validate":
        from validate import validate_catalog_membership, validate_course
        rc = 0
        paths = discover(course_id)
        ids: list[str] = []
        for path in paths:
            course = load_course(path)
            ids.append(course.id)
            rc |= validate_course(course)
        # 不带课程 id 时，第 17 项要覆盖目录里的每一门，不能只查 usb-beginner。
        if course_id is None:
            rc |= validate_catalog_membership(ids)
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
