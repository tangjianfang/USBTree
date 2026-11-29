#!/usr/bin/env python3
"""English mode must not show Chinese chrome.

Source checks always run (learn titles, tools overlay, graph names, the map.astro
pickTitle bug). When site/dist/en exists, every HTML page is scanned too.
Pass --allow-missing-dist so tools/validate.sh can run before a site build.
The site workflow runs this script after the build, without that flag.

Known leftovers live in tools/en-locale-fallbacks.txt. The check fails if that
list gains or loses an entry.
"""
import argparse
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("check_en_locale: 需要 PyYAML（pip install pyyaml）")

ROOT = Path(__file__).resolve().parent.parent
FALLBACKS = ROOT / "tools" / "en-locale-fallbacks.txt"
DIST = ROOT / "site" / "dist" / "en"
HAN = re.compile(r"[\u4e00-\u9fff]")
# 仓库路径：以两位编号开头的文件名，或同时含汉字和斜杠的目录。可见文字如果就是路径，不算漏译。
PATH_TOKEN = re.compile(
    r"(?:(?:\.\./|\./)*"
    r"(?:"
    r"\d{2}-[\w.+\-\u4e00-\u9fff]+(?:/[\w.+\-\u4e00-\u9fff]*)*(?:\.(?:md|ya?ml|py|mjs|json|mmd|txt))?"
    r"|"
    r"[\w.\-\u4e00-\u9fff]+(?:/[\w.\-\u4e00-\u9fff]*)+"
    r"))"
)
AUTONYM = "简体中文"


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def load_fallbacks():
    articles, captions, graphs = [], [], []
    if not FALLBACKS.is_file():
        sys.exit(f"check_en_locale: 缺少 {FALLBACKS.relative_to(ROOT)}")
    for raw in FALLBACKS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        kind, _, value = line.partition(":")
        value = value.strip()
        if kind == "article" and value:
            articles.append(value)
        elif kind == "captions" and value:
            captions.append(value)
        elif kind == "graph" and value:
            graphs.append(value)
        else:
            sys.exit(f"check_en_locale: 无法识别的回退行: {raw}")
    return articles, captions, graphs


def fm_title(text: str):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].splitlines():
                if line.startswith("title:"):
                    return line.split(":", 1)[1].strip().strip("\"'")
    m = re.search(r"^# (.+)$", text, re.M)
    return m.group(1).strip() if m else None


def site_pages():
    """Repo-relative markdown that prepare.mjs publishes. Mirrors that walk."""
    pages = []

    def walk(rel):
        base = ROOT / rel
        if not base.is_dir():
            return []
        out = []
        for p in base.rglob("*.md"):
            if p.is_file():
                out.append(p.relative_to(ROOT).as_posix())
        return out

    for name in ("README.md", "00-知识树总图.md", "COVERAGE.md", "CONTRIBUTING.md"):
        if (ROOT / name).is_file():
            pages.append(name)
    for d in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^\d\d-", p.name)):
        pages.extend(sorted(walk(d.name)))
    pages.extend(sorted(walk("skills")))
    pages.extend(sorted(walk("docs")))
    tech = ROOT / "tech-doc"
    if tech.is_dir():
        for p in sorted(tech.glob("*.md")):
            if p.name != "llms-full.md":
                pages.append(f"tech-doc/{p.name}")
    if (ROOT / "ai-kb" / "README.md").is_file():
        pages.append("ai-kb/README.md")
    return pages


def glossary_en():
    gloss = {}
    for line in read("90-附录/01-术语表.md").splitlines():
        m = re.match(r"^-\s+(.+?)[（(](.+?)[）)]", line)
        if m:
            gloss[m.group(1).strip()] = m.group(2).strip()
    return gloss


def english_article_title(rel: str):
    path = ROOT / "i18n" / "en" / rel
    if not path.is_file():
        path = ROOT / rel
    if not path.is_file():
        return None
    return fm_title(path.read_text(encoding="utf-8"))


def graph_names():
    """Same rule as prepare.mjs entityName: glossary stem, else a unique article title."""
    ents = yaml.safe_load(read("graph/entities.yaml"))["entities"]
    gloss = glossary_en()
    owners = Counter(e.get("docs") for e in ents if e.get("docs"))
    translated, leftover = {}, {}
    for e in ents:
        name = e.get("name") or ""
        if not HAN.search(name):
            translated[e["id"]] = name
            continue
        stem = re.sub(r"（.*?）", "", name)
        stem = re.sub(r"\(.*?\)", "", stem).strip()
        if stem in gloss or name in gloss:
            translated[e["id"]] = gloss.get(stem) or gloss[name]
            continue
        docs = e.get("docs")
        if docs and owners[docs] == 1:
            title = english_article_title(docs)
            if title and not HAN.search(title):
                translated[e["id"]] = title
                continue
        leftover[e["id"]] = name
    return translated, leftover


