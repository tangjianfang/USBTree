#!/usr/bin/env python3
"""口播读法。规则从 tools/gen_tts.py 的 spoken() 与 videos/tools/voiceover.py 复制并略作扩展。

不要改那两个原文件。朗读稿覆盖行（脚本里的「朗读：」）按作者写的文本直接使用，不再套本模块。
"""
from __future__ import annotations

import re

# 小数范围要整段吃掉，避免 4.75–5.25 被切成「5到5」。
# gen_tts 的原规则是单数字，这里只在本工具放宽，不回改 gen_tts。
SPOKEN_RULES: list[tuple[str, str]] = [
    (r"https?://[\w./%#?=&:~+-]+", "（链接）"),
    (r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]", ""),
    (r"§\s*([\d.]+)", r"第 \1 节"),
    (r"\b0x([0-9A-Fa-f]+)\b", lambda m: "十六进制 " + " ".join(m.group(1).upper())),
    (r"(?<=[A-Z0-9])_(?=[A-Z0-9])", " "),
    (r"^(\d+)\.\s+", r"\1、"),
    (r"(\d)\^\s*[（(]([^）)]*)[）)]", r"\1 的 \2 次方"),
    (r"(\d)\^(\d+)", r"\1 的 \2 次方"),
    (r"bit\s*(\d+)\s*[:：–-]\s*(\d+)", r"bit \1 到 \2"),
    (r"(\d)\s*B\b", r"\1 字节"),
    (r"字节\s*/\s*", "字节每"),
    (r"\bD\+", "D 正"),
    (r"\bD[−-](?![\w])", "D 负"),
    (r"\bVBUS\b", "V BUS"),
    (r"\bVCONN\b", "V CONN"),
    (r"\bSE0\b", "S E 零"),
    (r"\bSE1\b", "S E 一"),
    (r"\bEP0\b", "端点零"),
    (r"(?<![\d.])(\d+(?:\.\d+)?)\s*[～~–]\s*(\d+(?:\.\d+)?)", r"\1到\2"),
    (r"[～~]", "到"),
    (r"(\d+(?:\.\d+)?)\s*kΩ", r"\1 千欧"),
    (r"(\d+(?:\.\d+)?)\s*Ω", r"\1 欧"),
    (r"(\d+(?:\.\d+)?)\s*[µμ]s\b", r"\1 微秒"),
    (r"(\d+(?:\.\d+)?)\s*us\b", r"\1 微秒"),
    (r"(\d+(?:\.\d+)?)\s*ms\b", r"\1 毫秒"),
    (r"(\d+(?:\.\d+)?)\s*ns\b", r"\1 纳秒"),
    (r"(\d+(?:\.\d+)?)\s*mA\b", r"\1 毫安"),
    (r"(\d+(?:\.\d+)?)\s*V\b", r"\1 伏"),
    (r"(\d+(?:\.\d+)?)\s*A\b", r"\1 安"),
    (r"(\d+(?:\.\d+)?)\s*W\b", r"\1 瓦"),
    (r"(\d+(?:\.\d+)?)\s*Gbps\b", r"\1 G b p s"),
    (r"(\d+(?:\.\d+)?)\s*Gbit/s\b", r"\1 吉比特每秒"),
    (r"(\d+(?:\.\d+)?)\s*Mbps\b", r"\1 M b p s"),
    (r"(\d+(?:\.\d+)?)\s*Mbit/s\b", r"\1 兆比特每秒"),
    (r"(\d+(?:\.\d+)?)\s*kbps\b", r"\1 千比特每秒"),
    (r"(\d+(?:\.\d+)?)\s*kbit/s\b", r"\1 千比特每秒"),
    (r"(\d+(?:\.\d+)?)\s*MB/s\b", r"\1 兆字节每秒"),
    (r"(\d+(?:\.\d+)?)\s*ppm\b", r"\1 ppm"),
    (r"\s*≥\s*", " 大于等于 "),
    (r"\s*≤\s*", " 小于等于 "),
    (r"\s*≠\s*", " 不等于 "),
    (r"\s*≈\s*", " 约 "),
    (r"\s*±\s*", " 正负 "),
    (r"(?<=[\w)）])\s*[−-]\s*(?=\d)", " 减 "),
    (r"\s*=\s*", " 等于 "),
    (r"\s*\+\s*", " 加 "),
    (r"\s*×\s*", " 乘 "),
    (r"\s*[→⇒]\s*", "，然后 "),
    (r"\s*[←]\s*", "，来自 "),
    (r"\s*↔\s*", " 与 "),
    (r"\s*·\s*", "、"),
    (r"(?<=\w)\s*/\s*(?=\w)", "、"),
    (r"[|｜]", "，"),
    (r"[`*#>]", ""),
    (r"\s*[（(]\s*", "，"),
    (r"\s*[）)]\s*", "，"),
]

CAMEL = [
    (r"\b([bwi])(?=[A-Z])", r"\1 "),
    (r"(?<=[a-z])(?=[A-Z])", " "),
    (r"(?<=[A-Z])(?=[A-Z][a-z])", " "),
    (r"(?<=[a-z])(?=\d)", " "),
]


def spoken(text: str) -> str:
    """字幕 → 朗读稿。与 gen_tts.spoken 同一思路：只改读法，不改字幕。"""
    s = text.strip()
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


def spoken_en(text: str) -> str:
    """英文口播的读法。不要套中文规则，否则 § 会被念成「第」。"""
    s = text.strip()
    s = s.replace("§", "section ")
    s = re.sub(r"\b0x([0-9A-Fa-f]+)\b", lambda m: "hex " + " ".join(m.group(1).upper()), s)
    s = s.replace("≥", " at least ").replace("≤", " at most ")
    s = s.replace("–", " to ").replace("—", ", ")
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def self_test() -> list[str]:
    """返回失败说明。空列表表示通过。"""
    cases = {
        "D+ 上拉": "D 正 上拉",
        "SET_ADDRESS": "SET ADDRESS",
        "bMaxPacketSize0": "b Max Packet Size 0",
        "wMaxPacketSize": "w Max Packet Size",
        "100 ms": "100 毫秒",
        "§7.1.7.3": "第 7.1.7.3 节",
        "1–7 ms": "1到7 毫秒",
        "≥ 100": "大于等于 100",
        "4.75–5.25 V": "4.75到5.25 伏",
        "12 Mbit/s": "12 兆比特每秒",
        "bit12–11": "bit 12 到 11",
        "0x40": "十六进制 4 0",
        "1.5 kΩ": "1.5 千欧",
        "125 µs": "125 微秒",
    }
    bad = []
    for src, expect in cases.items():
        got = spoken(src)
        if got != expect:
            bad.append(f"spoken({src!r}) = {got!r}，期望 {expect!r}")
    return bad
