#!/usr/bin/env python3
"""合成、封装、字幕，以及给网页播放器的数据。

synth 会访问 Azure Speech。没有密钥就不要调用。export 不访问网络。
"""
from __future__ import annotations

import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from covers import write_covers
from parse import ROOT, Course, Episode, estimate, script_hash

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "usbtree-audio-course"
SITE_DATA = ROOT / "site" / "src" / "data" / "audio-courses"
SITE_PUBLIC = ROOT / "site" / "public" / "audio-courses"

PREFERRED = (
    ("riff-48khz-16bit-mono-pcm", 48000),
    ("riff-24khz-16bit-mono-pcm", 24000),
)


def _gaps(course: Course) -> dict[str, float]:
    g = course.raw.get("gaps") or {}
    return {
        "lead_in": float(g.get("lead_in", 0.40)),
        "sentence": float(g.get("sentence", 0.26)),
        "chapter": float(g.get("chapter", 0.85)),
        "lead_out": float(g.get("lead_out", 0.80)),
    }


def _voice(course: Course) -> dict:
    return course.raw["voice"]


def azure_key(voice: dict) -> tuple[str, str]:
    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    region = os.environ.get("AZURE_SPEECH_REGION", "").strip() or voice.get("region", "")
    envf = Path.home() / ".azure-speech" / "env"
    if envf.exists():
        mode = envf.stat().st_mode & 0o077
        if mode:
            print("警告：~/.azure-speech/env 对其他用户可读。建议 chmod 600。密钥不会打印。", file=sys.stderr)
        kv = dict(ln.split("=", 1) for ln in envf.read_text().splitlines() if "=" in ln and not ln.strip().startswith("#"))
        key = key or kv.get("AZURE_SPEECH_KEY", "").strip()
        region = region or kv.get("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        raise SystemExit("需要 AZURE_SPEECH_KEY（环境变量或 ~/.azure-speech/env）以及区域。不要把密钥写进仓库。")
    return key, region


_last_call = [0.0]
_format_state: dict = {}


def _pcm_of(raw_wav: bytes, rate: int) -> bytes:
    af = (
        "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02,"
        "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse"
    )
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "pipe:0", "-af", af, "-ar", str(rate), "-ac", "1", "-f", "s16le", "pipe:1"],
        input=raw_wav, capture_output=True, check=True,
    ).stdout


def _request(region: str, key: str, ssml: str, fmt: str) -> bytes:
    per_min = 20
    wait = (60.0 / per_min) - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml.encode("utf-8"),
        method="POST",
        headers={
            "Ocp-Apim-Subscription-Key": key,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": fmt,
            "User-Agent": "usbtree-audio-course",
        },
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def synth_sentence(course: Course, text: str, voice: dict | None = None) -> tuple[bytes, int]:
    """返回去首尾静音的 PCM，以及采样率。Dragon HD 不用 WordBoundary。"""
    voice = voice or _voice(course)
    global _format_state
    if not _format_state:
        name = voice.get("output_format") or PREFERRED[0][0]
        rate = 48000 if "48khz" in name else 24000
        _format_state = {"format": name, "rate": rate, "fallback": False, "reason": None}
    fmt = _format_state["format"]
    rate = _format_state["rate"]
    ident = [voice["name"], voice.get("rate") or "+0%", voice.get("xml_lang"), fmt, text]
    h = hashlib.sha1(json.dumps(ident, ensure_ascii=False).encode()).hexdigest()[:24]
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / f"{h}.pcm"
    if dest.exists() and dest.stat().st_size > 1000:
        return dest.read_bytes(), rate
    key, region = azure_key(voice)
    body = escape(text)
    spd = voice.get("rate") or "+0%"
    if spd not in ("+0%", "0%", "-0%"):
        body = f"<prosody rate='{spd}'>{body}</prosody>"
    ssml = (
        "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
        f"xml:lang='{voice.get('xml_lang', 'zh-CN')}'>"
        f"<voice name='{voice['name']}'>{body}</voice></speak>"
    )
    raw = None
    for attempt in range(8):
        try:
            raw = _request(region, key, ssml, fmt)
            break
        except urllib.error.HTTPError as e:
            print(f"    HTTP {e.code}（第 {attempt + 1} 次）", file=sys.stderr)
            if e.code in (400, 401, 403) and not _format_state["fallback"]:
                fb = voice.get("fallback_format") or PREFERRED[1][0]
                print(f"    该格式或声音被拒绝。改用 {fb}。不更换声音，也不更换 SKU。", file=sys.stderr)
                _format_state = {
                    "format": fb,
                    "rate": 24000 if "24khz" in fb else 48000,
                    "fallback": True,
                    "reason": f"HTTP {e.code} on {fmt}",
                }
                fmt = _format_state["format"]
                rate = _format_state["rate"]
                h = hashlib.sha1(json.dumps([voice["name"], spd, voice.get("xml_lang"), fmt, text], ensure_ascii=False).encode()).hexdigest()[:24]
                dest = CACHE / f"{h}.pcm"
                continue
            if e.code in (400, 401, 403):
                raise SystemExit(f"回退格式仍被拒绝（HTTP {e.code}）。停止。不改用付费 SKU。")
            time.sleep(8 * (attempt + 1))
        except Exception as e:
            print(f"    网络重试 {attempt + 1}：{type(e).__name__}", file=sys.stderr)
            time.sleep(8 * (attempt + 1))
    else:
        raise SystemExit(f"合成失败：{text[:24]}")
    pcm = _pcm_of(raw, rate)
    dest.write_bytes(pcm)
    return pcm, rate


