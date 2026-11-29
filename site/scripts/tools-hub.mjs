/**
 * tools-hub.mjs — USBTree 工具库（/tools-hub/）页面生成，由 prepare.mjs 调用。
 *
 *   输入：site/src/data/tools/*.yaml（条目）与 _schema.yaml（枚举与中文标签）
 *   输出：src/content/docs/tools-hub/index.mdx（可筛选索引，渲染 ToolsHub.astro）、
 *         tools-hub/<id>.md（详情页）、tools-hub/submit.md（提交/自研模板）、
 *         src/generated/tools-hub.json（索引组件数据）；返回侧栏条目与统计。
 * 数据校验在 tools/check_tools.py（validate.sh 第 12 项）；这里只做渲染与站内链接解析。
 */
import fs from 'node:fs';
import path from 'node:path';
import YAML from 'yaml';
import { LABEL_EN } from './tools-labels-en.mjs';

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const md = (s) => String(s ?? '').replace(/([\\`*_[\]<>|])/g, '\\$1');

export function loadEnOverlay(SITE) {
  const p = path.join(SITE, 'src/data/tools/_en.yaml');
  if (!fs.existsSync(p)) return {};
  return YAML.parse(fs.readFileSync(p, 'utf8')) || {};
}

export function loadTools(SITE) {
  const dir = path.join(SITE, 'src/data/tools');
  if (!fs.existsSync(dir)) return null;
  const schema = YAML.parse(fs.readFileSync(path.join(dir, '_schema.yaml'), 'utf8'));
  const tools = [];
  for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.yaml') && !f.startsWith('_')).sort()) {
    for (const t of YAML.parse(fs.readFileSync(path.join(dir, f), 'utf8')).tools || []) tools.push({ ...t, file: f });
  }
  const groupOrder = Object.keys(schema.group);
  const typeOrder = Object.keys(schema.type);
  tools.sort((a, b) => groupOrder.indexOf(a.group) - groupOrder.indexOf(b.group) || (a.placeholder ? 1 : 0) - (b.placeholder ? 1 : 0) || typeOrder.indexOf(a.type) - typeOrder.indexOf(b.type) || a.name.localeCompare(b.name, 'zh'));
  return { schema, tools };
}

/** @param {{SITE:string, GEN:string, writeDoc:Function, meta:Record<string,any>, warn:string[], lang?:string}} ctx */
export function buildToolsHub({ SITE, GEN, writeDoc, meta, warn, lang = 'zh' }) {
  const data = loadTools(SITE);
  if (!data) return null;
  const { schema, tools } = data;
  const en = lang === 'en';
  const overlay = loadEnOverlay(SITE);
  const tt = (zh, enText) => (en ? enText : zh);
  const pick = (t, key) => {
    const alt = overlay[t.id];
    if (en && alt && alt[key] != null && alt[key] !== '') return alt[key];
    return t[key];
  };
  const token = (s) => {
    if (!en || typeof s !== 'string') return s;
    if (s === '待核实') return 'to be verified';
    if (s === '待补充') return 'to be filled in';
    return s;
  };
  const L = (k, v) => (en ? LABEL_EN[k]?.[v] : undefined) ?? schema[k]?.[v] ?? v;
  const url = (t) => `/tools-hub/${t.id}/`;
  const relLinks = (t) => (t.related || []).map((r) => {
    if (!meta[r]) { warn.push(`tools-hub: ${t.id} 的 related 页面不存在 ${r}`); return null; }
    return { title: meta[r].title, href: meta[r].url };
  }).filter(Boolean);

  // ── 统计 ──
  const count = (k) => Object.fromEntries(Object.keys(schema[k]).map((v) => [v, tools.filter((t) => (Array.isArray(t[k]) ? t[k].includes(v) : t[k] === v)).length]));
  const stats = { total: tools.length, category: count('category'), type: count('type'), group: count('group'),
    pending: tools.filter((t) => t.verify_status !== 'ok').length, verified: tools.reduce((m, t) => (t.verified > m ? t.verified : m), '') };

  // ── 索引组件数据 ──
  const facets = Object.fromEntries(['category', 'type', 'group', 'platforms', 'protocols', 'use_cases', 'price'].map((k) =>
    [k, Object.entries(schema[k]).map(([v, label]) => ({ v, label, n: count(k)[v] })).filter((x) => x.n > 0)]));
  fs.writeFileSync(path.join(GEN, 'tools-hub.json'), JSON.stringify({
    stats, facets, labels: schema,
    tools: tools.map((t) => ({ id: t.id, name: t.name, nameEn: pick(t, 'name'), vendor: t.vendor, vendorEn: pick(t, 'vendor'),
      category: t.category, group: t.group, type: t.type,
      platforms: t.platforms, protocols: t.protocols, use_cases: t.use_cases, price: t.price, version: t.version, versionEn: token(pick(t, 'version')),
      lifecycle: t.lifecycle || 'active', status: t.verify_status, desc: t.desc, descEn: pick(t, 'desc'), url: url(t), placeholder: !!t.placeholder })),
  }));

  // ── 索引页 ──
  const statLine = en
    ? `${stats.total} entries: software ${stats.category.sw} · hardware ${stats.category.hw}; ` +
      Object.entries(stats.type).filter(([, n]) => n).map(([k, n]) => `${L('type', k)} ${n}`).join(' · ')
    : `${stats.total} 个条目：软件 ${stats.category.sw} · 硬件 ${stats.category.hw}；` +
      Object.entries(stats.type).filter(([, n]) => n).map(([k, n]) => `${L('type', k)} ${n}`).join(' · ');
  writeDoc('tools-hub/index', {
    title: tt('USB 开发工具库', 'USB development tools'), slug: 'tools-hub', topic: 'hub', tableOfContents: false, wide: true,
    description: en
      ? `Index of USB / Type-C / PD / BLE hardware and software tools: ${statLine}. Each entry links to the official page and records the version and the date it was checked.`
      : `USB / Type-C / PD / BLE 软硬件开发工具索引：${statLine}。每条都链接官方页面，并记录核对日期与版本。`,
  }, `import ToolsHub from '../../../components/ToolsHub.astro';

${en
    ? `Software and hardware used to develop, debug, and test USB: official tools, open-source projects, commercial instruments, and in-house tools, filtered by job, protocol, platform, and price. Every entry **links to the official page** and records the version and date that could be confirmed that day. Anything that could not be confirmed is marked “to be verified”.`
    : `收录 USB 开发、调试、测试用得上的软硬件工具：官方工具、开源项目、商用仪器和自研工具都在这里，按用途、协议、平台和价格筛选。每条都**链接官方页面**，记录核对当天能确认的版本和日期；确认不了的标「待核实」，不靠猜。`}

<ToolsHub />

## ${tt('收录规则', 'What is included')}

${en ? `- **Official pages only.** The description is a one- or two-sentence summary written for this site. Parameters, price, and downloads follow the official page. Vendor copy and images are not republished.
- **Checkable.** \`verified\` is the last date the link opened and the version matched the official page. If the site is down, requires a login, or the version cannot be found, the entry is marked “to be verified” and the reason is written down.
- **Linked to the knowledge tree.** Each tool lists related articles, such as the principles, selection notes, and case studies in [tools and analyzers](/70-枝干-调试测试与安全/工具与分析仪/).
- **Roadmap.** The catalog is part of stage 2 of the [platform roadmap](/docs/platform-roadmap/). Comparison matrices and “related tools” cards on knowledge pages come later.
- **Additions welcome.** To recommend a tool or register an in-house one, fill in the [submission template](/tools-hub/submit/) and run \`bash tools/validate.sh\`.`
    : `- **只链官方**：描述是本站自写的一两句摘要，参数、价格、下载一律以官方页面为准，不转载厂商文案与图片。
- **可核对**：\`verified\` 是最近一次核对日期（链接能打开、版本号与官方一致）。官网打不开、需要登录或版本号查不到的，标「待核实」并写明原因。
- **与知识库互链**：每个工具都列出相关文章，比如[工具与分析仪](/70-枝干-调试测试与安全/工具与分析仪/)里的原理、选型和实战案例。
- **路线图**：工具库是[平台路线图](/docs/platform-roadmap/)阶段 2 的一部分，后续会补对比矩阵和知识库页的「相关工具」卡片。
- **欢迎补充**：想推荐工具或登记自研工具，按[提交模板](/tools-hub/submit/)填一份 YAML，跑过 \`bash tools/validate.sh\` 就能合入。`}
`, 'mdx');

  // ── 详情页 ──
  const byGroup = {};
  for (const t of tools) (byGroup[t.group] ||= []).push(t);
  for (const t of tools) {
    const rel = relLinks(t);
    const links = [[tt('官方页面', 'Official page'), t.official_url], t.repo_url && t.repo_url !== t.official_url ? [tt('源码仓库', 'Source repository'), t.repo_url] : null, t.site_page ? [tt('站内介绍', 'On this site'), t.site_page] : null].filter(Boolean);
    const peers = (byGroup[t.group] || []).filter((x) => x.id !== t.id && !x.placeholder).slice(0, 8);
    const ok = t.verify_status === 'ok';
    let body = '';
    if (t.placeholder) body += en
      ? `:::note[Reserved]\nThis slot is reserved for an in-house tool. See the [submission template](/tools-hub/submit/).\n:::\n\n`
      : `:::note[预留位]\n这是给自研工具预留的位置，内容待补充。登记方法见[提交模板](/tools-hub/submit/)。\n:::\n\n`;
    if ((t.lifecycle || 'active') !== 'active') body += `:::caution[${L('lifecycle', t.lifecycle)}]\n${md(pick(t, 'note') || tt('该工具已不在积极维护，选型前请到官方页面确认现状。', 'This tool is no longer actively maintained. Check the official page before choosing it.'))}\n:::\n\n`;
    body += `<div class="th-badges"><span class="th-b th-t-${t.type}">${esc(L('type', t.type))}</span><span class="th-b">${esc(L('category', t.category))}</span>` +
      `<span class="th-b">${esc(L('group', t.group))}</span><span class="th-b ${ok ? 'th-ok' : 'th-tbv'}">${ok ? tt('✓ 已核对', '✓ Verified') : tt('⚠ 待核实', '⚠ To be verified')} · ${esc(t.verified)}</span></div>\n\n`;
    body += `${md(pick(t, 'desc'))}\n\n`;
    body += `<p class="th-links">${links.map(([l, u], i) => `<a class="th-btn${i === 0 ? ' primary' : ''}" href="${esc(u)}"${u.startsWith('http') ? ' rel="noopener" target="_blank"' : ''}>${l} ↗</a>`).join('')}</p>\n\n`;
    const platJoin = en ? ', ' : '、';
    body += `## ${tt('基本信息', 'Facts')}\n\n| ${tt('项目', 'Item')} | ${tt('内容', 'Value')} |\n|---|---|\n` +
      `| ${tt('厂商 / 维护者', 'Vendor / maintainer')} | ${md(pick(t, 'vendor'))} |\n| ${tt('平台', 'Platforms')} | ${t.platforms.map((p) => L('platforms', p)).join(platJoin)} |\n| ${tt('许可', 'License')} | ${md(token(pick(t, 'license')))} |\n` +
      `| ${tt('价格档', 'Price band')} | ${L('price', t.price)} |\n| ${tt('最新版本', 'Latest version')} | ${md(token(pick(t, 'version')))}${t.version_date ? ` (${t.version_date})` : ''} |\n` +
      `| ${tt('状态', 'Status')} | ${L('lifecycle', t.lifecycle || 'active')} |\n| ${tt('核对', 'Checked')} | ${t.verified} · ${ok ? tt('已核对官方页面', 'Official page checked') : tt('待核实', 'To be verified')} |\n\n`;
    body += `## ${tt('覆盖协议与用途', 'Protocols and jobs')}\n\n<div class="th-chips">${t.protocols.map((p) => `<span class="th-chip">${esc(L('protocols', p))}</span>`).join('')}</div>\n\n` +
      `<div class="th-chips th-uc">${t.use_cases.map((u) => `<span class="th-chip">${esc(L('use_cases', u))}</span>`).join('')}</div>\n\n`;
    const pros = pick(t, 'pros'); const cons = pick(t, 'cons');
    body += `## ${tt('优点与局限', 'Strengths and limits')}\n\n<div class="th-pc"><div><p class="th-pc-h">${tt('优点', 'Strengths')}</p>\n\n${pros.map((p) => `- ${md(p)}`).join('\n')}\n\n</div><div><p class="th-pc-h">${tt('局限', 'Limits')}</p>\n\n${cons.map((p) => `- ${md(p)}`).join('\n')}\n\n</div></div>\n\n`;
    if (t.note && (t.lifecycle || 'active') === 'active') body += `:::note[${tt('备注', 'Note')}]\n${md(pick(t, 'note'))}\n:::\n\n`;
    if (rel.length) body += `## ${tt('知识库相关文章', 'Related articles')}\n\n${rel.map((r) => `- [${md(r.title)}](${r.href})`).join('\n')}\n\n`;
    if (!ok) body += `## ${tt('待核实', 'To be verified')}\n\n${(pick(t, 'verify_notes') || []).map((n) => `- ${md(n)}`).join('\n')}\n\n${tt('发现信息过时？按[提交模板](/tools-hub/submit/)提一个修正即可。', 'If this is out of date, send a correction with the [submission template](/tools-hub/submit/).')}\n\n`;
    if (peers.length) body += `## ${tt('同类工具', 'Similar tools')}\n\n<div class="th-peers">${peers.map((p) => `<a href="${url(p)}"><b>${esc(pick(p, 'name'))}</b><span>${esc(L('type', p.type))} · ${esc(pick(p, 'vendor'))}</span></a>`).join('')}</div>\n`;
    writeDoc(`tools-hub/${t.id}`, {
      title: pick(t, 'name'), slug: `tools-hub/${t.id}`, topic: 'hub', description: pick(t, 'desc'),
      tbv: ok ? undefined : 1, docType: tt('工具', 'Tool'),
    }, body);
  }

  // ── 提交模板页 ──
  const example = en ? {
    tools: [{ id: 'my-usb-tool', name: 'Tool name', vendor: 'Author or company', category: 'sw', group: 'self', type: 'self-developed',
      platforms: ['windows'], license: 'MIT', price: 'free', protocols: ['usb2', 'hid'], use_cases: ['host-dev'],
      official_url: 'https://example.com/my-usb-tool', repo_url: 'https://github.com/owner/my-usb-tool', version: 'v1.0.0', version_date: '2026-11-29',
      lifecycle: 'active', verified: '2026-11-29', verify_status: 'ok', desc: 'One or two sentences on the problem it solves and who it is for. Write it yourself; do not copy the vendor page.',
      pros: ['The one or two strengths that matter'], cons: ['A known limit'], related: ['70-枝干-调试测试与安全/工具与分析仪/06-软件抓包工具实操.md'] }],
  } : {
    tools: [{ id: 'my-usb-tool', name: '工具名称', vendor: '作者或公司', category: 'sw', group: 'self', type: 'self-developed',
      platforms: ['windows'], license: 'MIT', price: 'free', protocols: ['usb2', 'hid'], use_cases: ['host-dev'],
      official_url: 'https://example.com/my-usb-tool', repo_url: 'https://github.com/owner/my-usb-tool', version: 'v1.0.0', version_date: '2026-11-29',
      lifecycle: 'active', verified: '2026-11-29', verify_status: 'ok', desc: '一两句话说明它解决什么问题、适合谁用（自己写，不要复制官网文案）。',
      pros: ['最突出的一两个优点'], cons: ['已知限制'], related: ['70-枝干-调试测试与安全/工具与分析仪/06-软件抓包工具实操.md'] }],
  };
  const enumJoin = en ? '; ' : '；';
  const enumRow = (k) => `| \`${k}\` | ${Object.entries(schema[k]).map(([v]) => `\`${v}\` ${L(k, v)}`).join(enumJoin)} |`;
  const self = tools.filter((t) => t.type === 'self-developed');
  const nLive = self.filter((t) => !t.placeholder).length;
  const nHold = self.filter((t) => t.placeholder).length;
  writeDoc('tools-hub/submit', {
    title: tt('提交工具 / 登记自研工具', 'Submit a tool / register an in-house tool'), slug: 'tools-hub/submit', topic: 'hub',
    description: tt(
      '向 USBTree 工具库推荐工具或登记自研工具：YAML 模板、字段说明、核对清单与合入流程。',
      'Recommend a tool or register an in-house tool: YAML template, fields, checklist, and how it is merged.',
    ),
  }, `${en
    ? `Tool-catalog data lives in [\`site/src/data/tools/\`](https://github.com/tangjianfang/USBTree/tree/main/site/src/data/tools). One tool is one YAML block. Recommending a tool, correcting stale facts, and registering an in-house tool are all edits to those files.`
    : `工具库的数据都在仓库 [\`site/src/data/tools/\`](https://github.com/tangjianfang/USBTree/tree/main/site/src/data/tools) 里，一个工具就是一段 YAML。推荐工具、修正过时信息、登记自研工具，都是改这几个文件。`}