def check_articles(articles, problems):
    pages = set(site_pages())
    listed_pages = set()
    for rel in articles:
        path = ROOT / rel
        if rel.endswith("/"):
            if not path.is_dir():
                problems.append(f"回退目录不存在: {rel}")
            continue
        if not path.is_file():
            problems.append(f"回退文件不存在: {rel}")
        if rel in pages:
            listed_pages.add(rel)
    missing = []
    for rel in sorted(pages):
        if (ROOT / "i18n" / "en" / rel).is_file():
            if rel in listed_pages:
                problems.append(f"回退列表里的站点页已经有英文译文，请删掉: {rel}")
            continue
        covered = rel in listed_pages or any(
            rel.startswith(d) for d in articles if d.endswith("/")
        )
        if not covered:
            missing.append(rel)
    if missing:
        problems.append("站点页没有 i18n/en 译文，也没有写进回退列表: " + ", ".join(missing[:12]))


def check_graph(graphs, problems):
    _translated, leftover = graph_names()
    listed = set(graphs)
    extra = sorted(listed - set(leftover))
    absent = sorted(set(leftover) - listed)
    if extra:
        problems.append("这些图谱实体已经有英文名，请从回退列表删除: " + ", ".join(extra[:12]))
    if absent:
        shown = ", ".join(f"{i} ({leftover[i]})" for i in absent[:8])
        problems.append("这些图谱实体名仍是中文，但回退列表没有: " + shown)
    generated = ROOT / "site" / "src" / "generated" / "graph.en.json"
    if not generated.is_file():
        return
    import json
    data = json.loads(generated.read_text(encoding="utf-8"))
    nodes = data.get("nodes") or data
    by_id = {n["id"]: n.get("name") or "" for n in nodes}
    han_ids = {i for i, name in by_id.items() if HAN.search(name)}
    if han_ids != set(leftover):
        problems.append(
            "graph.en.json 里的中文节点和解析规则不一致: "
            + ", ".join(sorted(han_ids.symmetric_difference(leftover))[:12])
        )


def check_learn(problems):
    cur = yaml.safe_load(read("site/data/learn/curriculum.yaml"))
    mods = yaml.safe_load(read("i18n/en/learn/modules.yaml")) or {}
    for m in cur["modules"]:
        em = mods.get(m["id"]) or {}
        if not em.get("title") or HAN.search(str(em.get("title"))) or not em.get("goal") or HAN.search(str(em.get("goal"))):
            problems.append(f"学习模块缺少英文 title/goal: {m['id']}")
    # i18n.yaml 的界面句用了 JS YAML 能接受、PyYAML 不接受的问号，所以只切出这三段。
    i18n_text = read("site/data/learn/i18n.yaml")
    sections = {}
    for name in ("tracks", "categories", "stages"):
        m = re.search(rf"(?m)^{name}:\n(.*?)(?=^[A-Za-z]|\Z)", i18n_text, re.S)
        sections[name] = m.group(1) if m else ""
    for block, key in (("categories", "label"), ("stages", "label"), ("tracks", "title")):
        src = cur.get(block) or {}
        ids = list(src.keys()) if isinstance(src, dict) else [x["id"] for x in src]
        found = dict(re.findall(rf"(?m)^  ([^\s:]+): \{{ {key}: ([^,\n]+)", sections[block]))
        for i in ids:
            text = found.get(str(i), "").strip().strip("\"'")
            if not text or HAN.search(text):
                problems.append(f"学习中心 {block}.{i} 没有英文{key}")
    en_q = {}
    qdir = ROOT / "i18n" / "en" / "learn" / "quiz"
    for f in sorted(qdir.glob("*.yaml")):
        for q in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("questions") or []:
            en_q[q["id"]] = q
    for f in sorted((ROOT / "site" / "data" / "learn" / "quiz").glob("*.yaml")):
        for q in yaml.safe_load(f.read_text(encoding="utf-8"))["questions"]:
            eq = en_q.get(q["id"])
            if not eq or not eq.get("q") or HAN.search(str(eq.get("q"))):
                problems.append(f"题目缺少英文题干: {q['id']}")
                break
    cards = yaml.safe_load(read("site/data/learn/cards.yaml")).get("cards") or []
    en_cards = {
        c["id"]: c
        for c in (yaml.safe_load(read("i18n/en/learn/cards.yaml")).get("cards") or [])
    }
    for c in cards:
        ec = en_cards.get(c["id"]) or {}
        if not ec.get("front") or HAN.search(str(ec.get("front"))):
            problems.append(f"记忆卡缺少英文正面: {c['id']}")
            break


