#!/usr/bin/env python3
"""学习中心数据校验：site/data/learn/（curriculum.yaml、quiz/*.yaml、cards.yaml）。

检查项：
  1. 课程体系：分类/阶段/模块/路径 id 唯一且引用存在；模块的课（lessons）文件存在；前置无环；
  2. 题库：id 唯一、字段齐全、题型合法、答案下标合法；src 文件存在；
     ev（出处原文片段）必须逐字出现在 src 中（忽略 Markdown 加粗/反引号与空白差异）——保证题目只来自站内文章；
  3. 记忆卡：同上（id、m、front、back、src、ev）；
  4. 每个模块至少 1 道题或 1 张卡（提示），全库题量统计。
用法：python3 tools/check_learn.py [--stats]   退出码 0 = 通过
"""
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # CI 已安装 PyYAML；本地缺失时给出明确提示
    print("  缺少 PyYAML：python3 -m pip install pyyaml")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data" / "learn"
TYPES = {"single", "multi", "tf", "fill", "order"}
problems = []
_cache = {}


def norm(s: str) -> str:
    s = str(s)
    s = s.replace("**", "").replace("__", "").replace("`", "")
    return re.sub(r"\s+", "", s)


def src_text(rel: str):
    if rel not in _cache:
        p = ROOT / rel
        _cache[rel] = norm(p.read_text(encoding="utf-8")) if p.is_file() else None
    return _cache[rel]


def check_ev(kind, item):
    rel, ev = item.get("src"), item.get("ev")
    if not rel or not ev:
        problems.append(f"{kind} {item.get('id')}: 缺少 src 或 ev")
        return
    txt = src_text(rel)
    if txt is None:
        problems.append(f"{kind} {item.get('id')}: 出处文件不存在 {rel}")
    elif norm(ev) not in txt:
        problems.append(f"{kind} {item.get('id')}: 出处片段未在 {rel} 中找到：{ev[:60]}")


