#!/usr/bin/env python3
"""检查一门音频课的稿、封面、播放器数据和（若已合成）时间轴。不调用语音服务。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from parse import ROOT, Course, module_map, script_hash, track_modules
from spoken import self_test

SITE_DATA = ROOT / "site" / "src" / "data" / "audio-courses" / "catalog.json"
SITE_PUBLIC = ROOT / "site" / "public" / "audio-courses"
PAGES_LIMIT = 25 * 1024 * 1024
REQUIRED = {
    "core-phy": ["TATTDB", "100", "7.1.7.3", "7.1.9", "8.3.5"],
    "core-packet": ["1023", "1024", "8.4.4", "NYET", "PING"],
    "core-desc": ["bit12", "9.6.6", "5.7.4"],
    "core-enum": ["00000", "00001", "00010", "00011", "00100"],
}
STATUSES = {"已核对", "知识树", "待核实"}


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not png")
    w = int.from_bytes(data[16:20], "big")
    h = int.from_bytes(data[20:24], "big")
    return w, h


def validate_course(course: Course) -> int:
    errors: list[str] = []
    for msg in self_test():
        errors.append(msg)
    raw = course.raw
    intro = (raw.get("intro") or "").strip()
    if len(intro) < 50:
        errors.append(f"专辑简介 {len(intro)} 字，需要至少 50")
    if "人工智能" not in (raw.get("ai_disclosure") or ""):
        errors.append("专辑 ai_disclosure 需要写明人工智能语音合成")
    voice = raw.get("voice") or {}
    if voice.get("name") != "zh-CN-Xiaochen:DragonHDLatestNeural":
        errors.append("声音必须保持 zh-CN-Xiaochen:DragonHDLatestNeural")
    if voice.get("region") != "southeastasia":
        errors.append("区域必须保持 southeastasia")
    if "DragonHDOmni" in json.dumps(voice) or "Flash" in json.dumps(voice):
        errors.append("不要改用 Omni 或 Flash")
    mods = list(raw.get("modules") or [])
    if [ep.module for ep in course.episodes] != mods:
        errors.append("分集 module 顺序要和 course.yaml 的 modules 一致")
    track = track_modules(str(raw.get("track_id") or ""))
    if raw.get("order", "contiguous") == "contiguous" and track:
        if mods[0] not in track:
            errors.append(f"模块 {mods[0]} 不在路线 {raw.get('track_id')}")
        else:
            i = track.index(mods[0])
            if track[i:i + len(mods)] != mods:
                errors.append("modules 必须是 curriculum 里该路线的连续一段")
    known = module_map()
    max_title = int(raw.get("episode_title_max_chars") or 40)
    for ep in course.episodes:
        if len(ep.title) > max_title:
            errors.append(f"{ep.id} 标题 {len(ep.title)} 字，上限 {max_title}：{ep.title}")
        if not ep.title.startswith("第") or "集" not in ep.title[:6]:
            errors.append(f"{ep.id} 标题要用「第01集」这种样式")
        if not ep.cues or "人工智能" not in ep.cues[0].subtitle:
            errors.append(f"{ep.id} 第一句要披露人工智能语音")
        kinds = {ch.kind for ch in ep.chapters}
        for need in ("open", "learn", "recap", "next"):
            if need not in kinds:
                errors.append(f"{ep.id} 缺少章节类型 {need}")
        if len(ep.spec) < 5:
            errors.append(f"{ep.id} 规范核对表过短")
        for row in ep.spec:
            if row.status not in STATUSES:
                errors.append(f"{ep.id} 核对状态无法识别：{row.status}")
            if row.status == "待核实" and "口播不念" not in row.note and "口播不念" not in row.claim:
                errors.append(f"{ep.id} 待核实行要写明口播不念：{row.claim[:24]}")
        for cue in ep.cues:
            if "待核实" in cue.subtitle:
                errors.append(f"{ep.id} 口播里出现了「待核实」：{cue.subtitle}")
            if re.search(r"\d\s*[~～]\s*\d", cue.subtitle):
                errors.append(f"{ep.id} 数字范围要用连接号 –，不要用 ~：{cue.subtitle}")
            if len(cue.subtitle) > 42:
                errors.append(f"{ep.id} 字幕 {len(cue.subtitle)} 字，手机上会过长：{cue.subtitle}")
        mod = known.get(ep.module)
        if not mod:
            errors.append(f"{ep.id} 模块 {ep.module} 不在 curriculum.yaml")
        else:
            for rel in mod.get("lessons") or []:
                if re.search(r"速查表|tech-doc/", rel) and rel not in ep.shownotes_only:
                    errors.append(f"{ep.id} 的 {rel} 应放在 shownotes_only，不要单独成集")
        for rel in ep.sources + ep.shownotes_only:
            if not (ROOT / rel).exists():
                errors.append(f"{ep.id} 找不到来源 {rel}")
        blob = ep.raw
        for token in REQUIRED.get(ep.module, []):
            if token not in blob:
                errors.append(f"{ep.id} 核对表或口播缺少必要事实「{token}」")
        # 稿内相对链接
        for link in re.findall(r"\]\(([^)#][^)]*)\)", ep.raw):
            if link.startswith("http"):
                continue
            if not (ep.path.parent / link).exists():
                errors.append(f"{ep.id} 断链 {link}")
        fences = ep.raw.count("```")
        if fences % 2:
            errors.append(f"{ep.id} 代码围栏未闭合")
    covers = course.dir / "covers"
    limit_bytes = int(raw.get("cover_max_bytes") or 3_000_000)
    for name, px in (("album-1400.png", 1400), ("album-960.png", 960)):
        p = covers / name
        if not p.exists():
            errors.append(f"缺少封面 {p.relative_to(ROOT)}，先运行 export")
            continue
        if p.stat().st_size > limit_bytes:
            errors.append(f"{name} 超过 3 MB")
        try:
            w, h = _png_size(p)
        except ValueError:
            errors.append(f"{name} 不是 PNG")
            continue
        if (w, h) != (px, px):
            errors.append(f"{name} 尺寸 {w}×{h}，期望 {px}×{px}")
    for ep in course.episodes:
        p = covers / f"{ep.id}-1400.png"
        if not p.exists():
            errors.append(f"缺少分集封面 {ep.id}")
            continue
        w, h = _png_size(p)
        if w != h or w < 960:
            errors.append(f"{ep.id} 封面 {w}×{h}，需要正方形且至少 960")
        if p.stat().st_size > limit_bytes:
            errors.append(f"{ep.id} 封面超过 3 MB")
    for p in list((ROOT / "audio-courses").rglob("*")) + list(SITE_PUBLIC.rglob("*") if SITE_PUBLIC.exists() else []):
        if p.suffix.lower() == ".mp4" or p.name == "vertical.mp4":
            errors.append(f"音频课目录里不该有视频：{p}")
        if p.is_file() and SITE_PUBLIC in p.parents and p.stat().st_size >= PAGES_LIMIT:
            errors.append(f"将部署到 Pages 的文件超过 25 MiB：{p}")
    if not SITE_DATA.exists():
        errors.append("缺少 site/src/data/audio-courses/catalog.json，先运行 export")
    else:
        catalog = json.loads(SITE_DATA.read_text(encoding="utf-8"))
        got = (catalog.get("hashes") or {}).get(course.id)
        expect = script_hash(course)
        if got != expect:
            errors.append("播放器数据与口播稿不一致，请重新 export")
        entry = next((c for c in catalog.get("courses") or [] if c.get("id") == course.id), None)
        if not entry:
            errors.append("catalog.json 没有这门课")
        else:
            ids = [ep["id"] for ep in entry.get("episodes") or []]
            if ids != [ep.id for ep in course.episodes]:
                errors.append("catalog 的分集顺序和 course.yaml 不一致")
            for ep_meta, ep in zip(entry.get("episodes") or [], course.episodes):
                if ep_meta["title"] != ep.title:
                    errors.append(f"{ep.id} 播放器标题不一致")
                if len(ep_meta.get("cues") or []) != len(ep.cues):
                    errors.append(f"{ep.id} 播放器句子数不一致")
                pub = course.dir / "publish" / ep.id
                audio = pub / "audio.mp3"
                web = SITE_PUBLIC / course.id / ep.id / "audio.mp3"
                if ep_meta["status"] == "pending":
                    if ep_meta.get("audio") or web.exists():
                        errors.append(f"{ep.id} 标记为待生成，但播放器或网页目录已有音频")
                    for ext in ("srt", "vtt", "lrc"):
                        if (pub / f"audio.{ext}").exists():
                            errors.append(f"{ep.id} 在没有实测时间轴时不应提交 audio.{ext}")
                else:
                    _check_measured(ep, pub, web, errors)
            pack = entry.get("textPack")
            if pack:
                rel = pack.lstrip("/")
                if not (ROOT / "site" / "public" / rel).exists():
                    errors.append(f"文本包链接不存在：{pack}")
    if errors:
        print(f"{course.id} 未通过，{len(errors)} 项：")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"{course.id} 通过（口播、核对表、封面、播放器数据）")
    return 0


def _check_measured(ep, pub: Path, web: Path, errors: list[str]) -> None:
    timing = json.loads((pub / "timing.json").read_text(encoding="utf-8"))
    if timing.get("status") != "measured":
        errors.append(f"{ep.id} 状态为 ready 但 timing 不是 measured")
        return
    if len(timing.get("cues") or []) != len(ep.cues):
        errors.append(f"{ep.id} 时间轴句数和口播不一致")
    for ext in ("srt", "vtt", "lrc"):
        p = pub / f"audio.{ext}"
        if not p.exists():
            errors.append(f"{ep.id} 缺少 {ext}")
    if not web.exists():
        errors.append(f"{ep.id} 网页目录没有 audio.mp3")
        return
    if web.stat().st_size >= PAGES_LIMIT:
        errors.append(f"{ep.id} 网页 MP3 超过 25 MiB")
    if shutil.which("ffprobe") is None:
        errors.append("已有 MP3 但找不到 ffprobe")
        return
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(web)],
        capture_output=True, text=True, check=False,
    )
    if probe.returncode != 0:
        errors.append(f"{ep.id} ffprobe 失败")
        return
    duration = float(json.loads(probe.stdout)["format"]["duration"])
    last = timing["cues"][-1]["end"]
    if abs(duration - float(timing["duration"])) > 0.4:
        errors.append(f"{ep.id} MP3 时长 {duration:.2f} 与 timing {timing['duration']} 不一致")
    if duration + 0.05 < last:
        errors.append(f"{ep.id} MP3 比最后一条字幕还短")
    # 静音占位：整段 RMS 过低就拒绝
    if shutil.which("ffmpeg"):
        vol = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(web), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?) dB", vol.stderr)
        if m and float(m.group(1)) < -45:
            errors.append(f"{ep.id} MP3 平均音量 {m.group(1)} dB，像是静音占位，不要入库")
