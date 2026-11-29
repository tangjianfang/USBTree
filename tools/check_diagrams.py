#!/usr/bin/env python3
"""USBTree 图表自检（docs/diagram-style.md）。

用法：python3 tools/check_diagrams.py [--strict] [文件 ...]
  1. 调用 tech-doc skill 的 check_mermaid.py（含真实 Mermaid 解析器）做语法/风格检查，
     并按本仓库约定过滤：站点全局注入主题，所以不要求块内 %%{init}%% 头与 %% level 标记；
     tech-doc/ 下由 skill 生成的文档按 skill 原规则检查。
     skill 路径：环境变量 TECHDOC_SKILL，默认 ~/.claude/skills/tech-doc。
  2. 仓库自有规则：flowchart 不用 `graph`/`TD`；classDef 颜色必须取自规范色板；
     知识库正文（tech-doc/ 以外）不写 %%{init}%%。
退出码：有 ERROR 时为 1；--strict 时 WARN 也算失败。
"""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = ('videos/', 'site/', 'ai-kb/', 'node_modules/')
PALETTE = {
    'host': 'fill:#dbeafe,stroke:#2563eb,color:#1e3a8a', 'os': 'fill:#ffedd5,stroke:#ea580c,color:#7c2d12',
    'driver': 'fill:#fee2e2,stroke:#dc2626,color:#7f1d1d', 'hw': 'fill:#cffafe,stroke:#0891b2,color:#164e63',
    'device': 'fill:#f3e8ff,stroke:#9333ea,color:#581c87', 'state': 'fill:#dcfce7,stroke:#16a34a,color:#14532d',
    'ext': 'fill:#fef9c3,stroke:#ca8a04,color:#713f12', 'note': 'fill:#f3f4f6,stroke:#6b7280,color:#374151',
    'error': 'fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3',
    'decision': 'fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px',
    'faded': 'opacity:0.6,stroke-dasharray:4 3',
}
# skill 规则里与站点全局主题重复、或只适用于 skill 自写文档的项（KB 正文忽略）
IGNORE_KB = [r'no standard style header', r'style header differs', r"no `%% level", r'no autonumber',
             r'step table', r'participants outside any box', r'box without a colour', r'could not parse statement',
             r'numbering gaps', r'reused on edges', r'more size warning', r'L0 ', r'L2 ']
FILL_OK = {v.split(',')[0].split(':')[1] for v in PALETTE.values() if v.startswith('fill')}


def md_files(args):
    if args:
        return [Path(a).resolve() for a in args]
    out = []
    for p in sorted(ROOT.rglob('*.md')):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(SKIP) or '```mermaid' not in p.read_text(encoding='utf-8'):
            continue
        out.append(p)
    return out


def own_checks(p):
    rel = p.relative_to(ROOT).as_posix(); errs = []
    text = p.read_text(encoding='utf-8')
    for m in re.finditer(r'^```mermaid\n(.*?)^```', text, re.S | re.M):
        line0 = text[:m.start()].count('\n') + 1
        body = m.group(1)
        if not rel.startswith('tech-doc/') and '%%{init' in body:
            errs.append((rel, line0, 'ERROR', '知识库正文不写 %%{init}%%：主题由站点全局注入'))
        first = next((l.strip() for l in body.split('\n') if l.strip() and not l.strip().startswith('%%')), '')
        if re.match(r'^graph\b', first):
            errs.append((rel, line0, 'ERROR', '用 flowchart 代替 graph'))
        if re.match(r'^flowchart\s+TD\b', first):
            errs.append((rel, line0, 'ERROR', '方向写 TB（不用 TD）'))
        if rel.startswith('tech-doc/'):
            continue
        for k, l in enumerate(body.split('\n')):
            cm = re.match(r'\s*classDef\s+(\w+)\s+(.+?);?\s*$', l)
            if cm:
                name, val = cm.groups()
                if PALETTE.get(name) != val:
                    errs.append((rel, line0 + 1 + k, 'ERROR', f'classDef {name} 不在规范色板（docs/diagram-style.md §2）'))
    return errs


def main(argv):
    strict = '--strict' in argv
    files = md_files([a for a in argv if not a.startswith('--')])
    skill = Path(os.environ.get('TECHDOC_SKILL', Path.home() / '.claude/skills/tech-doc'))
    checker = skill / 'scripts/check_mermaid.py'
    issues = []
    for p in files:
        issues += own_checks(p)
    if checker.exists():
        r = subprocess.run([sys.executable, '-I', str(checker), *[str(f) for f in files]], capture_output=True, text=True, cwd=ROOT)
        for line in r.stdout.splitlines() + r.stderr.splitlines():
            m = re.match(r'^(.*?):(\d+): (ERROR|WARN): (.*)$', line)
            if not m:
                continue
            path, ln, lvl, msg = m.groups()
            rel = Path(path).resolve().relative_to(ROOT).as_posix() if os.path.isabs(path) else path
            if not rel.startswith('tech-doc/') and any(re.search(x, msg) for x in IGNORE_KB):
                continue
            if rel.startswith('tech-doc/') and re.search(r"no `%% level|step table", msg):
                continue
            issues.append((rel, int(ln), lvl, msg))
    else:
        print(f'note: 未找到 tech-doc skill（{checker}），只做仓库自有检查')
    for rel, ln, lvl, msg in sorted(issues):
        print(f'{rel}:{ln}: {lvl}: {msg}')
    e = sum(1 for i in issues if i[2] == 'ERROR'); w = len(issues) - e
    print(f'{len(files)} file(s), {e} error(s), {w} warning(s)')
    return 1 if e or (strict and w) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
