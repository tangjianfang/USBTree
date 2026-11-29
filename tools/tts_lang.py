"""Sentence language and Azure voice choice for page read-aloud and video voiceover.

Chinese stays on zh-CN-Xiaochen:DragonHDLatestNeural.
English uses en-US-AvaMultilingualNeural, a standard neural voice (not Dragon HD).
Speech Services F0 includes standard neural synthesis, so this voice does not
require a paid SKU. Do not switch the English voice to a Dragon HD name.
"""
from __future__ import annotations

import re

ZH_VOICE = "zh-CN-Xiaochen:DragonHDLatestNeural"
EN_VOICE = "en-US-AvaMultilingualNeural"
ZH_XML = "zh-CN"
EN_XML = "en-US"

_CJK = re.compile(r"[\u4e00-\u9fff]")
_LATIN = re.compile(r"[A-Za-z]")

FIG_SPOKEN = {
    "zh": "这里有一张图，请看页面。",
    "en": "There is a diagram here. See the page.",
}


def detect_lang(text: str, default: str = "zh") -> str:
    """Pick zh or en for one sentence. Symbols-only text keeps the page language.

    A sentence that mixes scripts follows whichever script contributes more letters,
    so one passage can switch voice at each sentence boundary.
    """
    cjk = len(_CJK.findall(text or ""))
    latin = len(_LATIN.findall(text or ""))
    if cjk == 0 and latin == 0:
        return "en" if default == "en" else "zh"
    if cjk == 0:
        return "en"
    if latin == 0:
        return "zh"
    return "zh" if cjk >= latin else "en"


def _voice_block(cfg: dict) -> dict:
    voice = cfg.get("voice")
    return voice if isinstance(voice, dict) else cfg


def voice_name(cfg: dict, lang: str) -> str:
    voice = _voice_block(cfg)
    if lang == "en":
        en = voice.get("en")
        if isinstance(en, dict) and en.get("name"):
            return str(en["name"])
        if isinstance(en, str) and en.strip():
            return en.strip()
        named = voice.get("en_name")
        return str(named).strip() if named else EN_VOICE
    zh = voice.get("zh")
    if isinstance(zh, dict) and zh.get("name"):
        return str(zh["name"])
    return str(voice.get("name") or ZH_VOICE)


def xml_lang(lang: str) -> str:
    return EN_XML if lang == "en" else ZH_XML


def voice_cfg(cfg: dict, lang: str) -> dict:
    """Copy of a flat voice config with name and xml_lang set for this sentence."""
    out = dict(cfg)
    out["name"] = voice_name(cfg, lang)
    out["xml_lang"] = xml_lang(lang)
    if lang == "en":
        # Standard multilingual neural voices ignore mstts express-as styles.
        out["style"] = ""
    return out


_EN_RULES = [
    (r"https?://\S+", " (link) "),
    (r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]", ""),
    (r"§\s*([\d.]+)", r"section \1"),
    (r"\b0x([0-9A-Fa-f]+)\b", lambda m: "hex " + " ".join(m.group(1).upper())),
    (r"(\d)\s*[–~～]\s*(\d)", r"\1 to \2"),
    (r"(\d)\s*µs\b", r"\1 microseconds"),
    (r"(\d)\s*ms\b", r"\1 milliseconds"),
    (r"(\d)\s*ns\b", r"\1 nanoseconds"),
    (r"(\d)\s*kΩ", r"\1 kilohms"),
    (r"\bD\+", "D plus"),
    (r"\bD[−-](?![\w])", "D minus"),
    (r"\bVBUS\b", "V BUS"),
    (r"\bVCONN\b", "V CONN"),
    (r"\bSE0\b", "S E zero"),
    (r"\s*≥\s*", " at least "),
    (r"\s*≤\s*", " at most "),
    (r"\s*≈\s*", " about "),
    (r"\s*×\s*", " times "),
    (r"\s*→\s*", ", then "),
    (r"[`*#>]", ""),
]


def spoken_en(text: str) -> str:
    """Pronunciation for an English sentence. Display text is unchanged."""
    s = text
    for pat, rep in _EN_RULES:
        s = re.sub(pat, rep, s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,;、")
    return s