## ${tt('合入流程', 'How to merge')}

${en ? `1. Pick the file: software in \`sw-*.yaml\`, hardware in \`hw-*.yaml\`, compliance tools in \`compliance.yaml\`, in-house tools in \`self-developed.yaml\`.
2. Copy the template below and fill in the fields.
3. Check the official page item by item: the link opens, and the version and release date match. Set \`verified\` to that day.
4. Run \`bash tools/validate.sh\` (the tools check validates this data), then open a PR.`
    : `1. 选好分组文件：软件放 \`sw-*.yaml\`，硬件放 \`hw-*.yaml\`，合规工具放 \`compliance.yaml\`，自研工具放 \`self-developed.yaml\`。
2. 复制下面的模板，按字段说明填好。
3. 打开官方页面逐项核对：链接能打开、版本号和发布日期与官网一致，然后把 \`verified\` 写成当天日期。
4. 运行 \`bash tools/validate.sh\`（第 12 项会检查工具库数据），通过后提 PR。`}

## ${tt('YAML 模板', 'YAML template')}

\`\`\`yaml
${YAML.stringify(example, { lineWidth: 0 }).trim()}
\`\`\`

## ${tt('字段与取值', 'Fields and values')}

| ${tt('字段', 'Field')} | ${tt('取值', 'Values')} |
|---|---|
${['category', 'type', 'group', 'platforms', 'price', 'protocols', 'use_cases', 'lifecycle'].map(enumRow).join('\n')}

${en
    ? `Required fields: \`id name vendor category group type platforms license price protocols use_cases official_url version verified verify_status desc pros cons\`. The full notes are in [\`_schema.yaml\`](https://github.com/tangjianfang/USBTree/blob/main/site/src/data/tools/_schema.yaml).`
    : `必填字段是 \`id name vendor category group type platforms license price protocols use_cases official_url version verified verify_status desc pros cons\`。完整说明见 [\`_schema.yaml\`](https://github.com/tangjianfang/USBTree/blob/main/site/src/data/tools/_schema.yaml)。`}