def _silence(sec: float, rate: int) -> bytes:
    return b"\x00\x00" * int(round(sec * rate))


def assemble(course: Course, ep: Episode, voice: dict | None = None, subdir: str = "") -> dict:
    if shutil.which("ffmpeg") is None:
        raise SystemExit("需要 ffmpeg")
    g = _gaps(course)
    pcm = io.BytesIO()
    rate = None
    cues = []
    chunks: list[tuple[str, bytes]] = []
    for i, cue in enumerate(ep.cues):
        clip, rate = synth_sentence(course, cue.spoken, voice)
        kind = "gap-chapter" if i and cue.chapter_index != ep.cues[i - 1].chapter_index else "gap"
        if i == 0:
            chunks.append(("lead", _silence(g["lead_in"], rate)))
        else:
            sec = g["chapter"] if kind == "gap-chapter" else g["sentence"]
            chunks.append(("gap", _silence(sec, rate)))
        chunks.append(("cue", clip))
    chunks.append(("tail", _silence(g["lead_out"], rate)))
    samples = 0
    cue_i = 0
    for kind, blob in chunks:
        n = len(blob) // 2
        if kind == "cue":
            cues.append({
                "start": round(samples / rate, 3),
                "end": round((samples + n) / rate, 3),
                "subtitle": ep.cues[cue_i].subtitle,
                "spoken": ep.cues[cue_i].spoken,
            })
            cue_i += 1
        pcm.write(blob)
        samples += n
    voice = voice or _voice(course)
    masters = course.dir / "masters"
    masters.mkdir(parents=True, exist_ok=True)
    wav_name = f"{ep.id}.en.wav" if subdir == "en" else f"{ep.id}.wav"
    wav_path = masters / wav_name
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.getvalue())
    duration = samples / rate
    state_name = "synth-format.en.json" if subdir == "en" else "synth-format.json"
    state_path = course.dir / state_name
    state_path.write_text(json.dumps({
        "voice": voice["name"],
        "region": voice.get("region"),
        "requested": voice.get("output_format"),
        "used": _format_state.get("format"),
        "sample_rate_hz": rate,
        "fallback": bool(_format_state.get("fallback")),
        "reason": _format_state.get("reason"),
        "word_boundary": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pub = course.dir / "publish" / ep.id
    if subdir:
        pub = pub / subdir
    pub.mkdir(parents=True, exist_ok=True)
    timing = {
        "v": 1,
        "status": "measured",
        "voice": voice["name"],
        "format": _format_state.get("format"),
        "sampleRateHz": rate,
        "duration": round(duration, 3),
        "cues": cues,
    }
    (pub / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_subs(pub, cues)
    _encode(course, ep, wav_path, rate, pub)
    print(f"  母带 {wav_path.relative_to(ROOT)}（不入库） 时长 {duration / 60:.1f} 分钟")
    return timing


def _ts_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ts_vtt(sec: float) -> str:
    return _ts_srt(sec).replace(",", ".")


def _write_subs(pub: Path, cues: list[dict]) -> None:
    srt, vtt, lrc = [], ["WEBVTT", ""], []
    for i, c in enumerate(cues, start=1):
        srt.append(f"{i}\n{_ts_srt(c['start'])} --> {_ts_srt(c['end'])}\n{c['subtitle']}\n")
        vtt.append(f"{_ts_vtt(c['start'])} --> {_ts_vtt(c['end'])}\n{c['subtitle']}\n")
        mm = int(c["start"] // 60)
        ss = c["start"] - mm * 60
        lrc.append(f"[{mm:02d}:{ss:05.2f}]{c['subtitle']}")
    (pub / "audio.srt").write_text("\n".join(srt) + "\n", encoding="utf-8")
    (pub / "audio.vtt").write_text("\n".join(vtt) + "\n", encoding="utf-8")
    (pub / "audio.lrc").write_text("\n".join(lrc) + "\n", encoding="utf-8")


def _encode(course: Course, ep: Episode, wav: Path, rate: int, pub: Path) -> None:
    enc = course.raw.get("encode") or {}
    br = enc.get("platform_bitrate") or "128k"
    limit = int(float(enc.get("pages_max_mib") or 24) * 1024 * 1024)
    voice = _voice(course)
    title = ep.title
    album = course.raw.get("album_title") or course.id
    common = [
        "-c:a", "libmp3lame", "-b:a", br, "-write_xing", "0", "-id3v2_version", "3",
        "-metadata", f"title={title}",
        "-metadata", f"album={album}",
        "-metadata", f"artist={course.raw.get('artist', 'USBTree')}",
        "-metadata", f"album_artist={course.raw.get('album_artist', 'USBTree')}",
        "-metadata", f"track={ep.id[:2]}",
    ]
    platform = pub / "download.mp3"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(wav), *common, str(platform)],
        check=True,
    )
    web_name = "audio.mp3"
    web = pub / web_name
    if platform.stat().st_size < limit:
        shutil.copyfile(platform, web)
    else:
        for fallback in enc.get("web_fallback_bitrates") or ["96k", "64k"]:
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(wav),
                 "-c:a", "libmp3lame", "-b:a", fallback, "-write_xing", "0", "-id3v2_version", "3",
                 "-metadata", f"title={title}", "-metadata", f"album={album}",
                 "-metadata", "artist=USBTree", "-metadata", "album_artist=USBTree",
                 "-metadata", f"track={ep.id[:2]}", str(web)],
                check=True,
            )
            if web.stat().st_size < limit:
                print(f"  网页稿改用 {fallback}，因为 {br} 超过 {limit} 字节")
                break
        else:
            raise SystemExit(f"{ep.id} 的网页 MP3 仍超过 Pages 单文件上限，停止复制。")
    # 平台稿留在 publish/，gitignore。网页稿在 export 时若低于上限才复制到 site/public。


def synth_course(course: Course, only: str | None, lang: str = "zh") -> None:
    if lang == "en":
        voice = course.raw.get("en_voice") or {}
        if voice.get("name") != "en-US-AvaMultilingualNeural":
            raise SystemExit("英文合成只使用 en-US-AvaMultilingualNeural")
        azure_key(voice)
        episodes = course.en_episodes
    else:
        voice = None
        azure_key(_voice(course))  # 尽早失败，且不打印密钥
        episodes = course.episodes
    for ep in episodes:
        if only and ep.id != only:
            continue
        print(f"合成 {lang} {ep.id} · {len(ep.cues)} 句")
        assemble(course, ep, voice=voice, subdir="en" if lang == "en" else "")
    export_course(course)


def _md_to_html(md: str, ep_dir: Path) -> str:
    def repl_link(m: re.Match) -> str:
        text, url = m.group(1), m.group(2)
        if not url.startswith("http"):
            target = (ep_dir / url).resolve()
            try:
                rel = target.relative_to(ROOT)
            except ValueError:
                rel = None
            if rel is not None and rel.suffix == ".md":
                url = "/" + rel.with_suffix("").as_posix() + "/"
            elif rel is not None:
                url = "/" + rel.as_posix()
        return f'<a href="{html.escape(url, quote=True)}">{html.escape(text)}</a>'

    lines = md.splitlines()
    out: list[str] = []
    para: list[str] = []
    in_ul = False

    def flush_para() -> None:
        nonlocal para
        if para:
            text = " ".join(para)
            text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)
            out.append(f"<p>{text}</p>")
            para = []

    for line in lines:
        if line.startswith("## "):
            flush_para()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h3>{html.escape(line[3:].strip())}</h3>")
            continue
        if line.startswith("- "):
            flush_para()
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, html.escape(line[2:].strip()))
            out.append(f"<li>{item}</li>")
            continue
        if not line.strip():
            flush_para()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            continue
        if in_ul:
            out.append("</ul>")
            in_ul = False
        para.append(html.escape(line.strip()))
    flush_para()
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def _public_episode(course: Course, ep: Episode, rel: str | None = None) -> dict:
    rel = rel or ep.id
    st = estimate(course, ep)
    base = f"/audio-courses/{course.id}"
    pub = course.dir / "publish" / rel
    timing_path = pub / "timing.json"
    measured = None
    if timing_path.exists():
        measured = json.loads(timing_path.read_text(encoding="utf-8"))
        if measured.get("status") != "measured":
            measured = None
    audio_file = pub / "audio.mp3"
    web_mp3 = SITE_PUBLIC / course.id / rel / "audio.mp3"
    # 网页目录里已经有合成好的 MP3 时，不要因为 publish/ 被 gitignore 掉母带就把它标成待生成。
    has_audio = bool(measured) and (audio_file.exists() or web_mp3.exists())
    if has_audio and measured and len(measured.get("cues") or []) != len(ep.cues):
        has_audio = False
    cues = []
    chapters = []
    cursor = 0
    mcues = list((measured or {}).get("cues") or [])
    for i, cue in enumerate(ep.cues):
        m = mcues[i] if has_audio and i < len(mcues) else None
        cues.append({
            "subtitle": cue.subtitle,
            "start": None if not m else m["start"],
            "end": None if not m else m["end"],
        })
    for ch in ep.chapters:
        if not ch.cues:
            continue
        start = None
        if has_audio:
            start = cues[cursor]["start"]
        chapters.append({"title": ch.title, "kind": ch.kind, "cue": cursor, "start": start})
        cursor += len(ch.cues)
    diagrams = []
    for i, cue in enumerate(ep.cues):
        if not cue.diagram:
            continue
        diagrams.append({
            "cue": i,
            "caption": cue.diagram.caption,
            "captionEn": cue.diagram.caption_en,
            "mermaid": cue.diagram.mermaid,
        })
    downloads = {"mp3": None, "srt": None, "vtt": None, "lrc": None}
    web_audio = None
    if has_audio:
        web_audio = f"{base}/{rel}/audio.mp3"
        downloads = {
            "mp3": web_audio,
            "srt": f"{base}/{rel}/audio.srt",
            "vtt": f"{base}/{rel}/audio.vtt",
            "lrc": f"{base}/{rel}/audio.lrc",
        }
    return {
        "id": ep.id,
        "title": ep.title,
        "module": ep.module,
        "coverLabel": ep.cover,
        "cover": f"{base}/{ep.id}-1400.png",
        "status": "ready" if has_audio else "pending",
        "estimateSec": round(st["total_sec"]),
        "durationSec": None if not has_audio else measured.get("duration"),
        "audio": web_audio,
        "downloads": downloads,
        "chapters": chapters,
        "diagrams": diagrams,
        "cues": cues,
        "spec": [{"claim": r.claim, "source": r.source, "note": r.note, "status": r.status} for r in ep.spec],
        "shownotesHtml": _md_to_html(ep.shownotes, ep.path.parent),
    }


