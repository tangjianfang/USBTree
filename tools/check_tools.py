#!/usr/bin/env python3
"""工具库数据校验（tools/validate.sh 第 13 项）。

检查 site/src/data/tools/*.yaml：
  - 必填字段齐全，枚举值合法（枚举来自 _schema.yaml）
  - id 唯一且符合 [a-z0-9-]；official_url / repo_url 不重复且为 https
  - verified 为 YYYY-MM-DD 且不晚于今天；version_date 格式正确
  - verify_status=待核实 时必须写 verify_notes；version/license 含「待核实」时状态不能是 ok
  - related 指向的知识库文章真实存在；desc 长度适中（自写摘要，避免整段复制厂商文案）
只读、不联网。链接可达性与版本号按 docs/platform-roadmap.md 的核对流程复核后更新 verified。
"""
import datetime
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("check_tools: 需要 PyYAML（pip install pyyaml）")

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "site/src/data/tools"
REQUIRED = ["id", "name", "vendor", "category", "group", "type", "platforms", "license", "price",
            "protocols", "use_cases", "official_url", "version", "verified", "verify_status", "desc", "pros", "cons"]
OPTIONAL = {"repo_url", "version_date", "lifecycle", "verify_notes", "related", "site_page", "note", "placeholder"}
ENUM_SCALAR = ["category", "group", "type", "price", "lifecycle", "verify_status"]
ENUM_LIST = ["platforms", "protocols", "use_cases"]
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def main() -> int:
    if not DIR.is_dir():
        print(f"  缺少目录 {DIR.relative_to(ROOT)}")
        return 1
    schema = yaml.safe_load((DIR / "_schema.yaml").read_text(encoding="utf-8"))
    today = datetime.date.today().isoformat()
    problems, ids, urls, n, pending = [], {}, {}, 0, 0
    for f in sorted(DIR.glob("*.yaml")):
        if f.name.startswith("_"):
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for i, t in enumerate(data.get("tools") or []):
            n += 1
            where = f"{f.name}#{i + 1}({t.get('id', '?')})"
            for k in REQUIRED:
                if t.get(k) in (None, "", []):
                    problems.append(f"{where}: 缺少字段 {k}")
            for k in t:
                if k not in REQUIRED and k not in OPTIONAL:
                    problems.append(f"{where}: 未知字段 {k}")
            tid = str(t.get("id", ""))
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", tid):
                problems.append(f"{where}: id 只能用小写字母、数字、连字符")
            if tid in ids:
                problems.append(f"{where}: id 与 {ids[tid]} 重复")
            ids[tid] = where
            for k in ENUM_SCALAR:
                v = t.get(k)
                if v is not None and str(v) not in (schema.get(k) or {}):
                    problems.append(f"{where}: {k}={v} 不在 _schema.yaml 枚举中")
            for k in ENUM_LIST:
                for v in t.get(k) or []:
                    if v not in (schema.get(k) or {}):
                        problems.append(f"{where}: {k} 含未知值 {v}")
            for k in ("official_url", "repo_url"):
                u = t.get(k)
                if not u:
                    continue
                if not str(u).startswith("https://"):
                    problems.append(f"{where}: {k} 必须是 https 链接")
                key = (k, str(u).rstrip("/"))
                if key in urls and not t.get("placeholder"):
                    problems.append(f"{where}: {k} 与 {urls[key]} 重复")
                urls[key] = where
            ver = str(t.get("verified", ""))
            if not DATE.match(ver):
                problems.append(f"{where}: verified 必须是 YYYY-MM-DD")
            elif ver > today:
                problems.append(f"{where}: verified {ver} 晚于今天")
            vd = t.get("version_date")
            if vd is not None and not DATE.match(str(vd)):
                problems.append(f"{where}: version_date 必须是 YYYY-MM-DD")
            status = t.get("verify_status")
            if status == "待核实":
                pending += 1
                if not t.get("verify_notes"):
                    problems.append(f"{where}: 待核实条目需写 verify_notes")
            if status == "ok" and "待核实" in str(t.get("version", "")) + str(t.get("license", "")):
                problems.append(f"{where}: version/license 含「待核实」但 verify_status=ok")
            for r in t.get("related") or []:
                if not (ROOT / r).is_file():
                    problems.append(f"{where}: related 文章不存在 {r}")
            d = str(t.get("desc", ""))
            if not 10 <= len(d) <= 160:
                problems.append(f"{where}: desc 长度 {len(d)}，应在 10–160 字之间（自写摘要）")
    for p in problems:
        print("  " + p)
    if problems:
        return 1
    print(f"  {n} 个工具条目（{pending} 条标注待核实），字段/枚举/链接/核对日期全部合规")
    return 0


if __name__ == "__main__":
    sys.exit(main())