def check_tools(problems):
    hub = read("site/scripts/tools-hub.mjs")
    if "待核实" not in hub or "to be verified" not in hub or "nameEn" not in hub:
        problems.append("tools-hub.mjs 没有把待核实映射成 to be verified，或没有写出 nameEn")
    astro = read("site/src/components/ToolsHub.astro")
    if "nameEn" not in astro or "descEn" not in astro:
        problems.append("ToolsHub.astro 在英文模式仍会显示中文 name/desc")
    overlay = yaml.safe_load(read("site/src/data/tools/_en.yaml")) or {}
    tokens = {"待核实", "待补充"}
    for f in sorted((ROOT / "site" / "src" / "data" / "tools").glob("*.yaml")):
        if f.name.startswith("_"):
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for t in data.get("tools") or []:
            ov = overlay.get(t["id"]) or {}
            if t["id"] not in overlay and any(HAN.search(str(t.get(k) or "")) for k in ("desc", "name", "vendor")):
                problems.append(f"工具没有英文旁路: {t['id']}")
                continue
            for k in ("name", "vendor", "version", "license", "desc", "note"):
                src = t.get(k)
                if not HAN.search(str(src or "")):
                    continue
                if str(src) in tokens:
                    continue
                got = ov.get(k)
                if got in (None, "") or HAN.search(str(got)):
                    problems.append(f"工具英文字段仍是中文或缺失: {t['id']}.{k}")
            for k in ("pros", "cons", "verify_notes"):
                src = t.get(k) or []
                if not any(HAN.search(str(x)) for x in src):
                    continue
                if all(str(x) in tokens for x in src):
                    continue
                got = ov.get(k) or []
                if not got or any(HAN.search(str(x)) for x in got):
                    problems.append(f"工具英文字段仍是中文或缺失: {t['id']}.{k}")


def check_source(problems):
    map_text = read("site/src/pages/learn/map.astro")
    pre = next((line for line in map_text.splitlines() if "nd-pre" in line), "")
    if "pickTitle" not in pre:
        problems.append("map.astro 的前置模块仍直接读 .title，英文页会显示中文模块名")
    learn = read("site/src/learn/LearnPage.astro")
    if "titleEn: l.titleEn" not in learn and "titleEn: l.titleEn" not in learn.replace(" ", ""):
        if not re.search(r"titleEn:\s*l\.titleEn", learn):
            problems.append("LearnPage 内嵌的课程 JSON 丢掉了 titleEn")
    dash = read("site/src/learn/dash.ts")
    if "pickTitle" not in dash:
        problems.append("dash.ts 没有用 pickTitle，英文看板会显示中文标题")
    tts = read("tools/gen_tts.py")
    for needle in ("Related nodes", "Previous leaf", "Knowledge[- ]tree location", "Sources"):
        if needle not in tts:
            problems.append(f"gen_tts.py 的英文导航跳过名单缺少 {needle}")
    for rel in site_pages():
        if not rel.startswith("site/"):
            pass
    # 手写组件里，英文分支不能再把 .title 用顿号拼出来。
    for p in (ROOT / "site" / "src").rglob("*.astro"):
        text = p.read_text(encoding="utf-8")
        for i, line in enumerate(text.splitlines(), 1):
            if ".title" not in line or "、" not in line:
                continue
            if "pickTitle" in line or "titleEn" in line:
                continue
            if line.strip().startswith("//") or line.strip().startswith("*"):
                continue
            problems.append(f"{p.relative_to(ROOT)}:{i} 用顿号拼接 .title")


def strip_allowed(text: str, in_code: bool) -> str:
    text = text.replace(AUTONYM, "")
    # 学习中心语言开关上的「中」是中文自称，和语言菜单里的「简体中文」同一类。
    if text.strip() == "中":
        return ""
    text = PATH_TOKEN.sub(" ", text)
    if in_code:
        text = re.sub(r"[^\s]+(?:\.(?:md|ya?ml|py|mjs|json|mmd|txt))\b", " ", text)
        # 数据里的状态词。英文页可以在代码里写出原值，显示文案仍是 to be verified / to be filled in。
        text = text.replace("待核实", "").replace("待补充", "")
    return text


def mermaid_labels(src: str) -> str:
    parts = []
    parts += re.findall(r'\["([^"]*)"\]', src)
    parts += re.findall(r"\['([^']*)'\]", src)
    parts += re.findall(r"\[([^\]\"']+)\]", src)
    parts += re.findall(r"\|([^|]*)\|", src)
    parts += re.findall(r"(?m)^subgraph\s+(.+)$", src)
    return "\n".join(parts)


