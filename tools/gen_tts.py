#!/usr/bin/env python3
"""页面朗读音频生成：文章正文 → 逐句合成 → 一个 MP3 + 逐句时间轴 JSON。

用法（先 cd site && npm run build，文本取自构建后的页面，与网页正文逐字对齐）：
  python3 tools/gen_tts.py --all                 # 生成 tools/tts.yaml 里全部页面
  python3 tools/gen_tts.py usb-enumeration       # 只生成某个 slug
  python3 tools/gen_tts.py --dry-run usb-type-c  # 只打印分句与朗读稿，不调用语音服务

产物（入库）：
  site/public/audio/<slug>/audio.mp3     CBR 单声道 MP3
  site/public/audio/<slug>/timing.json   逐句 {b,s,e,t,a,z}：块序号、块内字符区间、原文、开始/结束秒
  site/src/data/tts.json                 源文件 → slug 清单（页面组件据此决定是否显示朗读按钮）

计时方式：每句单独合成（Azure TTS REST），去掉首尾静音后按采样数精确拼接，句间插入固定停顿，
所以时间轴是拼接时算出来的，不是估算。逐句结果按「声音+语速+朗读稿」缓存在 ~/.cache/usbtree-tts/，
改一句只重合成那一句。

分块规则必须与 site/src/components/ReadAloud.astro 里的 BLOCK / SKIP / STOP 三个选择器保持一致。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from xml.sax.saxutils import escape

import soupsieve as sv
import yaml
from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.element import Comment, Doctype, CData, ProcessingInstruction, Declaration

from tts_lang import FIG_SPOKEN, detect_lang, spoken_en, voice_cfg

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "tools" / "tts.yaml"
DIST = ROOT / "site" / "dist"
OUT = ROOT / "site" / "public" / "audio"
MANIFEST = ROOT / "site" / "src" / "data" / "tts.json"
MANIFEST_EN = ROOT / "site" / "src" / "data" / "tts.en.json"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "usbtree-tts"
RATE_HZ = 24000
TIMING_VERSION = 1

# —— 与 ReadAloud.astro 同步 ——
CONTENT = ".sl-markdown-content"
BLOCK = "h2,h3,h4,h5,h6,p,li,dt,dd"
SKIP = ("pre,table,figure,.expressive-code,.mermaid,.starlight-aside__title,script,style,svg,"
        ".footnotes,sup,.sr-only,button,[data-tts-skip]")
STOP = "p,ul,ol,li,dl,dt,dd,div,blockquote,aside,section,details,h1,h2,h3,h4,h5,h6"

# 停顿（秒）
GAP_SENT = 0.22   # 同一段内句与句之间
GAP_BLOCK = 0.45  # 段落 / 列表项之间
GAP_HEAD = 0.65   # 标题前后
LEAD_IN = 0.15

# FIG_SPOKEN 按句语言取 tools/tts_lang.py（中文原文保持不变，英文页用英文一句）。

# 不朗读的样板：知识树位置 / 返回 / 上一叶下一叶 / 标签 行，以及「相关节点」这类纯导航小节。
# 网页端只高亮 timing.json 里列出的句子，所以这里跳过的句子在网页上自然不会被包裹或高亮（两端一致）。
BOILER_RE = re.compile(
    r"^\s*(?:[🌳🌿📍]\s*)?(?:知识树位置|Knowledge[- ]tree location|Place in the knowledge tree)|"
    r"^\s*(?:⬆️?\s*)?(?:返回|父节点|Back|Parent)\s*[:：]|"
    r"^\s*(?:上一叶|下一叶|上一篇|下一篇|同级|相邻叶子|标签|Tags?|Previous leaf|Next leaf|Sister leaves|Adjacent leaf)\s*[:：]"
)
NAV_HEADINGS = {
    "相关节点", "相关阅读", "延伸阅读", "相关文档", "导航", "参考来源", "参考资料", "参考链接", "参考文献",
    "Related nodes", "Related reading", "Further reading", "Related documents", "Navigation",
    "Sources", "References", "Reference links", "See also",
}


# ── 配置与密钥 ─────────────────────────────────────────────────────────
def load_cfg() -> dict:
    return yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))


def azure_key(cfg: dict) -> tuple[str, str]:
    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    region = os.environ.get("AZURE_SPEECH_REGION", "").strip() or cfg["voice"].get("region", "")
    envf = Path.home() / ".azure-speech" / "env"     # 不打印、不入库
    if envf.exists():
        kv = dict(ln.split("=", 1) for ln in envf.read_text().splitlines() if "=" in ln)
        key = key or kv.get("AZURE_SPEECH_KEY", "").strip()
        region = cfg["voice"].get("region") or kv.get("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        raise SystemExit("需要 AZURE_SPEECH_KEY（环境变量或 ~/.azure-speech/env）与 voice.region")
    return key, region


def page_url(source: str) -> str:
    return "/" + re.sub(r"\.(md|mdx)$", "", source) + "/"


# ── 正文提取：块 → 句 ─────────────────────────────────────────────────
def _skipped(el: Tag, root: Tag) -> bool:
    p = el
    while p is not None and p is not root:
        if isinstance(p, Tag) and sv.match(SKIP, p):
            return True
        p = p.parent
    return False


def own_text(el: Tag) -> str:
    """块自身文字：后代文本节点拼接，不进入嵌套块（STOP）与跳过区（SKIP）。与浏览器 textContent 逐字一致。"""
    out = []
    for ch in el.children:
        if isinstance(ch, (Comment, Doctype, CData, ProcessingInstruction, Declaration)):
            continue
        if isinstance(ch, NavigableString):
            out.append(str(ch))
        elif isinstance(ch, Tag):
            if sv.match(SKIP, ch) or sv.match(STOP, ch):
                continue
            out.append(own_text(ch))
    return "".join(out)


SPLIT_RE = re.compile(r"[。！？!?；;]+[」』”’）)】]*|(?<=[A-Za-z\u4e00-\u9fff)])\.(?=\s)|\n+")


def split_sentences(text: str, max_len: int = 90) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in SPLIT_RE.finditer(text):
        spans.append((start, m.end())); start = m.end()
    spans.append((start, len(text)))
    # 去首尾空白；过长的句子在中间附近的逗号处再切
    res = []
    for s, e in spans:
        while s < e and text[s].isspace(): s += 1
        while e > s and text[e - 1].isspace(): e -= 1
        if e <= s: continue
        stack = [(s, e)]
        while stack:
            a, b = stack.pop(0)
            if b - a <= max_len:
                res.append((a, b)); continue
            mid = (a + b) // 2
            urls = [(m.start(), m.end()) for m in re.finditer(r"https?://\S+", text)]
            cands = [m.end() + a for m in re.finditer(r"[，、：,:]", text[a:b]) if a + 10 < m.end() + a < b - 10
                     and not any(u0 < m.end() + a < u1 for u0, u1 in urls)]
            if not cands:
                res.append((a, b)); continue
            cut = min(cands, key=lambda x: abs(x - mid))
            stack[0:0] = [(a, cut), (cut, b)]
    # 太短的碎片（如列表里的「HS 64；」）并入前一句，避免一字一顿
    merged = []
    for s, e in res:
        short = len(re.sub(r"[\W_]", "", text[s:e])) < 3 or (e - s < 12 and merged and e - merged[-1][0] <= max_len)
        if merged and short:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    return merged


def extract(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one(CONTENT)
    if root is None:
        raise SystemExit(f"页面里找不到 {CONTENT}")
    items: list[dict] = []
    h1 = soup.select_one("h1#_top")
    if h1:
        t = h1.get_text()
        items.append({"b": -1, "s": 0, "e": len(t), "t": t.strip(), "k": "h"})
    # 文档序遍历：块与 Mermaid 图
    figs = root.select(".mermaid")
    fig_ids = {id(f): i for i, f in enumerate(figs)}
    blocks = [el for el in root.select(BLOCK) if not _skipped(el, root)]
    block_ids = {id(b): i for i, b in enumerate(blocks)}
    nav_level = 0                      # >0：正处于导航小节里（直到同级或更高级标题）
    for el in root.descendants:
        if not isinstance(el, Tag):
            continue
        if re.fullmatch(r"h[2-6]", el.name):
            lvl = int(el.name[1])
            if nav_level and lvl <= nav_level:
                nav_level = 0
            if not nav_level and el.get_text().strip() in NAV_HEADINGS:
                nav_level = lvl
        if nav_level:
            continue
        if id(el) in fig_ids:
            items.append({"f": fig_ids[id(el)], "t": "", "k": "f"})
        elif id(el) in block_ids:
            bi = block_ids[id(el)]
            text = own_text(el)
            kind = "h" if el.name[0] == "h" else "p"
            if kind == "h":
                s, e = 0, len(text)
                while s < e and text[s].isspace(): s += 1
                while e > s and text[e - 1].isspace(): e -= 1
                if e > s:
                    items.append({"b": bi, "s": s, "e": e, "t": text[s:e], "k": "h"})
                continue
            for j, (s, e) in enumerate(split_sentences(text)):
                if BOILER_RE.search(text[s:e]):
                    continue
                items.append({"b": bi, "s": s, "e": e, "t": text[s:e], "k": "p", "first": j == 0})
    return items


# ── 朗读稿（只影响发音，不影响网页上显示与高亮的原文） ─────────────────────
SPOKEN_RULES = [
    (r"https?://[\w./%#?=&:~+-]+", "（链接）"),
    (r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]", ""),   # emoji / 符号图标
    (r"§\s*([\d.]+)", r"第 \1 节"),
    (r"\b0x([0-9A-Fa-f]+)\b", lambda m: "十六进制 " + " ".join(m.group(1).upper())),
    (r"(?<=[A-Z0-9])_(?=[A-Z0-9])", " "),
    (r"^(\d+)\.\s+", r"\1、"),                              # 标题编号「1. 」
    (r"(\d)\^\s*[（(]([^）)]*)[）)]", r"\1 的 \2 次方"), (r"(\d)\^(\d+)", r"\1 的 \2 次方"),
    (r"bit\s*(\d+):(\d+)", r"bit \1 到 \2"),
    (r"(\d)\s*B\b", r"\1 字节"), (r"字节\s*/\s*", "字节每"),
    (r"\bD\+", "D 正"), (r"\bD[−-](?![\w])", "D 负"),
    (r"\bVBUS\b", "V BUS"), (r"\bVCONN\b", "V CONN"), (r"\bSE0\b", "S E 零"),
    (r"\bEP0\b", "端点零"),
    (r"(\d)\s*[～~–]\s*(\d)", r"\1到\2"), (r"[～~]", "到"),
    (r"(\d)\s*kΩ", r"\1 千欧"), (r"(\d)\s*Ω", r"\1 欧"),
    (r"(\d)\s*µs\b", r"\1 微秒"), (r"(\d)\s*us\b", r"\1 微秒"), (r"(\d)\s*ms\b", r"\1 毫秒"), (r"(\d)\s*ns\b", r"\1 纳秒"),
    (r"(\d)\s*mA\b", r"\1 毫安"), (r"(\d)\s*V\b", r"\1 伏"), (r"(\d)\s*A\b", r"\1 安"), (r"(\d)\s*W\b", r"\1 瓦"),
    (r"(\d)\s*Gbps\b", r"\1 G b p s"), (r"(\d)\s*Mbps\b", r"\1 M b p s"),
    (r"\s*≥\s*", " 大于等于 "), (r"\s*≤\s*", " 小于等于 "), (r"\s*≠\s*", " 不等于 "), (r"\s*≈\s*", " 约 "),
    (r"(?<=[\w)）])\s*[−-]\s*(?=\d)", " 减 "), (r"\s*=\s*", " 等于 "), (r"\s*\+\s*", " 加 "),
    (r"\s*×\s*", " 乘 "), (r"\s*[→⇒]\s*", "，然后 "), (r"\s*[←]\s*", "，来自 "), (r"\s*↔\s*", " 与 "),
    (r"\s*·\s*", "、"), (r"(?<=\w)\s*/\s*(?=\w)", "、"), (r"[|｜]", "，"),
    (r"[`*#>]", ""),
    (r"\s*[（(]\s*", "，"), (r"\s*[）)]\s*", "，"),
]
CAMEL = [
    (r"\b([bwi])(?=[A-Z])", r"\1 "),
    (r"(?<=[a-z])(?=[A-Z])", " "),
    (r"(?<=[A-Z])(?=[A-Z][a-z])", " "),
    (r"(?<=[a-z])(?=\d)", " "),
]


def spoken(text: str) -> str:
    s = text
    for pat, rep in SPOKEN_RULES:
        s = re.sub(pat, rep, s)

    def _split(m: re.Match) -> str:
        w = m.group(0)
        for pat, rep in CAMEL:
            w = re.sub(pat, rep, w)
        return w
    s = re.sub(r"\b[bwi][A-Z][A-Za-z0-9]*|\b[A-Z]?[a-z]+[A-Z][A-Za-z0-9]*", _split, s)
    s = re.sub(r"[，,]\s*[，,]", "，", s)
    s = re.sub(r"[，,]\s*([：；。！？])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ，,、")
    return s


# ── 合成（逐句，带缓存与限流退避） ─────────────────────────────────────
_last_call = [0.0]


def synth(cfg: dict, text: str, lang: str = "zh") -> bytes:
    """返回去掉首尾静音的 24 kHz 16-bit 单声道 PCM。lang 决定这一句的声音和 xml:lang。"""
    v = voice_cfg(cfg["voice"], lang)
    h = hashlib.sha1(json.dumps([v["name"], v.get("rate", "+0%"), v.get("xml_lang"), text], ensure_ascii=False).encode()).hexdigest()[:20]
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / f"{h}.pcm"
    if dest.exists() and dest.stat().st_size > 1000:
        return dest.read_bytes()
    key, region = azure_key(cfg)
    body = escape(text)
    rate = v.get("rate") or "+0%"
    if rate not in ("+0%", "0%", "-0%"):
        body = f"<prosody rate='{rate}'>{body}</prosody>"
    ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
            f"xml:lang='{v.get('xml_lang', 'zh-CN')}'>"
            f"<voice name='{v['name']}'>{body}</voice></speak>")
    for attempt in range(8):
        wait = 3.2 - (time.time() - _last_call[0])      # F0 每分钟约 20 次请求
        if wait > 0: time.sleep(wait)
        _last_call[0] = time.time()
        try:
            req = urllib.request.Request(
                f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml.encode("utf-8"),
                method="POST", headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                                        "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
                                        "User-Agent": "usbtree-tts"})
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = r.read()
            break
        except urllib.error.HTTPError as e:
            print(f"    重试 {attempt + 1}：HTTP {e.code}", file=sys.stderr)
            if e.code in (400, 401, 403): raise SystemExit(f"语音服务拒绝请求（HTTP {e.code}）")
            time.sleep(8 * (attempt + 1))
        except Exception as e:  # 网络抖动
            print(f"    重试 {attempt + 1}：{type(e).__name__}", file=sys.stderr)
            time.sleep(8 * (attempt + 1))
    else:
        raise SystemExit(f"合成失败：{text[:40]}")
    af = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02,"
          "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-af", af, "-ar", str(RATE_HZ), "-ac", "1",
                          "-f", "s16le", "pipe:1"], input=raw, capture_output=True, check=True).stdout
    dest.write_bytes(pcm)
    return pcm


def silence(sec: float) -> bytes:
    return b"\x00\x00" * int(round(sec * RATE_HZ))


# ── 主流程 ───────────────────────────────────────────────────────────
def build_page(cfg: dict, page: dict, dry: bool, lang: str = "zh") -> dict | None:
    src, slug = page["source"], page["slug"]
    url = page_url(src)
    if lang == "en":
        url = "/en/" if url == "/" else "/en" + url
    html_path = DIST / url.strip("/") / "index.html"
    if not html_path.exists():
        raise SystemExit(f"找不到构建页面 {html_path.relative_to(ROOT)}；先 cd site && npm run build")
    items = extract(html_path.read_text(encoding="utf-8"))
    for it in items:
        sent = lang if it["k"] == "f" else detect_lang(it["t"], lang)
        it["lang"] = sent
        it["sp"] = FIG_SPOKEN[sent] if it["k"] == "f" else (spoken_en(it["t"]) if sent == "en" else spoken(it["t"]))
    items = [it for it in items if it["sp"]]
    # 连续多张图只播报一次
    items = [it for i, it in enumerate(items) if not (it["k"] == "f" and i and items[i - 1]["k"] == "f")]
    if dry:
        for it in items:
            loc = f"图{it['f']}" if it["k"] == "f" else f"b{it['b']}[{it['s']}:{it['e']}]"
            print(f"{loc:>16} {it['k']} {it['lang']} │ {it['sp']}")
        print(f"共 {len(items)} 句，朗读稿 {sum(len(it['sp']) for it in items)} 字")
        return None
    pcm = io.BytesIO()
    pos = 0
    pcm.write(silence(LEAD_IN)); pos += int(round(LEAD_IN * RATE_HZ))
    sentences = []
    for i, it in enumerate(items):
        if i:
            gap = GAP_HEAD if (it["k"] == "h" or items[i - 1]["k"] == "h") else (
                GAP_BLOCK if (it["k"] == "f" or items[i - 1]["k"] == "f" or it.get("b") != items[i - 1].get("b")) else GAP_SENT)
            g = silence(gap); pcm.write(g); pos += len(g) // 2
        clip = synth(cfg, it["sp"], it["lang"])
        a = pos / RATE_HZ
        pcm.write(clip); pos += len(clip) // 2
        rec = {"a": round(a, 3), "z": round(pos / RATE_HZ, 3), "t": it["t"], "k": it["k"]}
        if it["k"] == "f":
            rec["f"] = it["f"]
        else:
            rec.update(b=it["b"], s=it["s"], e=it["e"])
        sentences.append(rec)
        print(f"  [{i + 1}/{len(items)}] {a:7.2f}s {it['t'][:30]}", flush=True)
    pcm.write(silence(0.6))
    out_dir = OUT / slug / "en" if lang == "en" else OUT / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3 = out_dir / "audio.mp3"
    br = cfg["voice"].get("bitrate", "40k")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE_HZ), "-ac", "1", "-i", "pipe:0",
                    "-c:a", "libmp3lame", "-b:a", br, "-write_xing", "0", "-id3v2_version", "0", str(mp3)],
                   input=pcm.getvalue(), check=True)
    duration = round(pos / RATE_HZ + 0.6, 3)
    hash_path = ROOT / "i18n" / "en" / src if lang == "en" and (ROOT / "i18n" / "en" / src).is_file() else ROOT / src
    src_hash = hashlib.sha1(hash_path.read_bytes()).hexdigest()[:12]
    vname = voice_cfg(cfg["voice"], lang)["name"]
    audio_url = f"/audio/{slug}/en/audio.mp3" if lang == "en" else f"/audio/{slug}/audio.mp3"
    timing = {"v": TIMING_VERSION, "source": src, "url": url, "lang": lang, "voice": vname,
              "rate": cfg["voice"].get("rate", "+0%"), "srcHash": src_hash, "duration": duration,
              "audio": audio_url, "sentences": sentences}
    (out_dir / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    info = {"slug": slug, "duration": duration, "sentences": len(sentences), "bytes": mp3.stat().st_size,
            "voice": vname, "lang": lang, "audio": audio_url}
    print(f"✔ {slug}: {len(sentences)} 句，{duration / 60:.1f} 分钟，{mp3.stat().st_size / 1e6:.2f} MB")
    return info


def _lang_arg(argv: list[str]) -> str:
    if "--lang" in argv:
        i = argv.index("--lang")
        if i + 1 >= len(argv) or argv[i + 1] not in ("zh", "en"):
            raise SystemExit("--lang 只能是 zh 或 en")
        return argv[i + 1]
    for a in argv:
        if a.startswith("--lang="):
            v = a.split("=", 1)[1]
            if v not in ("zh", "en"):
                raise SystemExit("--lang 只能是 zh 或 en")
            return v
    return "zh"


def main(argv: list[str]) -> int:
    cfg = load_cfg()
    dry = "--dry-run" in argv
    lang = _lang_arg(argv)
    want = [a for a in argv if not a.startswith("--") and a not in ("zh", "en")]
    # `--lang en` consumes the following token; drop it from page filters
    if "--lang" in argv:
        i = argv.index("--lang")
        if i + 1 < len(argv):
            want = [a for a in want if a != argv[i + 1]]
    pages = cfg["pages"] if ("--all" in argv or not want) else [p for p in cfg["pages"] if p["slug"] in want or p["source"] in want]
    if not pages:
        print("没有匹配的页面（看 tools/tts.yaml）"); return 1
    manifest_path = MANIFEST_EN if lang == "en" else MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    for p in pages:
        info = build_page(cfg, p, dry, lang)
        if info:
            manifest[p["source"]] = info
    if not dry:
        known = {p["source"] for p in cfg["pages"]}
        manifest = {k: v for k, v in sorted(manifest.items()) if k in known}
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
