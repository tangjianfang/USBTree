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


EN_RULES: list[tuple[str, object]] = [
    (r"https?://[\w./%#?=&:~+-]+", "(link)"),
    (r"§\s*([\d.]+)", r"section \1"),
    (r"§", "section "),
    (r"\b0x([0-9A-Fa-f]+)\b", lambda m: "hex " + " ".join(m.group(1).upper())),
    (r"\bV(DP|DM)_SRC\b", lambda m: "V " + " ".join(m.group(1)) + " source"),
    (r"\bI(DP|DM)_(SRC|SINK)\b", lambda m: "I " + " ".join(m.group(1)) + (" source" if m.group(2) == "SRC" else " sink")),
    (r"\bVDAT_REF\b", "V dat ref"),
    (r"\bVLGC(_LOW)?\b", lambda m: "V L G C" + (" low" if m.group(1) else "")),
    (r"\bRDCP_DAT\b", "R D C P dat"),
    (r"\bIDEV_CHG\b", "I dev charge"),
    (r"\bICFG_MAX\b", "I config max"),
    (r"\bR(DP|DM)_DWN\b", lambda m: "R " + " ".join(m.group(1)) + " down"),
    (r"(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])", " "),
    (r"bit\s*(\d+)\s*[:–-]\s*(\d+)", r"bits \1 to \2"),
    (r"\bD\+", "D plus"),
    (r"\bD[−-](?![\w])", "D minus"),
    (r"\bVBUS\b", "V bus"),
    (r"\bVCONN\b", "V conn"),
    (r"\bSE0\b", "S E zero"),
    (r"\bSE1\b", "S E one"),
    (r"\bEP0\b", "endpoint zero"),
    (r"(?<![\d.])(\d+(?:\.\d+)?)\s*[–~]\s*(\d+(?:\.\d+)?)", r"\1 to \2"),
    (r"(\d+(?:\.\d+)?)\s*kΩ", r"\1 kilohms"),
    (r"(\d+(?:\.\d+)?)\s*Ω", r"\1 ohms"),
    (r"(\d+(?:\.\d+)?)\s*[µμ]s\b", r"\1 microseconds"),
    (r"(\d+(?:\.\d+)?)\s*ms\b", r"\1 milliseconds"),
    (r"(\d+(?:\.\d+)?)\s*ns\b", r"\1 nanoseconds"),
    (r"(\d+(?:\.\d+)?)\s*mA\b", r"\1 milliamps"),
    (r"(\d+(?:\.\d+)?)\s*mV\b", r"\1 millivolts"),
    (r"(\d+(?:\.\d+)?)\s*V\b", r"\1 volts"),
    (r"(\d+(?:\.\d+)?)\s*A\b", r"\1 amps"),
    (r"(\d+(?:\.\d+)?)\s*W\b", r"\1 watts"),
    (r"(\d+(?:\.\d+)?)\s*Gbit/s\b", r"\1 gigabits per second"),
    (r"(\d+(?:\.\d+)?)\s*Gbps\b", r"\1 gigabits per second"),
    (r"(\d+(?:\.\d+)?)\s*Mbps\b", r"\1 megabits per second"),
    (r"(\d+(?:\.\d+)?)\s*GB/s\b", r"\1 gigabytes per second"),
    (r"(\d+(?:\.\d+)?)\s*MB/s\b", r"\1 megabytes per second"),
    (r"\b(\d+)b/(\d+)b\b", r"\1 b \2 b"),
    (r"\bGen\s*(\d)x(\d)\b", r"Gen \1 by \2"),
    (r"\bT(?!EST\b|YPE\b|OKEN\b)[A-Z]{3,}[0-9]*\b", lambda m: " ".join(m.group(0))),
    (r"(\d+(?:\.\d+)?)\s*kbps\b", r"\1 kilobits per second"),
    (r"\b4b5b\b", "4 b 5 b"),
    (r"\b(Table|Figure|table|figure)\s+(\d+)-(\d+)\b", r"\1 \2 dash \3"),
    (r"\bx([12])\b", r"by \1"),
    (r"(\d+(?:\.\d+)?)\s*Mbit/s\b", r"\1 megabits per second"),
    (r"(\d+(?:\.\d+)?)\s*kbit/s\b", r"\1 kilobits per second"),
    (r"(\d+(?:\.\d+)?)\s*MHz\b", r"\1 megahertz"),
    (r"(\d+(?:\.\d+)?)\s*GHz\b", r"\1 gigahertz"),
    (r"(\d+(?:\.\d+)?)\s*kHz\b", r"\1 kilohertz"),
    (r"\s*≥\s*", " at least "),
    (r"\s*≤\s*", " at most "),
    (r"\s*≈\s*", " about "),
    (r"\s*±\s*", " plus or minus "),
    (r"\s*[→⇒]\s*", ", then "),
    (r"–", " to "),
    (r"—", ", "),
    (r"[`*#>]", ""),
]


def spoken_en(text: str) -> str:
    """英文口播的读法。不要套中文规则，否则 § 会被念成「第」。只改读法，不改字幕。"""
    s = text.strip()
    for pat, rep in EN_RULES:
        s = re.sub(pat, rep, s)

    def _split(m: re.Match) -> str:
        w = m.group(0)
        for pat, rep in CAMEL:
            w = re.sub(pat, rep, w)
        return w

    s = re.sub(r"\b[bwi][A-Z][A-Za-z0-9]*|\bbm[A-Z][A-Za-z0-9]*|\b[A-Z]?[a-z]+[A-Z][A-Za-z0-9]*", _split, s)
    s = re.sub(r"\bbm(?= ?[A-Z])", "b m", s)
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
    en_cases = {
        "§9.4.6": "section 9.4.6",
        "0x22": "hex 2 2",
        "SET_PROTOCOL": "SET PROTOCOL",
        "2.5 mA": "2.5 milliamps",
        "bInterval": "b Interval",
        "bmRequestType": "b m Request Type",
        "4.75–5.25 V": "4.75 to 5.25 volts",
        "Gen 2x2 at 10 Gbps": "Gen 2 by 2 at 10 gigabits per second",
        "128b/132b": "128 b 132 b",
        "VDP_SRC and VDAT_REF": "V D P source and V dat ref",
        "tTypeCSendSourceCap": "t Type C Send Source Cap",
        "TDCHSE0 and TT": "T D C H S E 0 and TT",
    }
    for src, expect in en_cases.items():
        got = spoken_en(src)
        if got != expect:
            bad.append(f"spoken_en({src!r}) = {got!r}，期望 {expect!r}")
    for src, expect in cases.items():
        got = spoken(src)
        if got != expect:
            bad.append(f"spoken({src!r}) = {got!r}，期望 {expect!r}")
    return bad