_WEB_MEDIA = ("audio.mp3", "audio.srt", "audio.vtt", "audio.lrc", "timing.json")


def _copy_media_dir(src: Path, dest: Path, limit: int) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name in _WEB_MEDIA:
        f = src / name
        if not f.exists():
            raise SystemExit(f"缺少 {f}")
        if name == "audio.mp3" and f.stat().st_size >= limit:
            raise SystemExit(f"{f} 达到 {f.stat().st_size} 字节，不复制到 Pages")
        shutil.copyfile(f, dest / name)


def _copy_web(course: Course, catalog_eps: list[dict]) -> None:
    """把中文和英文网页稿拷到 site/public。publish 被 gitignore 时，保留已经入库的网页文件。"""
    dest = SITE_PUBLIC / course.id
    preserved: dict[str, dict[str, bytes]] = {}
    if dest.exists():
        for ep, meta in zip(course.episodes, catalog_eps):
            slot = dest / ep.id
            keep: dict[str, bytes] = {}
            pub_zh = course.dir / "publish" / ep.id / "audio.mp3"
            if meta.get("status") == "ready" and not pub_zh.exists() and (slot / "audio.mp3").exists():
                for name in _WEB_MEDIA:
                    if (slot / name).exists():
                        keep[name] = (slot / name).read_bytes()
            en_meta = meta.get("en") or {}
            pub_en = course.dir / "publish" / ep.id / "en" / "audio.mp3"
            if en_meta.get("status") == "ready" and not pub_en.exists() and (slot / "en" / "audio.mp3").exists():
                for name in _WEB_MEDIA:
                    f = slot / "en" / name
                    if f.exists():
                        keep[f"en/{name}"] = f.read_bytes()
            if keep:
                preserved[ep.id] = keep
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    covers = course.dir / "covers"
    for name in ("album-1400.png", "album-960.png"):
        shutil.copyfile(covers / name, dest / name)
    for ep in course.episodes:
        shutil.copyfile(covers / f"{ep.id}-1400.png", dest / f"{ep.id}-1400.png")
    limit = int(float((course.raw.get("encode") or {}).get("pages_max_mib") or 24) * 1024 * 1024)
    for ep_id, files in preserved.items():
        slot = dest / ep_id
        slot.mkdir(parents=True, exist_ok=True)
        for name, blob in files.items():
            dest_file = slot / name
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            dest_file.write_bytes(blob)
    for ep, meta in zip(course.episodes, catalog_eps):
        slot = dest / ep.id
        slot.mkdir(parents=True, exist_ok=True)
        if meta.get("status") == "ready" and not (slot / "audio.mp3").exists():
            _copy_media_dir(course.dir / "publish" / ep.id, slot, limit)
        en_meta = meta.get("en") or {}
        if en_meta.get("status") == "ready":
            pub_en = course.dir / "publish" / ep.id / "en"
            if (pub_en / "audio.mp3").exists():
                _copy_media_dir(pub_en, slot / "en", limit)
            elif not (slot / "en" / "audio.mp3").exists():
                raise SystemExit(f"英文 {ep.id} 已标 ready，但 publish 和网页目录都没有 en/audio.mp3")