def main():
    cur = yaml.safe_load((DATA / "curriculum.yaml").read_text(encoding="utf-8"))
    stages = {int(k) for k in cur["stages"]}
    cats = [c["id"] for c in cur["categories"]]
    mods = {m["id"]: m for m in cur["modules"]}
    if len(mods) != len(cur["modules"]):
        problems.append("模块 id 重复")
    if len(set(cats)) != len(cats):
        problems.append("分类 id 重复")
    for m in cur["modules"]:
        if m.get("category") not in cats:
            problems.append(f"模块 {m['id']}: 分类不存在 {m.get('category')}")
        if m.get("stage") not in stages:
            problems.append(f"模块 {m['id']}: 阶段非法 {m.get('stage')}")
        if not m.get("lessons"):
            problems.append(f"模块 {m['id']}: 没有课")
        for rel in m.get("lessons", []):
            if not (ROOT / rel).is_file():
                problems.append(f"模块 {m['id']}: 课文件不存在 {rel}")
        for p in m.get("prereqs", []):
            if p not in mods:
                problems.append(f"模块 {m['id']}: 前置不存在 {p}")
    # 前置无环
    state = {}

    def dfs(mid, stack):
        state[mid] = 1
        for p in mods[mid].get("prereqs", []):
            if p not in mods:
                continue
            if state.get(p) == 1:
                problems.append(f"前置成环：{' → '.join(stack + [p])}")
            elif not state.get(p):
                dfs(p, stack + [p])
        state[mid] = 2

    for mid in mods:
        if not state.get(mid):
            dfs(mid, [mid])
    tids = set()
    for t in cur["tracks"]:
        if t["id"] in tids:
            problems.append(f"路径 id 重复 {t['id']}")
        tids.add(t["id"])
        seen = []
        for mid in t["modules"]:
            if mid not in mods:
                problems.append(f"路径 {t['id']}: 模块不存在 {mid}")
                continue
            for p in mods[mid].get("prereqs", []):
                if p in t["modules"] and p not in seen:
                    problems.append(f"路径 {t['id']}: {mid} 的前置 {p} 排在它后面")
            seen.append(mid)

    # 题库
    qids, per_mod = set(), {}
    for f in sorted((DATA / "quiz").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for q in doc.get("questions", []):
            qid = q.get("id")
            if not qid or qid in qids:
                problems.append(f"{f.name}: 题目 id 缺失或重复 {qid}")
            qids.add(qid)
            if q.get("m") not in mods:
                problems.append(f"题 {qid}: 模块不存在 {q.get('m')}")
            per_mod[q.get("m")] = per_mod.get(q.get("m"), 0) + 1
            t = q.get("type")
            if t not in TYPES:
                problems.append(f"题 {qid}: 题型非法 {t}")
            if not q.get("q") or not q.get("explain"):
                problems.append(f"题 {qid}: 缺少题干或解析")
            a = q.get("answer")
            if t == "single":
                opts = q.get("options") or []
                if len(opts) < 2 or not isinstance(a, int) or not 0 <= a < len(opts):
                    problems.append(f"题 {qid}: 单选选项/答案不合法")
                if len(set(map(str, opts))) != len(opts):
                    problems.append(f"题 {qid}: 选项重复")
            elif t == "multi":
                opts = q.get("options") or []
                if len(opts) < 3 or not isinstance(a, list) or not a or any((not isinstance(i, int)) or i < 0 or i >= len(opts) for i in a):
                    problems.append(f"题 {qid}: 多选选项/答案不合法")
            elif t == "tf":
                if not isinstance(a, bool):
                    problems.append(f"题 {qid}: 判断题答案须为 true/false")
            elif t == "fill":
                if not isinstance(a, list) or not a:
                    problems.append(f"题 {qid}: 填空答案须为非空列表")
                if "___" not in str(q.get("q")) and "__" not in str(q.get("q")):
                    problems.append(f"题 {qid}: 填空题干缺少 ___ 占位")
            elif t == "order":
                items = q.get("items") or []
                if len(items) < 3:
                    problems.append(f"题 {qid}: 排序题至少 3 项")
            check_ev("题", q)
            if q.get("see") and src_text(q["see"]) is None:
                problems.append(f"题 {qid}: see 指向的文件不存在 {q['see']}")
    # 记忆卡
    cids, card_mod = set(), {}
    cards_file = DATA / "cards.yaml"
    if cards_file.is_file():
        doc = yaml.safe_load(cards_file.read_text(encoding="utf-8")) or {}
        for c in doc.get("cards", []):
            cid = c.get("id")
            if not cid or cid in cids:
                problems.append(f"卡片 id 缺失或重复 {cid}")
            cids.add(cid)
            if c.get("m") not in mods:
                problems.append(f"卡片 {cid}: 模块不存在 {c.get('m')}")
            card_mod[c.get("m")] = card_mod.get(c.get("m"), 0) + 1
            if not c.get("front") or not c.get("back"):
                problems.append(f"卡片 {cid}: 缺少正反面")
            check_ev("卡片", c)
    if qids & cids:
        problems.append(f"题目与卡片 id 冲突：{sorted(qids & cids)[:5]}")
    for mid in mods:
        if not per_mod.get(mid) and not card_mod.get(mid):
            problems.append(f"模块 {mid}: 没有任何题目或记忆卡")

    if "--stats" in sys.argv:
        for mid, m in mods.items():
            print(f"  {mid:16s} {m['title']:<20s} 题 {per_mod.get(mid, 0):3d}  卡 {card_mod.get(mid, 0):3d}")
    if problems:
        for p in problems:
            print("  " + p)
        print(f"  共 {len(problems)} 处问题")
        return 1
    print(f"  学习中心：{len(cats)} 个分类 · {len(mods)} 个模块 · {len(cur['tracks'])} 条路径 · {len(qids)} 道题 · {len(cids)} 张记忆卡，出处片段全部命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())