class Visible(HTMLParser):
    def __init__(self, skip_main=False, skip_details=False):
        super().__init__(convert_charrefs=True)
        self.skip_main = skip_main
        self.skip_details = skip_details
        self.parts = []
        self.skip = 0
        self.main = 0
        self.details = 0
        self.code = 0
        self.mermaid = 0
        self._mermaid_buf = []
        self._stack = []

    def _hidden(self):
        return self.skip or (self.skip_main and self.main) or (self.skip_details and self.details)

    def handle_starttag(self, tag, attrs):
        ad = {k: (v or "") for k, v in attrs}
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "main":
            self.main += 1
        if tag == "details":
            self.details += 1
        classes = ad.get("class", "")
        is_mermaid = "mermaid" in classes.split()
        self._stack.append((tag, is_mermaid, tag in ("code", "pre") or is_mermaid))
        if tag in ("code", "pre") or is_mermaid:
            self.code += 1
        if is_mermaid:
            self.mermaid += 1
            self._mermaid_buf.append("")
        if self.skip:
            return
        if self._hidden() and tag != "details":
            return
        for key in ("alt", "aria-label", "title", "placeholder"):
            if ad.get(key) and not self._hidden():
                self.parts.append((ad[key], False))
        if tag == "meta":
            name = (ad.get("name") or ad.get("property") or "").lower()
            if name in ("description", "og:description", "twitter:description") and ad.get("content"):
                self.parts.append((ad["content"], False))

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag == "main" and self.main:
            self.main -= 1
        if tag == "details" and self.details:
            self.details -= 1
        for i in range(len(self._stack) - 1, -1, -1):
            opened, is_mermaid, is_code = self._stack[i]
            if opened != tag:
                continue
            self._stack.pop(i)
            if is_code and self.code:
                self.code -= 1
            if is_mermaid and self.mermaid:
                self.mermaid -= 1
            break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if self.skip or self._hidden():
            return
        if self.mermaid:
            self._mermaid_buf[-1] += data
            return
        self.parts.append((data, self.code > 0))

    def finish(self):
        for buf in self._mermaid_buf:
            self.parts.append((mermaid_labels(buf), False))
        return self.parts


def check_html(captions, articles, problems):
    if not DIST.is_dir():
        return None
    pages = set(site_pages())
    page_fallback = set()
    for rel in articles:
        if rel in pages and not (ROOT / "i18n" / "en" / rel).is_file():
            # dist path is the slug prepare emits; callers list HTML paths via captions/page only.
            page_fallback.add(rel)
    caption_set = set(captions)
    n = 0
    for html in sorted(DIST.rglob("*.html")):
        rel = html.relative_to(DIST).as_posix()
        n += 1
        if rel not in caption_set and rel.replace("/index.html", "/") not in caption_set:
            pass
        raw = html.read_text(encoding="utf-8", errors="replace")
        parser = Visible(skip_details=rel in caption_set)
        try:
            parser.feed(raw)
        except Exception as exc:
            problems.append(f"{rel}: HTML 解析失败 {exc}")
            continue
        chunks = []
        for text, in_code in parser.finish():
            chunks.append(strip_allowed(text, in_code))
        visible = "\n".join(chunks)
        if HAN.search(visible):
            snip = next(HAN.finditer(visible)).start()
            frag = visible[max(0, snip - 30): snip + 30].replace("\n", " ")
            problems.append(f"{rel}: {frag}")
            if sum(1 for p in problems if p.startswith(tuple("0123456789abcdefghijklmnopqrstuvwxyz"))) > 40:
                break
    missing_caps = [c for c in caption_set if not (DIST / c).is_file()]
    if missing_caps:
        problems.append("回退列表里的字幕页不在本次构建中: " + ", ".join(missing_caps))
    return n


def main(argv) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-missing-dist", action="store_true")
    args = ap.parse_args(argv)
    problems = []
    articles, captions, graphs = load_fallbacks()
    check_articles(articles, problems)
    check_graph(graphs, problems)
    check_learn(problems)
    check_tools(problems)
    check_source(problems)
    if not DIST.is_dir():
        if not args.allow_missing_dist:
            problems.append(f"没有 {DIST.relative_to(ROOT)}。先构建站点，或在 validate 里加 --allow-missing-dist")
        n = None
    else:
        n = check_html(captions, articles, problems)
    if problems:
        print(f"  英文站可见中文: {len(problems)} 处")
        for p in problems[:50]:
            print(f"  - {p}")
        if len(problems) > 50:
            print(f"  - … 另有 {len(problems) - 50} 处")
        return 1
    where = f"扫描 {n} 个 HTML" if n is not None else "尚未构建，跳过 HTML"
    print(f"  通过（{where}；图谱保留中文名 {len(graphs)} 个；文章回退 {len(articles)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