def _zip_text(course: Course) -> Path:
    pub = course.dir / "publish"
    pub.mkdir(parents=True, exist_ok=True)
    # 文本包同时放在课程目录，网站再复制一份。不含 WAV、MP3、MP4。
    zpath = pub / "album-text.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(pub.rglob("*")):
            if not p.is_file() or p == zpath:
                continue
            if p.suffix.lower() in {".wav", ".mp3", ".mp4", ".m4a"}:
                continue
            z.write(p, f"{course.id}/{p.relative_to(pub).as_posix()}")
        covers = course.dir / "covers"
        for p in sorted(covers.glob("*")):
            if p.suffix.lower() == ".png" or p.suffix.lower() == ".svg":
                z.write(p, f"{course.id}/covers/{p.name}")
        for ep in course.episodes:
            z.write(ep.path, f"{course.id}/script/{ep.path.name}")
    return zpath


def _relink(md: str, src_dir: Path, dest_dir: Path) -> str:
    """节目备注的相对链接按口播稿目录写。文稿放到更深的 publish/ 时，改成从那里出发。"""
    def repl(m: re.Match) -> str:
        text, url = m.group(1), m.group(2)
        if url.startswith(("http://", "https://", "#", "mailto:")):
            return m.group(0)
        target = (src_dir / url.split("#", 1)[0]).resolve()
        rel = Path(os.path.relpath(target, dest_dir.resolve()))
        frag = ""
        if "#" in url:
            frag = "#" + url.split("#", 1)[1]
        return f"[{text}]({rel.as_posix()}{frag})"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl, md)