## ${tt('核对清单', 'Checklist')}

${en ? `- [ ] \`official_url\` is the vendor, standards body, or project page (https), not a reprint or a store page
- [ ] \`version\` and \`version_date\` come from the official release page. If they cannot be found, write “to be verified”, set \`verify_status\` to the unverified status, and explain why in \`verify_notes\`
- [ ] \`desc\` is one or two sentences you wrote (10–160 characters), not vendor copy, and there are no vendor images
- [ ] \`related\` lists only knowledge-tree articles that exist (paths relative to the repo)
- [ ] Price is only a band. The quote is whatever the official page says`
    : `- [ ] \`official_url\` 是厂商、标准组织或项目的官方页面（https），不是转载或网店页面
- [ ] \`version\` 与 \`version_date\` 来自官方发布页；查不到就写「待核实」，\`verify_status\` 设为 \`待核实\`，并在 \`verify_notes\` 写明原因
- [ ] \`desc\` 是自己写的一两句话（10–160 字），不复制厂商文案，不放厂商图片
- [ ] \`related\` 只列真实存在的知识库文章（仓库相对路径）
- [ ] 价格只写档位，具体报价以官方为准`}

## ${tt('自研工具', 'In-house tools')}

${en
    ? `In-house tools have the same rules: the project must be publicly reachable and the facts checkable. ${nLive} are registered, and ${nHold} slots are reserved:`
    : `自研工具和其他工具一样要求能公开访问、信息可核对。目前登记了 ${nLive} 个，另有 ${nHold} 个预留位：`}

${self.map((t) => `- [${md(pick(t, 'name'))}](${url(t)})${en ? ': ' : '：'}${md(pick(t, 'desc'))}`).join('\n')}

${en ? `Do not register a repository that is not public yet. Add it after it is public.` : `还没公开的仓库先不要登记，公开后再补进来。`}
`);

  // ── 侧栏 ──
  const sidebar = [
    { label: tt('工具库总览', 'Tools overview'), link: '/tools-hub/' },
    { label: tt('提交工具 / 自研登记', 'Submit a tool'), link: '/tools-hub/submit/' },
    ...Object.keys(schema.group).filter((g) => byGroup[g]).map((g) => ({
      label: en ? `${L('group', g)} (${byGroup[g].length})` : `${schema.group[g]}（${byGroup[g].length}）`, collapsed: true,
      items: byGroup[g].map((t) => ({ label: pick(t, 'name'), link: url(t) })),
    })),
  ];
  return { stats, sidebar };
}
