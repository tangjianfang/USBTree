#!/usr/bin/env python3
"""中文旁白：逐句 TTS → 时长表（驱动场景等待）→ 按字幕时间轴混音并响度归一。

声音与引擎在 videos/videos.yaml 顶部的 voice: 段配置；换声音/换引擎后重跑 render.sh 即可。

  python3 videos/tools/voiceover.py tts  <id> <dry.cues.json>   # 逐句合成，写 videos/voice/timing/<id>.json
  python3 videos/tools/voiceover.py mix  <id> <final.cues.json> <out.m4a>   # 按最终时间轴摆放、loudnorm、AAC
  python3 videos/tools/voiceover.py say  "<字幕>"                # 只打印朗读稿（调试读法）

引擎
  edge-tts : 免费，pip install edge-tts；不支持 mstts 风格，输出 24 kHz（混音时升到 48 kHz）
  azure    : Azure AI Speech REST；密钥/区域取 $AZURE_SPEECH_KEY/$AZURE_SPEECH_REGION、~/.azure-speech/env 或 voice.region；
             支持 voice.style（如 narration-professional），输出 48 kHz PCM
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # videos/
sys.path.insert(0, str(HERE.parent / "tools"))
from tts_lang import detect_lang, spoken_en, voice_cfg  # noqa: E402
TIMING = HERE / "voice" / "timing"
CACHE = Path(os.environ.get("USBTREE_VIDEO_OUT", HERE / "out")) / "voice"

# 字幕出现后多久开口、念完后留多久再切下一句（秒）。usbstyle.py 读同一个时长表。
LEAD = 0.25
TAIL = 0.45


# ── 配置 ──────────────────────────────────────────────────────────────
def load_voice_cfg() -> dict:
    text = (HERE / "videos.yaml").read_text(encoding="utf-8")
    m = re.search(r"^voice:\n((?:  \S.*\n)+)", text, re.M)
    cfg = {"engine": "edge-tts", "name": "zh-CN-XiaoxiaoNeural", "rate": "+0%", "style": "", "region": ""}
    if m:
        for ln in m.group(1).splitlines():
            k, _, v = ln.strip().partition(":")
            v = v.split(" #")[0].strip().strip('"').strip("'")
            cfg[k.strip()] = v
    return cfg


# ── 字幕 → 朗读稿 ────────────────────────────────────────────────────
OUTRO_SPOKEN = "以上数值均按官方规范原文核对，具体章节见画面。"

# 整句改写（字幕里有不适合直接朗读的位串、字节）
EXACT = {
    "每个全速包以 SYNC 开头：00000001，线上就是 KJKJKJKK":
        "每个全速包以 SYNC 开头：七个零加一个一，线上就是 K J K J K J K K",
    "接着是 PID：ACK = 0xD2，低位先发 → 0 1 0 0 1 0 1 1":
        "接着是 PID：ACK 等于十六进制 D2，低位先发，依次是 0、1、0、0、1、0、1、1",
    "设备发来 3 个字节：01 05 FB":
        "设备发来 3 个字节：零一、零五、F B",
    "CC 状态稳定 tCCDebounce（100～200 ms）后，Source 才打开 VBUS 输出 5 V":
        "CC 状态稳定 t CC Debounce，也就是 100 到 200 毫秒之后，Source 才打开 V BUS，输出 5 伏",
    "三个按键：每个 1 位、取值 0/1，Report Count 3 × Report Size 1":
        "三个按键：每个 1 位、取值 0 或 1，Report Count 3 乘 Report Size 1",
    # 07–11（2026-12）
    "0x80 表示设备到主机、标准请求、发给设备；读描述符都用它":
        "十六进制 80 表示设备到主机、标准请求、发给设备；读描述符都用它",
    "类请求把类型改成一，接收者通常是接口：所以 HID 请求是 A1 或 21":
        "类请求把类型改成一，接收者通常是接口：所以 HID 请求是 A 一，或者二一",
    "读设备描述符的 8 个字节是：80 06 00 01 00 00 12 00":
        "读设备描述符的 8 个字节是：八零、零六、零零、零一、零零、零零、一二、零零",
    "所以 wValue 是 0x0100：高字节是描述符类型，低字节是索引":
        "所以 w Value 是十六进制零一零零：高字节是描述符类型，低字节是索引",
    "类请求套用同一个格式。这是 HID 的读报告请求：A1 01 00 01 00 00 08 00":
        "类请求套用同一个格式。这是 HID 的读报告请求：A 一、零一、零零、零一、零零、零零、零八、零零",
    "线上的 00 01 组成 0x0100：高字节 01 是输入报告，低字节 00 是报告编号":
        "线上的零零、零一，组成十六进制零一零零：高字节零一是输入报告，低字节零零是报告编号",
    "配置描述符里的总长是 0x3B，也就是 59：后面整棵树都算在里面":
        "配置描述符里的总长是十六进制 3 B，也就是 59：后面整棵树都算在里面",
    "配置描述符：最大电流字段是 0x32，乘以 2 毫安单位得到 100 毫安":
        "配置描述符：最大电流字段是十六进制 32，乘以 2 毫安单位，得到 100 毫安",
    "端点 0x81 是输入方向的端点 1，属性低两位是 3，表示中断传输":
        "端点十六进制 81 是输入方向的端点 1，属性低两位是 3，表示中断传输",
    "0x8D 拆开：最低位帧标识是 1，有显示时间戳和源时钟参考，最高位表示头到此结束":
        "十六进制 8 D 拆开：最低位帧标识是 1，有显示时间戳和源时钟参考，最高位表示头到此结束",
    "服务编号是 0x1812；报告描述符原封不动，放进报告映射特征里":
        "服务编号是十六进制一八一二；报告描述符原封不动，放进报告映射特征里",
    "再给每个输入报告的客户端特征配置写入 01 00，打开通知":
        "再给每个输入报告的客户端特征配置，写入零一、零零，打开通知",
    "之后每动一下鼠标，设备就发一条句柄值通知：操作码 1B，加句柄和报告数据":
        "之后每动一下鼠标，设备就发一条句柄值通知：操作码十六进制 1 B，加句柄和报告数据",
    "每秒 30 帧，帧间隔就是 333333":
        "每秒 30 帧，帧间隔就是三十三万三千三百三十三",
}

WORD = [  # 术语读法（按顺序替换）
    (r"PS_RDY", "PS Ready"),
    (r"GoodCRC", "Good CRC"),
    (r"Source_Capabilities", "Source Capabilities"),
    (r"SET_CONFIGURATION\((\d)\)", r"SET CONFIGURATION \1"),
    (r"(?<=[A-Z])_(?=[A-Z])", " "),                    # SET_ADDRESS → SET ADDRESS
    (r"\bD\+", "D 正"), (r"\bD−", "D 负"),
    (r"\bVBUS\b", "V BUS"),
    (r"\bSE0\b", "S E 零"),
    (r"\(bInterval−1\)", "bInterval 减 1"),
    (r"(?<![\w.])−(?=\d)", "负"),                       # −127 → 负127
    (r"−", "减"),
    (r"(\d)\s*～\s*(\d)", r"\1到\2"), (r"～", "到"),
    (r"(\d)\s*–\s*(\d)", r"\1到\2"),
    (r"(\d)\s*kΩ", r"\1 千欧"),
    (r"(\d)\s*kbps", r"\1 千比特每秒"),
    (r"(\d)\s*µs", r"\1 微秒"), (r"(\d)\s*ms\b", r"\1 毫秒"), (r"(\d)\s*ns\b", r"\1 纳秒"),
    (r"(\d)\s*V\b", r"\1 伏"), (r"(\d)\s*A\b", r"\1 安"),
    (r"#(\d)", r"第 \1 档"),
    (r"\s*=\s*", " 等于 "),
    (r"\s*×\s*", " 乘 "),
    (r"\s*→\s*", "，然后 "),
    (r"\s*·\s*", "、"),
    (r"\s*/\s*", "、"),
    (r"\s*\+\s*", " 加 "),
    (r"（", "，"), (r"）", "，"),
]
CAMEL = [  # 小写前缀的字段名拆词，避免整串连读：bMaxPacketSize0 → b Max Packet Size 0
    (r"\b([bt])(?=[A-Z])", r"\1 "),
    (r"(?<=[a-z])(?=[A-Z])", " "),
    (r"(?<=[A-Z])(?=[A-Z][a-z])", " "),
    (r"(?<=[a-z])(?=\d)", " "),
]


def spoken(text: str) -> str:
    if text.startswith("规范出处"):
        return OUTRO_SPOKEN
    if text in EXACT:
        return EXACT[text]
    s = text
    # 片头：标题：副标题 → 句号分开，读起来更像开场
    s = s.replace("：", "：", 1)
    for pat, rep in WORD:
        s = re.sub(pat, rep, s)
    # 只对 b/t 开头或含驼峰的英文词拆分
    def _split(m: re.Match) -> str:
        w = m.group(0)
        for pat, rep in CAMEL:
            w = re.sub(pat, rep, w)
        return w
    s = re.sub(r"\b[bt][A-Z][A-Za-z0-9]*|\b[A-Z][a-z]+[A-Z][A-Za-z0-9]*", _split, s)
    s = re.sub(r"，\s*，", "，", s)
    s = re.sub(r"，\s*([：；。])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ，")
    return s


# ── 合成 ──────────────────────────────────────────────────────────────
def clip_key(cfg: dict, s: str) -> str:
    h = hashlib.sha1(json.dumps([cfg["engine"], cfg["name"], cfg.get("rate"), cfg.get("style"), s],
                                ensure_ascii=False).encode()).hexdigest()[:16]
    return h


async def _edge(cfg: dict, s: str, dest: Path):
    import edge_tts
    tmp = dest.with_suffix(".mp3")
    await edge_tts.Communicate(s, cfg["name"], rate=cfg.get("rate") or "+0%").save(str(tmp))
    _to_wav(tmp, dest)
    tmp.unlink(missing_ok=True)


def _azure(cfg: dict, s: str, dest: Path):
    key = os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION") or cfg.get("region")
    envf = Path.home() / ".azure-speech" / "env"          # AZURE_SPEECH_KEY=… / AZURE_SPEECH_REGION=…（chmod 600）
    if envf.exists():
        kv = dict(ln.split("=", 1) for ln in envf.read_text().splitlines() if "=" in ln)
        key = key or kv.get("AZURE_SPEECH_KEY", "").strip()
        region = region or kv.get("AZURE_SPEECH_REGION", "").strip()
    kf = Path.home() / ".azure-speech" / "key"
    if not key and kf.exists():
        key = kf.read_text().strip()
    if not key or not region:
        raise SystemExit("azure 引擎需要 AZURE_SPEECH_KEY（或 ~/.azure-speech/key）与 voice.region")
    from xml.sax.saxutils import escape
    body = escape(s)
    rate = cfg.get("rate") or "+0%"
    if rate not in ("+0%", "0%", "-0%"):
        body = f"<prosody rate='{rate}'>{body}</prosody>"
    if cfg.get("style"):
        body = f"<mstts:express-as style='{cfg['style']}'>{body}</mstts:express-as>"
    ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
            "xmlns:mstts='https://www.w3.org/2001/mstts' "
            f"xml:lang='{cfg.get('xml_lang') or 'zh-CN'}'>"
            f"<voice name='{cfg['name']}'>{body}</voice></speak>")
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml.encode("utf-8"), method="POST",
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm", "User-Agent": "usbtree-videos"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = dest.with_suffix(".src.wav")
        raw.write_bytes(r.read())
    _to_wav(raw, dest)
    raw.unlink(missing_ok=True)


def _to_wav(src: Path, dest: Path):
    # 48 kHz 单声道；去掉首尾静音，时长才准
    af = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02,"
          "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", "48000", "-ac", "1",
                    "-c:a", "pcm_s16le", str(dest)], check=True)


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def synth(cfg: dict, s: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / f"{clip_key(cfg, s)}.wav"
    if dest.exists() and dest.stat().st_size > 2000:
        return dest
    for attempt in range(6):
        try:
            if cfg["engine"] == "edge-tts":
                asyncio.run(_edge(cfg, s, dest))
            elif cfg["engine"] == "azure":
                _azure(cfg, s, dest)
            else:
                raise SystemExit(f"未知引擎 {cfg['engine']}")
            return dest
        except SystemExit:
            raise
        except Exception as e:  # 网络抖动 / 429 限流（F0 每分钟请求数有限）→ 退避重试
            import time
            print(f"    重试 {attempt + 1}：{type(e).__name__}: {e}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"合成失败：{s}")


def _line_voice(cfg: dict, text: str) -> tuple[str, dict]:
    """页面/稿件默认中文；一句英文（或中英混排里拉丁字母更多的一句）改用英语声音。
    片尾「规范出处」不逐条朗读，固定用中文读 OUTRO_SPOKEN（出处里的章节号多是拉丁字母，不能按字母数判成英文）。"""
    lang = "zh" if text.startswith("规范出处") else detect_lang(text, "zh")
    s = spoken_en(text) if lang == "en" else spoken(text)
    return s, voice_cfg(cfg, lang)


def cmd_tts(vid: str, cues_path: Path):
    cfg = load_voice_cfg()
    cues = json.loads(cues_path.read_text(encoding="utf-8"))["cues"]
    lines = {}
    for c in cues:
        s, one = _line_voice(cfg, c["text"])
        p = synth(one, s)
        d = round(duration(p), 3)
        lines[c["text"]] = {"spoken": s, "dur": d, "clip": p.name}
        print(f"  {d:5.2f}s  {s}")
    TIMING.mkdir(parents=True, exist_ok=True)
    out = TIMING / f"{vid}.json"
    out.write_text(json.dumps({"voice": {k: cfg[k] for k in ("engine", "name", "rate", "style")},
                               "lead": LEAD, "tail": TAIL, "lines": lines}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"  → {out.relative_to(HERE.parent)}（{len(lines)} 句，合计 {sum(v['dur'] for v in lines.values()):.1f}s）")


def cmd_mix(vid: str, cues_path: Path, out: Path):
    cfg = load_voice_cfg()
    tm = json.loads((TIMING / f"{vid}.json").read_text(encoding="utf-8"))
    d = json.loads(cues_path.read_text(encoding="utf-8"))
    total = float(d["duration"])
    inputs, filt, labels, report = [], [], [], []
    for i, c in enumerate(d["cues"]):
        ln = tm["lines"].get(c["text"])
        if not ln:
            raise SystemExit(f"时长表缺少这句字幕，请先重跑 tts：{c['text']}")
        clip = CACHE / ln["clip"]
        if not clip.exists():
            _s, one = _line_voice(cfg, c["text"])
            clip = synth(one, ln["spoken"])
        start = c["start"] + tm["lead"]
        end = start + ln["dur"]
        cue_end = c["end"] if c["end"] is not None else total
        report.append({"start": round(start, 2), "end": round(end, 2), "cue_end": cue_end,
                       "slack": round(cue_end - end, 2), "text": c["text"][:40]})
        if end > cue_end + 0.02:
            print(f"  ⚠ 旁白比字幕长 {end - cue_end:.2f}s：{c['text'][:40]}", file=sys.stderr)
        inputs += ["-i", str(clip)]
        ms = int(round(start * 1000))
        filt.append(f"[{len(labels)}:a]adelay={ms}:all=1[c{len(labels)}]")
        labels.append(f"[c{len(labels)}]")
    raw = out.with_suffix(".raw.wav")
    filt.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,"
                f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[mix]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[mix]",
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(raw)], check=True)
    # 两遍 loudnorm → -16 LUFS / TP -2（AAC 编码后真峰值约 -1.5）
    target = "I=-16:TP=-2:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", f"loudnorm={target}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, check=True)
    meas = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:"
          f"offset={meas['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", af, "-ar", "48000", "-ac", "1",
                    "-c:a", "aac", "-b:a", "128k", str(out)], check=True)
    raw.unlink(missing_ok=True)
    (out.with_suffix(".align.json")).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    worst = min(x["slack"] for x in report)
    print(f"  旁白 {len(report)} 句 → {out.name}；最小余量 {worst:.2f}s")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "tts":
        cmd_tts(args[0], Path(args[1]))
    elif cmd == "mix":
        cmd_mix(args[0], Path(args[1]), Path(args[2]))
    elif cmd == "say":
        s, one = _line_voice(load_voice_cfg(), args[0])
        print(f"[{one['xml_lang']} {one['name']}] {s}")
    else:
        raise SystemExit(__doc__)