def _write_publish_text(course: Course) -> None:
    pub = course.dir / "publish"
    if pub.exists():
        for p in pub.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".md", ".txt"}:
                p.unlink()
    pub.mkdir(parents=True, exist_ok=True)
    intro = (course.raw.get("intro") or "").strip()
    disclosure = (course.raw.get("ai_disclosure") or "").strip()
    titles = "\n".join(f"- {ep.title}" for ep in course.episodes)
    limits = course.raw.get("tags") or {}
    limit_lines = []
    for item in limits.get("limits") or []:
        flag = "已核实" if item.get("verified") else "未核实"
        limit_lines.append(f"- （{flag}）{item.get('source')}。{item.get('note')}")
    (pub / "专辑简介.md").write_text(
        f"# {course.raw.get('album_title_mark') or course.raw.get('album_title')}\n\n"
        f"{intro}\n\n{disclosure}\n\n## 曲目\n\n{titles}\n\n"
        f"## 建议标签\n\n{'、'.join(limits.get('suggested') or [])}\n\n"
        "标签个数和字数上限有两种说法，都没有在这次打开官方表单复核：\n\n"
        + "\n".join(limit_lines) + "\n\n"
        "上传时以你看到的表单为准。本仓库不会自动上传到任何平台。\n",
        encoding="utf-8",
    )
    (pub / "上传清单.md").write_text(
        "# 人工上传清单\n\n"
        "不要自动上传。音频合成完成之前，不要把静音文件当成正片传上去。\n\n"
        "- 专辑简介不少于 50 字，并写明人工智能语音合成。\n"
        "- 每一集开头的口播也有同样的说明。简介里再写一遍。\n"
        "- 单集标题不超过 40 字，使用「第01集」这种编号。\n"
        "- 声音简介可以贴本目录里的「文稿.md」和规范核对表。平台若支持富文本，上限常见为约 1 万字。\n"
        "- 封面用 covers 里的 1400 与 960 正方形 PNG，小于 3 MB。不要加二维码、微信号或“精品”角标。\n"
        "- 平台音频用 publish/<集>/download.mp3（合成后才有）：CBR，约 128 kbps，带 ID3。\n"
        "- 若单集 128 kbps 低于 24 MiB，网页用同一文件，并带 -write_xing 0，便于 iPhone 拖动。\n"
        "- 字幕：audio.srt、audio.vtt、audio.lrc，时间轴来自每句 PCM 的采样数，不用 WordBoundary。\n"
        "- 不要上传 WAV 到网页，也不要上传视频成片。\n",
        encoding="utf-8",
    )
    (pub / "README.md").write_text(
        "这一层是给人手工上传的文本包。\n\n"
        "MP3 要等 `python3 tools/audio-course/course.py synth` 在有 Azure 密钥的机器上跑完才出现。\n"
        "WAV 母带在课程目录的 masters/，已 gitignore。\n"
        "本工具不会登录喜马拉雅或任何平台。\n",
        encoding="utf-8",
    )
    for ep in course.episodes:
        slot = pub / ep.id
        slot.mkdir(parents=True, exist_ok=True)
        lines = [f"# {ep.title}", "", disclosure, ""]
        for ch in ep.chapters:
            lines.append(f"## {ch.title}")
            lines.append("")
            for cue in ch.cues:
                lines.append(cue.subtitle)
                lines.append("")
                if cue.diagram:
                    lines.append(cue.diagram.caption)
                    lines.append("")
                    lines.append("```mermaid")
                    lines.append(cue.diagram.mermaid.rstrip())
                    lines.append("```")
                    lines.append("")
        lines.append("## 规范核对")
        lines.append("")
        lines.append("| 说法 | 出处 | 要点 | 状态 |")
        lines.append("|---|---|---|---|")
        for row in ep.spec:
            lines.append(f"| {row.claim} | {row.source} | {row.note} | {row.status} |")
        lines.append("")
        lines.append(_relink(ep.shownotes, ep.path.parent, slot))
        (slot / "文稿.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        (slot / "简介.md").write_text(
            f"{ep.title}\n\n{disclosure}\n\n"
            "这一集是口语课，不是文章照读。关键数字见文稿末尾的规范核对表。\n"
            "若本目录还没有 download.mp3，说明语音还没合成，请不要上传占位音频。\n",
            encoding="utf-8",
        )
        if not (slot / "timing.json").exists():
            (slot / "timing.json").write_text(json.dumps({
                "v": 1,
                "status": "pending",
                "voice": _voice(course)["name"],
                "format": None,
                "sampleRateHz": None,
                "duration": None,
                "cues": [{"subtitle": c.subtitle, "spoken": c.spoken, "start": None, "end": None} for c in ep.cues],
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        en_ep = next((item for item in course.en_episodes if item.id == ep.id), None)
        if en_ep:
            en_slot = slot / "en"
            en_slot.mkdir(parents=True, exist_ok=True)
            en_lines = [f"# {en_ep.title}", ""]
            for ch in en_ep.chapters:
                en_lines.append(f"## {ch.title}")
                en_lines.append("")
                for cue in ch.cues:
                    en_lines.append(cue.subtitle)
                    en_lines.append("")
                    if cue.diagram:
                        en_lines.append(cue.diagram.caption_en or cue.diagram.caption)
                        en_lines.append("")
                        en_lines.append("```mermaid")
                        en_lines.append(cue.diagram.mermaid.rstrip())
                        en_lines.append("```")
                        en_lines.append("")
            (en_slot / "script.md").write_text("\n".join(en_lines).strip() + "\n", encoding="utf-8")
            if not (en_slot / "timing.json").exists():
                en_voice = course.raw.get("en_voice") or {}
                (en_slot / "timing.json").write_text(json.dumps({
                    "v": 1,
                    "status": "pending",
                    "voice": en_voice.get("name"),
                    "format": None,
                    "sampleRateHz": None,
                    "duration": None,
                    "cues": [{"subtitle": c.subtitle, "spoken": c.spoken, "start": None, "end": None} for c in en_ep.cues],
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_course(course: Course) -> None:
    print(f"导出 {course.id}")
    write_covers(course)
    _write_publish_text(course)
    en_by_id = {ep.id: ep for ep in course.en_episodes}
    eps = []
    for ep in course.episodes:
        row = _public_episode(course, ep)
        if ep.id in en_by_id:
            row["en"] = _public_episode(course, en_by_id[ep.id], rel=f"{ep.id}/en")
        eps.append(row)
    for i, ep in enumerate(eps):
        ep["prev"] = eps[i - 1]["id"] if i else None
        ep["next"] = eps[i + 1]["id"] if i + 1 < len(eps) else None
    _copy_web(course, eps)
    zpath = _zip_text(course)
    limit = int(float((course.raw.get("encode") or {}).get("pages_max_mib") or 24) * 1024 * 1024)
    text_url = None
    if zpath.stat().st_size < limit:
        web_zip = SITE_PUBLIC / course.id / "album-text.zip"
        shutil.copyfile(zpath, web_zip)
        text_url = f"/audio-courses/{course.id}/album-text.zip"
    else:
        print("  文本包超过 Pages 上限，不放到网站。")
    catalog_path = SITE_DATA / "catalog.json"
    catalog = {"hash": "", "courses": []}
    if catalog_path.exists():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    entry = {
        "id": course.id,
        "lang": course.raw.get("lang") or "zh",
        "title": course.raw.get("album_title"),
        "titleMark": course.raw.get("album_title_mark") or course.raw.get("album_title"),
        "intro": (course.raw.get("intro") or "").strip(),
        "aiDisclosure": (course.raw.get("ai_disclosure") or "").strip(),
        "sitePath": course.raw.get("site_path"),
        "cover": f"/audio-courses/{course.id}/album-1400.png",
        "coverSmall": f"/audio-courses/{course.id}/album-960.png",
        "textPack": text_url,
        "voice": _voice(course)["name"],
        "formatStatus": _voice(course).get("format_status"),
        "episodes": eps,
    }
    courses = [c for c in catalog.get("courses") or [] if c.get("id") != course.id]
    courses.append(entry)
    courses.sort(key=lambda c: c["id"])
    blob = {"hash": script_hash(course) if len(courses) == 1 else catalog.get("hash"), "courses": courses}
    # 多课程时 hash 用各课程文件拼起来，校验按课程单独算。
    blob["hashes"] = {c["id"]: _hash_for(c["id"]) for c in courses}
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(blob, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  播放器数据 {catalog_path.relative_to(ROOT)}")


def _hash_for(course_id: str) -> str:
    from parse import discover, load_course
    return script_hash(load_course(discover(course_id)[0]))
