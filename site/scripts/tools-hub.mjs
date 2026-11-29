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

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const md = (s) => String(s ?? '').replace(/([\\`*_[\]<>|])/g, '\\$1');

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

/** @param {{SITE:string, GEN:string, writeDoc:Function, meta:Record<string,any>, warn:string[]}} ctx */
export function buildToolsHub({ SITE, GEN, writeDoc, meta, warn }) {
  const data = loadTools(SITE);
  if (!data) return null;
  const { schema, tools } = data;
  const L = (k, v) => schema[k]?.[v] ?? v;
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
    tools: tools.map((t) => ({ id: t.id, name: t.name, vendor: t.vendor, category: t.category, group: t.group, type: t.type,
      platforms: t.platforms, protocols: t.protocols, use_cases: t.use_cases, price: t.price, version: t.version,
      lifecycle: t.lifecycle || 'active', status: t.verify_status, desc: t.desc, url: url(t), placeholder: !!t.placeholder })),
  }));

  // ── 索引页 ──
  const statLine = `${stats.total} 个条目：软件 ${stats.category.sw} · 硬件 ${stats.category.hw}；` +
    Object.entries(stats.type).filter(([, n]) => n).map(([k, n]) => `${L('type', k)} ${n}`).join(' · ');
  writeDoc('tools-hub/index', {
    title: 'USB 开发工具库', slug: 'tools-hub', topic: 'hub', tableOfContents: false, wide: true,
    description: `USB / Type-C / PD / BLE 软硬件开发工具索引：${statLine}。每条都链接官方页面，并记录核对日期与版本。`,
  }, `import ToolsHub from '../../../components/ToolsHub.astro';

收录 USB 开发、调试、测试用得上的软硬件工具：官方工具、开源项目、商用仪器和自研工具都在这里，按用途、协议、平台和价格筛选。每条都**链接官方页面**，记录核对当天能确认的版本和日期；确认不了的标「待核实」，不靠猜。

<ToolsHub />

## 收录规则

- **只链官方**：描述是本站自写的一两句摘要，参数、价格、下载一律以官方页面为准，不转载厂商文案与图片。
- **可核对**：\`verified\` 是最近一次核对日期（链接能打开、版本号与官方一致）。官网打不开、需要登录或版本号查不到的，标「待核实」并写明原因。
- **与知识库互链**：每个工具都列出相关文章，比如[工具与分析仪](/70-枝干-调试测试与安全/工具与分析仪/)里的原理、选型和实战案例。
- **路线图**：工具库是[平台路线图](/docs/platform-roadmap/)阶段 2 的一部分，后续会补对比矩阵和知识库页的「相关工具」卡片。
- **欢迎补充**：想推荐工具或登记自研工具，按[提交模板](/tools-hub/submit/)填一份 YAML，跑过 \`bash tools/validate.sh\` 就能合入。
`, 'mdx');

  // ── 详情页 ──
  const byGroup = {};
  for (const t of tools) (byGroup[t.group] ||= []).push(t);
  for (const t of tools) {
    const rel = relLinks(t);
    const links = [[`官方页面`, t.official_url], t.repo_url && t.repo_url !== t.official_url ? ['源码仓库', t.repo_url] : null, t.site_page ? ['站内介绍', t.site_page] : null].filter(Boolean);
    const peers = (byGroup[t.group] || []).filter((x) => x.id !== t.id && !x.placeholder).slice(0, 8);
    const ok = t.verify_status === 'ok';
    let body = '';
    if (t.placeholder) body += `:::note[预留位]\n这是给自研工具预留的位置，内容待补充。登记方法见[提交模板](/tools-hub/submit/)。\n:::\n\n`;
    if ((t.lifecycle || 'active') !== 'active') body += `:::caution[${L('lifecycle', t.lifecycle)}]\n${md(t.note || '该工具已不在积极维护，选型前请到官方页面确认现状。')}\n:::\n\n`;
    body += `<div class="th-badges"><span class="th-b th-t-${t.type}">${esc(L('type', t.type))}</span><span class="th-b">${esc(L('category', t.category))}</span>` +
      `<span class="th-b">${esc(L('group', t.group))}</span><span class="th-b ${ok ? 'th-ok' : 'th-tbv'}">${ok ? '✓ 已核对' : '⚠ 待核实'} · ${esc(t.verified)}</span></div>\n\n`;
    body += `${md(t.desc)}\n\n`;
    body += `<p class="th-links">${links.map(([l, u], i) => `<a class="th-btn${i === 0 ? ' primary' : ''}" href="${esc(u)}"${u.startsWith('http') ? ' rel="noopener" target="_blank"' : ''}>${l} ↗</a>`).join('')}</p>\n\n`;
    body += `## 基本信息\n\n| 项目 | 内容 |\n|---|---|\n` +
      `| 厂商 / 维护者 | ${md(t.vendor)} |\n| 平台 | ${t.platforms.map((p) => L('platforms', p)).join('、')} |\n| 许可 | ${md(t.license)} |\n` +
      `| 价格档 | ${L('price', t.price)} |\n| 最新版本 | ${md(t.version)}${t.version_date ? `（${t.version_date}）` : ''} |\n` +
      `| 状态 | ${L('lifecycle', t.lifecycle || 'active')} |\n| 核对 | ${t.verified} · ${ok ? '已核对官方页面' : '待核实'} |\n\n`;
    body += `## 覆盖协议与用途\n\n<div class="th-chips">${t.protocols.map((p) => `<span class="th-chip">${esc(L('protocols', p))}</span>`).join('')}</div>\n\n` +
      `<div class="th-chips th-uc">${t.use_cases.map((u) => `<span class="th-chip">${esc(L('use_cases', u))}</span>`).join('')}</div>\n\n`;
    body += `## 优点与局限\n\n<div class="th-pc"><div><p class="th-pc-h">优点</p>\n\n${t.pros.map((p) => `- ${md(p)}`).join('\n')}\n\n</div><div><p class="th-pc-h">局限</p>\n\n${t.cons.map((p) => `- ${md(p)}`).join('\n')}\n\n</div></div>\n\n`;
    if (t.note && (t.lifecycle || 'active') === 'active') body += `:::note[备注]\n${md(t.note)}\n:::\n\n`;
    if (rel.length) body += `## 知识库相关文章\n\n${rel.map((r) => `- [${md(r.title)}](${r.href})`).join('\n')}\n\n`;
    if (!ok) body += `## 待核实\n\n${(t.verify_notes || []).map((n) => `- ${md(n)}`).join('\n')}\n\n发现信息过时？按[提交模板](/tools-hub/submit/)提一个修正即可。\n\n`;
    if (peers.length) body += `## 同类工具\n\n<div class="th-peers">${peers.map((p) => `<a href="${url(p)}"><b>${esc(p.name)}</b><span>${esc(L('type', p.type))} · ${esc(p.vendor)}</span></a>`).join('')}</div>\n`;
    writeDoc(`tools-hub/${t.id}`, {
      title: t.name, slug: `tools-hub/${t.id}`, topic: 'hub', description: t.desc,
      tbv: ok ? undefined : 1, docType: '工具',
    }, body);
  }

  // ── 提交模板页 ──
  const example = {
    tools: [{ id: 'my-usb-tool', name: '工具名称', vendor: '作者或公司', category: 'sw', group: 'self', type: 'self-developed',
      platforms: ['windows'], license: 'MIT', price: 'free', protocols: ['usb2', 'hid'], use_cases: ['host-dev'],
      official_url: 'https://example.com/my-usb-tool', repo_url: 'https://github.com/owner/my-usb-tool', version: 'v1.0.0', version_date: '2026-11-29',
      lifecycle: 'active', verified: '2026-11-29', verify_status: 'ok', desc: '一两句话说明它解决什么问题、适合谁用（自己写，不要复制官网文案）。',
      pros: ['最突出的一两个优点'], cons: ['已知限制'], related: ['70-枝干-调试测试与安全/工具与分析仪/06-软件抓包工具实操.md'] }],
  };
  const enumRow = (k) => `| \`${k}\` | ${Object.entries(schema[k]).map(([v, l]) => `\`${v}\` ${l}`).join('；')} |`;
  const self = tools.filter((t) => t.type === 'self-developed');
  writeDoc('tools-hub/submit', {
    title: '提交工具 / 登记自研工具', slug: 'tools-hub/submit', topic: 'hub',
    description: '向 USBTree 工具库推荐工具或登记自研工具：YAML 模板、字段说明、核对清单与合入流程。',
  }, `工具库的数据都在仓库 [\`site/src/data/tools/\`](https://github.com/tangjianfang/USBTree/tree/main/site/src/data/tools) 里，一个工具就是一段 YAML。推荐工具、修正过时信息、登记自研工具，都是改这几个文件。

## 合入流程

1. 选好分组文件：软件放 \`sw-*.yaml\`，硬件放 \`hw-*.yaml\`，合规工具放 \`compliance.yaml\`，自研工具放 \`self-developed.yaml\`。
2. 复制下面的模板，按字段说明填好。
3. 打开官方页面逐项核对：链接能打开、版本号和发布日期与官网一致，然后把 \`verified\` 写成当天日期。
4. 运行 \`bash tools/validate.sh\`（第 12 项会检查工具库数据），通过后提 PR。

## YAML 模板

\`\`\`yaml
${YAML.stringify(example, { lineWidth: 0 }).trim()}
\`\`\`

## 字段与取值

| 字段 | 取值 |
|---|---|
${['category', 'type', 'group', 'platforms', 'price', 'protocols', 'use_cases', 'lifecycle'].map(enumRow).join('\n')}

必填字段是 \`id name vendor category group type platforms license price protocols use_cases official_url version verified verify_status desc pros cons\`。完整说明见 [\`_schema.yaml\`](https://github.com/tangjianfang/USBTree/blob/main/site/src/data/tools/_schema.yaml)。

## 核对清单

- [ ] \`official_url\` 是厂商、标准组织或项目的官方页面（https），不是转载或网店页面
- [ ] \`version\` 与 \`version_date\` 来自官方发布页；查不到就写「待核实」，\`verify_status\` 设为 \`待核实\`，并在 \`verify_notes\` 写明原因
- [ ] \`desc\` 是自己写的一两句话（10–160 字），不复制厂商文案，不放厂商图片
- [ ] \`related\` 只列真实存在的知识库文章（仓库相对路径）
- [ ] 价格只写档位，具体报价以官方为准

## 自研工具

自研工具和其他工具一样要求能公开访问、信息可核对。目前登记了 ${self.filter((t) => !t.placeholder).length} 个，另有 ${self.filter((t) => t.placeholder).length} 个预留位：

${self.map((t) => `- [${md(t.name)}](${url(t)})：${md(t.desc)}`).join('\n')}

还没公开的仓库先不要登记，公开后再补进来。
`);

  // ── 侧栏 ──
  const sidebar = [
    { label: '工具库总览', link: '/tools-hub/' },
    { label: '提交工具 / 自研登记', link: '/tools-hub/submit/' },
    ...Object.keys(schema.group).filter((g) => byGroup[g]).map((g) => ({
      label: `${schema.group[g]}（${byGroup[g].length}）`, collapsed: true,
      items: byGroup[g].map((t) => ({ label: t.name, link: url(t) })),
    })),
  ];
  return { stats, sidebar };
}
