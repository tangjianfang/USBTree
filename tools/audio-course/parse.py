#!/usr/bin/env python3
"""读取 course.yaml 与口播稿，估算时长。不调用语音服务。"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from spoken import spoken, spoken_en

ROOT = Path(__file__).resolve().parents[2]
COURSES = ROOT / "audio-courses"
CURRICULUM = ROOT / "site" / "data" / "learn" / "curriculum.yaml"

# 默认语速只用于合成前的估算。第一次真实合成之后，用实测句长回写 course.yaml 的 chars_per_sec。
DEFAULT_CPS = 4.2

BOILER_RE = re.compile(
    r"^\s*(?:[🌳🌿📍📌]\s*)?(?:知识树位置|本文件是整棵知识树的地图)|"
    r"^\s*(?:⬆️?\s*)?(?:返回|父节点)\s*[:：]|"
    r"^\s*(?:上一叶|下一叶|上一篇|下一篇|同级|相邻叶子|标签|Tags?)\s*[:：]"
)
NAV_HEADINGS = {"相关节点", "相关阅读", "延伸阅读", "相关文档", "导航", "参考来源", "参考资料", "参考链接", "参考文献"}

SHOWNOTES_NAME = re.compile(r"速查表|tech-doc/")


@dataclass
class Diagram:
    """跟某一句一起出现的流程图。节点标签用英文，中文只放 caption。"""
    caption: str
    caption_en: str
    mermaid: str


@dataclass
class Cue:
    subtitle: str
    spoken: str
    chapter: str
    chapter_index: int
    override: bool
    diagram: Diagram | None = None


@dataclass
class Chapter:
    title: str
    kind: str  # open | learn | chapter | recap | next
    cues: list[Cue] = field(default_factory=list)


@dataclass
class SpecRow:
    claim: str
    source: str
    note: str
    status: str


@dataclass
class Episode:
    id: str
    module: str
    title: str
    cover: str
    path: Path
    sources: list[str]
    shownotes_only: list[str]
    chapters: list[Chapter]
    cues: list[Cue]
    spec: list[SpecRow]
    shownotes: str
    raw: str
    lang: str = "zh"

    @property
    def spoken_text(self) -> str:
        return "".join(c.spoken for c in self.cues)


@dataclass
class Course:
    id: str
    path: Path
    raw: dict
    episodes: list[Episode]
    en_episodes: list[Episode]

    @property
    def dir(self) -> Path:
        return self.path.parent


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def discover(course_id: str | None = None) -> list[Path]:
    paths = sorted(COURSES.glob("*/course.yaml"))
    if course_id:
        paths = [p for p in paths if p.parent.name == course_id or load_yaml(p).get("id") == course_id]
        if not paths:
            raise SystemExit(f"找不到课程 {course_id}（audio-courses/*/course.yaml）")
    if not paths:
        raise SystemExit("audio-courses/ 下没有 course.yaml")
    return paths


def _kind(title: str) -> str:
    t = title.strip()
    low = t.lower()
    if t in {"片头", "开场", "AI 声明", "AI声明"} or low in {"opening", "cold open"}:
        return "open"
    if t in {"你将学到", "你将学到什么"} or low.startswith("you will learn"):
        return "learn"
    if t in {"回顾", "复盘"} or low in {"recap", "review"}:
        return "recap"
    if t.startswith("下集") or low.startswith("next"):
        return "next"
    return "chapter"


def _split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        raise SystemExit("口播稿缺少结束 frontmatter 的 ---")
    fm = yaml.safe_load(text[3:end]) or {}
    body = text[end + 4 :]
    return fm, body.lstrip("\n")


def _section(body: str, name: str) -> str:
    """取出 `## name` 到下一个同级 `## ` 之前的正文。"""
    m = re.search(rf"^## {re.escape(name)}\s*$", body, re.M)
    if not m:
        return ""
    rest = body[m.end() :]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def parse_episode(path: Path, lang: str = "zh") -> Episode:
    raw = path.read_text(encoding="utf-8")
    fm, body = _split_frontmatter(raw)
    spoken_src = _section(body, "口播") or _section(body, "Script")
    if not spoken_src.strip():
        raise SystemExit(f"{path} 缺少 ## 口播 或 ## Script")
    chapters: list[Chapter] = []
    current: Chapter | None = None
    pending: Diagram | None = None
    lines = spoken_src.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```diagram"):
            buf: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip() != "```":
                buf.append(lines[i])
                i += 1
            if i >= len(lines):
                raise SystemExit(f"{path} 的图示围栏没有结束")
            pending = _parse_diagram(path, "\n".join(buf))
            i += 1
            continue
        if line.startswith("### "):
            title = line[4:].strip()
            current = Chapter(title=title, kind=_kind(title))
            chapters.append(current)
            i += 1
            continue
        if line.startswith("- "):
            if current is None:
                current = Chapter(title="片头", kind="open")
                chapters.append(current)
            text = line[2:].strip()
            if text.startswith("字幕："):
                text = text[3:].strip()
            current.cues.append(Cue(text, "", current.title, len(chapters) - 1, False, pending))
            pending = None
            i += 1
            continue
        m = re.match(r"^\s+朗读[:：]\s*(.+)$", line)
        if m and current and current.cues:
            current.cues[-1].spoken = m.group(1).strip()
            current.cues[-1].override = True
        i += 1
    if pending is not None and current and current.cues:
        current.cues[-1].diagram = pending
        pending = None
    elif pending is not None:
        raise SystemExit(f"{path} 有一张图没有落到任何一句口播上")
    cues: list[Cue] = []
    for ch in chapters:
        for cue in ch.cues:
            if not cue.override:
                cue.spoken = spoken(cue.subtitle) if lang != "en" else spoken_en(cue.subtitle)
            if not cue.spoken:
                raise SystemExit(f"{path} 有一句朗读稿为空：{cue.subtitle[:40]}")
            cues.append(cue)
    spec = _parse_spec(_section(body, "规范核对表") or _section(body, "Spec check"))
    shownotes = (_section(body, "节目备注") or _section(body, "Show notes")).strip()
    return Episode(
        id=str(fm.get("id") or path.stem),
        module=str(fm.get("module") or ""),
        title=str(fm.get("title") or "").strip(),
        cover=str(fm.get("cover") or "").strip(),
        path=path,
        sources=[str(s) for s in (fm.get("sources") or [])],
        shownotes_only=[str(s) for s in (fm.get("shownotes_only") or [])],
        chapters=chapters,
        cues=cues,
        spec=spec,
        shownotes=shownotes,
        raw=raw,
        lang=lang,
    )


def _parse_diagram(path: Path, text: str) -> Diagram:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{path} 的图示不是 YAML")
    mermaid = str(data.get("mermaid") or "").strip("\n")
    if "```" in mermaid:
        raise SystemExit(f"{path} 的图示不要再套一层围栏")
    return Diagram(
        caption=str(data.get("caption") or "").strip(),
        caption_en=str(data.get("caption_en") or "").strip(),
        mermaid=mermaid,
    )


def _parse_spec(text: str) -> list[SpecRow]:
    rows: list[SpecRow] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) or c == "" for c in cells):
            continue
        if cells[0] in {"口播说法", "说法", "Claim"}:
            continue
        while len(cells) < 4:
            cells.append("")
        rows.append(SpecRow(cells[0], cells[1], cells[2], cells[3]))
    return rows


def load_course(path: Path) -> Course:
    raw = load_yaml(path)
    eps = []
    for item in raw.get("episodes") or []:
        ep_path = path.parent / item["file"]
        if not ep_path.exists():
            raise SystemExit(f"缺少口播稿 {ep_path}")
        ep = parse_episode(ep_path)
        if item.get("id") and item["id"] != ep.id:
            raise SystemExit(f"{ep_path} id={ep.id} 与 course.yaml 的 {item['id']} 不一致")
        if item.get("title") and item["title"] != ep.title:
            raise SystemExit(f"{ep_path} 标题与 course.yaml 不一致")
        eps.append(ep)
    en_eps: list[Episode] = []
    en_dir = path.parent / "en" / "episodes"
    if en_dir.is_dir() or raw.get("en_voice"):
        for item in raw.get("episodes") or []:
            ep_path = en_dir / Path(item["file"]).name
            if not ep_path.exists():
                raise SystemExit(f"缺少英文口播 {ep_path}")
            en_ep = parse_episode(ep_path, lang="en")
            if item.get("id") and item["id"] != en_ep.id:
                raise SystemExit(f"{ep_path} id={en_ep.id} 与 {item['id']} 不一致")
            en_eps.append(en_ep)
    return Course(
        id=str(raw.get("id") or path.parent.name),
        path=path,
        raw=raw,
        episodes=eps,
        en_episodes=en_eps,
    )


def gaps_of(course: Course) -> dict[str, float]:
    g = course.raw.get("gaps") or {}
    return {
        "lead_in": float(g.get("lead_in", 0.40)),
        "sentence": float(g.get("sentence", 0.26)),
        "chapter": float(g.get("chapter", 0.85)),
        "lead_out": float(g.get("lead_out", 0.80)),
    }


def estimate(course: Course, ep: Episode) -> dict:
    g = gaps_of(course)
    est = course.raw.get("estimate") or {}
    if ep.lang == "en":
        cps = float(est.get("en_chars_per_sec") or 13)
    else:
        cps = float(est.get("chars_per_sec") or DEFAULT_CPS)
    chars = sum(len(c.spoken) for c in ep.cues)
    speech = chars / cps if cps else 0
    gap = g["lead_in"] + g["lead_out"]
    prev_ch = None
    for i, cue in enumerate(ep.cues):
        if i == 0:
            prev_ch = cue.chapter_index
            continue
        gap += g["chapter"] if cue.chapter_index != prev_ch else g["sentence"]
        prev_ch = cue.chapter_index
    budget = (course.raw.get("budget") or {})
    return {
        "sentences": len(ep.cues),
        "chars": chars,
        "speech_sec": speech,
        "gap_sec": gap,
        "total_sec": speech + gap,
        "cps": cps,
        "f0_calls": len(ep.cues),
        "f0_per_min": int(budget.get("f0_rest_per_min") or 20),
        "month_chars": int(budget.get("neural_chars_per_month") or 500_000),
    }


def fmt_min(sec: float) -> str:
    return f"{sec / 60:.1f}"


def script_hash(course: Course) -> str:
    h = hashlib.sha1()
    h.update(course.path.read_bytes())
    for ep in course.episodes:
        h.update(ep.path.read_bytes())
    for ep in course.en_episodes:
        h.update(ep.path.read_bytes())
    return h.hexdigest()[:16]


def curriculum() -> dict:
    return load_yaml(CURRICULUM)


def module_map() -> dict[str, dict]:
    return {m["id"]: m for m in curriculum().get("modules") or []}


def track_modules(track_id: str) -> list[str]:
    for t in curriculum().get("tracks") or []:
        if t.get("id") == track_id:
            return list(t.get("modules") or [])
    return []


def strip_lesson(text: str) -> str:
    """去掉知识树导航样板，保留表和正文。Mermaid 改成一句提示，避免被当成口播。"""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            text = text[end + 4 :]
    out = []
    in_code = False
    skip_level = 0
    for line in text.splitlines():
        if line.startswith("```"):
            if not in_code and "mermaid" in line:
                out.append("【图。口播时改述，不要念源码，也不要念箭头。】")
                in_code = True
                continue
            if in_code:
                in_code = False
                continue
            in_code = True
            out.append(line)
            continue
        if in_code:
            continue
        m = re.match(r"^(#{2,6})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            title = m.group(2).strip()
            if skip_level and lvl <= skip_level:
                skip_level = 0
            if not skip_level and title in NAV_HEADINGS:
                skip_level = lvl
        if skip_level:
            continue
        if BOILER_RE.search(line):
            continue
        if line.strip().startswith(">") and ("知识树位置" in line or "上一叶" in line or "下一叶" in line or "返回" in line):
            continue
        out.append(line)
    return "\n".join(out).strip() + "\n"


def gather_lines(course: Course) -> list[str]:
    mods = module_map()
    lines = [f"课程 {course.id} · 路线 {course.raw.get('track_id')}"]
    for mid in course.raw.get("modules") or []:
        m = mods.get(mid)
        if not m:
            lines.append(f"  模块 {mid} 不在 curriculum.yaml")
            continue
        lines.append(f"模块 {mid} · {m.get('title')} · {m.get('goal')}")
        for rel in m.get("lessons") or []:
            flag = "节目备注" if SHOWNOTES_NAME.search(rel) else "可入口播来源"
            p = ROOT / rel
            if not p.exists():
                lines.append(f"  缺失 {rel}")
                continue
            stripped = strip_lesson(p.read_text(encoding="utf-8"))
            lines.append(f"  [{flag}] {rel} · 去样板后 {len(stripped)} 字")
    lines.append("速查表与 tech-doc 放进节目备注，不单独成集。集与集的顺序跟 curriculum 里这条路线的模块顺序一致。")
    return lines
