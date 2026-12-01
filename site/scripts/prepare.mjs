#!/usr/bin/env node
/**
 * prepare.mjs — 把 USBTree 仓库正文转换成 Starlight 内容（构建期生成，不入库）。
 *
 *   输入：仓库根的 10–90 知识树、00-知识树总图、tech-doc/*.md、skills/、docs/、graph/*.yaml、
 *         tools/spec_fetch.sh（规范官方直链）、site/content/（手写的首页/路线/实验室页）、site/data/*.yaml
 *   输出：site/src/content/docs/**（.md/.mdx）与 site/src/generated/*.json（侧栏 topics、图谱、统计）
 *
 * 做的事：保持旧站 URL（/10-树干-USB核心/07-描述符详解/）；去掉与页头重复的 H1 和「🌳 知识树位置」块；
 * 把 ⚠️/💡/📌 引用块变成提示框；标出「待核实」；改写仓库相对链接到站内页面 / 官方规范直链 / GitHub；
 * 给每页算难度、阅读时长、最近更新时间、前置阅读、规范出处、相关实验室；生成目录落地页、学习路线、
 * 速查卡（按章节原样摘取）、规范索引与知识图谱数据。
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import YAML from 'yaml';
import { buildToolsHub } from './tools-hub.mjs';
import { writeBuildInfo } from './build-info.mjs';
import { DIR_LABEL_EN, TOPIC_EN, LEVEL_EN, VIDEO_GROUP_EN, VIDEO_EN, PATH_EN, LAB_EN, NAV_EN, SHEET_EN } from './i18n-copy.mjs';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(SITE, '..');
const OUT = path.join(SITE, 'src/content/docs');
const GEN = path.join(SITE, 'src/generated');
const AUTHORED = path.join(SITE, 'content');
const GH = 'https://github.com/tangjianfang/USBTree';
const posix = (p) => p.split(path.sep).join('/');
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const exists = (rel) => fs.existsSync(path.join(ROOT, rel));
const warn = [];
let LANG = 'zh';
const EN_DIR = path.join(ROOT, 'i18n/en');
function readLocale(rel) {
  if (LANG === 'en') {
    const p = path.join(EN_DIR, rel);
    if (fs.existsSync(p)) return fs.readFileSync(p, 'utf8');
  }
  return read(rel);
}
function prefixHref(url) {
  if (LANG !== 'en' || typeof url !== 'string' || !url.startsWith('/') || url.startsWith('//')) return url;
  const hashAt = url.indexOf('#');
  const pathOnly = hashAt >= 0 ? url.slice(0, hashAt) : url;
  const hash = hashAt >= 0 ? url.slice(hashAt) : '';
  if (pathOnly === '/en' || pathOnly.startsWith('/en/')) return url;
  if (/^\/(audio|assets|_astro|data|img)(\/|$)/.test(pathOnly)) return url;
  if (/\.(mp4|webm|mp3|wav|png|jpe?g|svg|gif|webp|vtt|srt|lrc|pdf|zip|ya?ml|json|txt|mmd|md|html|pcapng?)$/i.test(pathOnly)) return url;
  return (pathOnly === '/' ? '/en/' : '/en' + pathOnly) + hash;
}
const tr = (zh, en) => (LANG === 'en' ? en : zh);

const labsCfg = YAML.parse(fs.readFileSync(path.join(SITE, 'data/labs.yaml'), 'utf8'));
const pathsCfg = YAML.parse(fs.readFileSync(path.join(SITE, 'data/paths.yaml'), 'utf8'));
const sheetsCfg = YAML.parse(fs.readFileSync(path.join(SITE, 'data/cheatsheets.yaml'), 'utf8'));
// 代码视频：清单在 videos/videos.yaml，渲染产物（mp4/png/vtt/manifest.json）在 site/public/videos/（入库）
const VIDEO_PUB = path.join(SITE, 'public/videos');
const videosDoc = exists('videos/videos.yaml') ? YAML.parse(read('videos/videos.yaml')) : {};
const videosCfg = videosDoc.videos || [];
const videoGroupsCfg = videosDoc.groups || [];
const videoManifest = fs.existsSync(path.join(VIDEO_PUB, 'manifest.json')) ? JSON.parse(fs.readFileSync(path.join(VIDEO_PUB, 'manifest.json'), 'utf8')) : {};
const VIDEOS = videosCfg.filter((v) => {
  const ok = fs.existsSync(path.join(VIDEO_PUB, `${v.id}.mp4`));
  if (!ok) console.warn(`prepare: 视频 ${v.id} 尚未渲染（videos/render.sh ${v.id}），跳过`);
  return ok;
}).map((v) => ({ ...v, duration: videoManifest[v.id]?.duration || 0, bytes: videoManifest[v.id]?.mp4_bytes || 0 }));
const mmss = (sec) => `${Math.floor(sec / 60)}:${String(Math.round(sec % 60)).padStart(2, '0')}`;
const LABSRC = (p) => `${labsCfg.repo}/blob/${labsCfg.commit}/${encodeURI(p)}`;
const LABTREE = (p) => `${labsCfg.repo}/tree/${labsCfg.commit}/${encodeURI(p)}`;

// ───────────────────────────── 规范直链（tools/spec_fetch.sh 清单） ─────────────────────────────
const SPECS = {}; const SPEC_LIST = [];
for (const m of read('tools/spec_fetch.sh').matchAll(/"(MANUAL:)?([^"|]+\.(?:pdf|zip|txt))\|(https?:\/\/[^"]+)"/g)) {
  SPECS['80-参考资料/' + m[2]] = m[3];
  SPEC_LIST.push({ manual: !!m[1], file: m[2], url: m[3] });
}

// ───────────────────────────── git 最近修改时间（一次遍历） ─────────────────────────────
const lastMod = {};
try {
  const log = execFileSync('git', ['-c', 'core.quotepath=off', 'log', '--format=@@%cI', '--name-only', '--no-renames', 'HEAD'],
    { cwd: ROOT, encoding: 'utf8', maxBuffer: 256 * 1024 * 1024 });
  let cur = null;
  for (const line of log.split('\n')) {
    if (line.startsWith('@@')) cur = line.slice(2);
    else if (line && cur && !lastMod[line]) lastMod[line] = cur;
  }
} catch { warn.push('git log 不可用：最近更新时间留空'); }

// ───────────────────────────── 主题（侧栏 topics）与分枝 ─────────────────────────────
// 预留分枝：仓库里出现名字匹配的目录就自动接管该主题——先找顶层编号目录（65-枝干-框架与API/、78-AI时代的USB/），
// 再找顶层目录下一级的子目录（70-枝干-调试测试与安全/工具与分析仪/）；都没有时用 site/content/<placeholder>/index.md 占位页兜底。
const RESERVED = [
  { id: 'tools', label: '工具与分析仪', icon: 'analytics', re: /^(\d\d-)?[^/]*(工具|分析仪)[^/]*$/, placeholder: 'tools' },
  { id: 'frameworks', label: '框架与 API', icon: 'seti:json', re: /^(\d\d-)?[^/]*(框架|API)[^/]*$/, placeholder: 'frameworks' },
  { id: 'ai', label: 'AI 时代的 USB', icon: 'star', re: /^(\d\d-)?(AI|[^/]*AI时代)[^/]*$/, placeholder: 'ai' },
];
{
  const isDir = (d) => fs.statSync(path.join(ROOT, d)).isDirectory();
  const top = fs.readdirSync(ROOT).filter((d) => /^\d\d-/.test(d) && !d.startsWith('80-') && isDir(d)).sort();
  const nested = top.flatMap((d) => fs.readdirSync(path.join(ROOT, d)).filter((s) => isDir(d + '/' + s)).sort().map((s) => d + '/' + s));
  for (const r of RESERVED) r.dir = top.find((d) => r.re.test(d)) || nested.find((d) => r.re.test(path.posix.basename(d)));
}
const RES = Object.fromEntries(RESERVED.map((r) => [r.id, r]));
const resTopic = (id) => ({ id, label: RES[id].label, icon: RES[id].icon, link: RES[id].dir ? `/${RES[id].dir}/` : `/${RES[id].placeholder}/` });
const TOPICS = [
  { id: 'guide', label: '开始', icon: 'rocket', link: '/guide/learning-paths/' },
  { id: 'core', label: '协议核心', icon: 'list-format', link: '/10-树干-USB核心/' },
  { id: 'classes', label: '设备类', icon: 'puzzle', link: '/20-枝干-设备类协议/' },
  { id: 'power', label: '接口与供电', icon: 'sun', link: '/30-枝干-接口与供电/' },
  { id: 'ble', label: '蓝牙 BLE', icon: 'comment-alt', link: '/50-枝干-无线关联/' },
  { id: 'robot', label: '具身机器人', icon: 'approve-check-circle', link: '/72-枝干-具身机器人协议/' },
  { id: 'platform', label: '平台与驱动', icon: 'laptop', link: '/60-枝干-主机侧与实现/' },
  { id: 'debug', label: '调试与安全', icon: 'magnifier', link: '/70-枝干-调试测试与安全/' },
  resTopic('tools'),
  { id: 'hub', label: '工具库', icon: 'setting', link: '/tools-hub/' },
  resTopic('frameworks'),
  resTopic('ai'),
  { id: 'spec', label: '规范精读', icon: 'approve-check-circle', link: '/tech-doc/' },
  { id: 'labs', label: '实验室', icon: 'code-branch', link: '/labs/' },
  { id: 'reference', label: '速查与参考', icon: 'notes', link: '/reference/' },
];
const DIR_LABEL = {
  '10-树干-USB核心': 'USB 2.0 核心（树干）', '20-枝干-设备类协议': '设备类协议', '30-枝干-接口与供电': '接口与供电',
  '40-枝干-高速演进': 'USB 3.x / USB4 高速演进', '50-枝干-无线关联': '无线关联', '60-枝干-主机侧与实现': '主机侧与实现',
  '65-枝干-框架与API': '框架与 API', '70-枝干-调试测试与安全': '调试、测试与安全', '72-枝干-具身机器人协议': '具身机器人协议', '78-AI时代的USB': 'AI 时代的 USB', '80-参考资料': '参考资料', '90-附录': '附录',
  'HID-人机接口设备': 'HID 人机接口设备', 'CDC-通信设备类': 'CDC 通信设备类', 'MSC-大容量存储': 'MSC 大容量存储',
  'Video-UVC': 'UVC 视频类', 'Audio-UAC': 'UAC 音频类', '其他设备类': '其他设备类', 'BLE-低功耗蓝牙': 'BLE 低功耗蓝牙',
  '固件开发入门': '固件开发入门',
};
const dirLabel = (d) => {
  const base = path.posix.basename(d);
  const zh = DIR_LABEL[base] || base.replace(/^\d\d-(树干|枝干)?-?/, '');
  return LANG === 'en' ? (DIR_LABEL_EN[base] || zh) : zh;
};

function topicOf(rel) {
  if (/^(README|00-知识树总图|COVERAGE|CONTRIBUTING)\.md$/.test(rel) || rel.startsWith('docs/')) return 'guide';
  for (const r of RESERVED) if (r.dir && rel.startsWith(r.dir + '/')) return r.id;
  if (/^(10|40)-/.test(rel)) return 'core';
  if (rel.startsWith('20-')) return 'classes';
  if (rel.startsWith('30-')) return 'power';
  if (rel.startsWith('50-')) return 'ble';
  if (rel.startsWith('72-')) return 'robot';
  if (rel.startsWith('60-')) return 'platform';
  if (rel.startsWith('70-') || rel.startsWith('skills/')) return 'debug';
  if (rel.startsWith('tech-doc/')) {
    const n = parseInt((rel.match(/tech-doc\/(\d\d)-/) || [])[1] ?? '0', 10);
    return n >= 6 ? 'platform' : 'spec';
  }
  return 'reference';
}

// ───────────────────────────── 收集源页面 ─────────────────────────────
const pages = new Map(); // rel -> page
function addPage(rel, slug) { pages.set(rel, { rel, slug, url: slug === '' ? '/' : `/${slug}/` }); }
for (const [rel, slug] of [['README.md', 'about'], ['00-知识树总图.md', '00-知识树总图'], ['COVERAGE.md', 'COVERAGE'], ['CONTRIBUTING.md', 'CONTRIBUTING']]) addPage(rel, slug);
const walk = (dir) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap((e) =>
  e.isDirectory() ? walk(posix(path.join(dir, e.name))) : e.name.endsWith('.md') ? [posix(path.join(dir, e.name))] : []);
const CONTENT_DIRS = fs.readdirSync(ROOT).filter((d) => /^\d\d-/.test(d) && fs.statSync(path.join(ROOT, d)).isDirectory()).sort();
for (const d of CONTENT_DIRS) for (const rel of walk(d).sort()) {
  addPage(rel, rel.endsWith('/README.md') ? path.posix.dirname(rel) : rel.replace(/\.md$/, ''));
}
for (const rel of walk('skills').sort()) addPage(rel, path.posix.dirname(rel));
for (const rel of walk('docs').sort()) addPage(rel, rel.replace(/\.md$/, ''));
for (const f of fs.readdirSync(path.join(ROOT, 'tech-doc')).filter((f) => f.endsWith('.md') && f !== 'llms-full.md').sort()) {
  addPage('tech-doc/' + f, f === 'README.md' ? 'tech-doc' : 'tech-doc/' + f.replace(/\.md$/, ''));
}
addPage('ai-kb/README.md', 'ai-kb');

// 目录落地页（没有 README 的内容目录）
const dirIndex = new Map(); // dir -> url
for (const d of CONTENT_DIRS) {
  const dirs = new Set([d]);
  for (const rel of walk(d)) { let p = path.posix.dirname(rel); while (p.startsWith(d)) { dirs.add(p); p = path.posix.dirname(p); } }
  for (const x of dirs) dirIndex.set(x, `/${x}/`);
}

// ───────────────────────────── 正文工具 ─────────────────────────────
function splitFrontmatter(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n?/);
  return m ? { fm: YAML.parse(m[1]) || {}, body: text.slice(m[0].length) } : { fm: {}, body: text };
}
const stripMd = (s) => s.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/[*_`>#]/g, '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
function firstParagraph(body) {
  let inCode = false;
  for (const block of body.split(/\n\s*\n/)) {
    const t = block.trim();
    if (t.startsWith('```')) { inCode = !inCode; if ((t.match(/```/g) || []).length % 2 === 0) inCode = false; continue; }
    if (inCode || !t || /^(#|\||>|<|:::|-{3,}|```|\*\*?[^*]*\*\*?$)/.test(t) || /^[-*] /.test(t) || /^\d+\. /.test(t)) continue;
    const s = stripMd(t);
    if (s.length >= 16 && !/[：:]$/.test(s)) return s.length > 120 ? s.slice(0, 118) + '…' : s; // 以冒号结尾的引导句不当简介
  }
  return '';
}
function readingMinutes(body) {
  const txt = body.replace(/```[\s\S]*?```/g, ' ');
  const cjk = (txt.match(/[\u4e00-\u9fff]/g) || []).length;
  const words = (txt.replace(/[\u4e00-\u9fff]/g, ' ').match(/[A-Za-z0-9]+/g) || []).length;
  return Math.max(1, Math.round(cjk / 450 + words / 220));
}
function levelOf(rel, title) {
  if (/^tech-doc\/0[1-5]-/.test(rel)) return 4;
  if (/^tech-doc\/(0[6-9]|1\d)-/.test(rel)) return 3;
  if (/规范级|全表|附录|DROM|CM 指南|CM指南|配置空间|位级|权威编号/.test(title)) return 4;
  if (/索引|概述|概览|总图|演进|体系架构|术语|对比速查|README|定位/.test(title + rel)) return 1;
  if (/案例|深入|状态机|LTSSM|模糊测试|硬件在环|带宽|调度|错误处理|TestMode|Test Mode|驱动开发|Gadget|usbip|LLCP|测向|Mesh|LE Audio|安全|合规|USB4/.test(title)) return 3;
  return 2;
}
const LEVEL_NAME = { 1: '入门', 2: '基础', 3: '进阶', 4: '专家' };

const OFFICIAL = [
  [/usb\.org/, 'USB-IF'], [/bluetooth\.(com|org)/, 'Bluetooth SIG'], [/kernel\.org/, 'kernel.org'],
  [/learn\.microsoft\.com|docs\.microsoft\.com/, 'Microsoft Learn'], [/developer\.apple\.com|support\.apple\.com/, 'Apple'],
  [/source\.android\.com|developer\.android\.com/, 'Android'], [/intel\.com/, 'Intel'],
];
function specLabelFromFile(f) { return path.posix.basename(f).replace(/\.(pdf|zip|txt)$/, '').replace(/[-_]/g, ' '); }

/** 在代码围栏之外逐段处理正文 */
function mapOutsideCode(body, fn) {
  const parts = body.split(/(^```[\s\S]*?^```[^\n]*$)/m);
  return parts.map((p, i) => (i % 2 === 1 ? p : fn(p))).join('');
}

const LINK_RE = /(!?\[(?:[^\[\]]|\[[^\]]*\])*\]\()(<[^>]+>|[^)\s]+)((?:\s+"[^"]*")?\))/g;

function resolveTarget(target, srcRel, ctx) {
  if (target.startsWith('<') && target.endsWith('>')) target = target.slice(1, -1);
  if (/^page:/.test(target)) {
    const [p, frag] = target.slice(5).split('#');
    const pg = pages.get(p) || (dirIndex.has(p) ? { url: dirIndex.get(p) } : null);
    if (!pg && !p.endsWith('.md')) return '/' + p.replace(/^\/|\/$/g, '') + (p ? '/' : '') + (frag ? '#' + frag : '');
    if (!pg) { warn.push(`[${srcRel}] page: 目标不存在 ${p}`); return target; }
    return pg.url + (frag ? '#' + frag : '');
  }
  if (/^labsrc:/.test(target)) { const t = target.slice(7); const [p, frag] = t.split('#'); return LABSRC(p) + (frag ? '#' + frag : ''); }
  if (/^labtree:/.test(target)) return LABTREE(target.slice(8));
  if (/^repo:/.test(target)) return `${GH}/blob/main/${encodeURI(target.slice(5))}`;
  if (/^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith('#') || target.startsWith('/')) return target;
  const [rawPath, ...fragParts] = target.split('#');
  const frag = fragParts.length ? '#' + fragParts.join('#') : '';
  let dec; try { dec = decodeURIComponent(rawPath); } catch { dec = rawPath; }
  const rel = path.posix.normalize(path.posix.join(path.posix.dirname(srcRel), dec)).replace(/\/$/, '');
  if (rel.startsWith('..')) return target;
  // site/public/ 下的静态资源（实战截图、抓包文件）在站点里按根路径发布
  if (rel.startsWith('site/public/')) return '/' + rel.slice('site/public/'.length) + frag;
  if (pages.has(rel)) { ctx?.links.push(rel); return pages.get(rel).url + frag; }
  if (dirIndex.has(rel)) return dirIndex.get(rel) + frag;
  if (exists(rel) && fs.statSync(path.join(ROOT, rel)).isDirectory()) {
    if (pages.has(rel + '/README.md')) return pages.get(rel + '/README.md').url + frag;
    return `${GH}/tree/main/${encodeURI(rel)}`;
  }
  if (SPECS[rel]) { ctx?.specs.push({ title: specLabelFromFile(rel), href: SPECS[rel] }); return SPECS[rel]; }
  if (rel.startsWith('80-参考资料/')) return '/reference/specs/';
  const htmlTwin = rel.match(/^tech-doc\/(.+)\.html$/);
  if (htmlTwin && pages.has(`tech-doc/${htmlTwin[1]}.md`)) return pages.get(`tech-doc/${htmlTwin[1]}.md`).url + frag;
  if (rel === 'LICENSE') return '/LICENSE.txt';
  if (/^ai-kb\/.+\.md$/.test(rel) || /^graph\/[^/]+\.(yaml|mmd)$/.test(rel) || rel === 'tech-doc/llms-full.md') return '/' + rel + frag;
  if (exists(rel)) return `${GH}/blob/main/${encodeURI(rel)}${frag}`;
  warn.push(`[${srcRel}] 断链未改写: ${target}`);
  return target;
}
// 链接文字本身就是 .md 路径时（如“详见 ../10-树干-USB核心/07-描述符详解.md”），换成目标页标题
const _titleCache = new Map();
function titleForUrl(url) {
  const u = url.split('#')[0];
  if (_titleCache.has(u)) return _titleCache.get(u);
  let t = null;
  for (const pg of pages.values()) if (pg.url === u) {
    const src = readLocale(pg.rel);
    t = (src.match(/^title:\s*["']?(.+?)["']?\s*$/m) || src.match(/^# (.+)$/m) || [])[1] || null;
    break;
  }
  _titleCache.set(u, t);
  return t;
}
function rewriteLinks(text, srcRel, ctx) {
  return text.replace(LINK_RE, (m, a, t, b) => {
    const r = resolveTarget(t, srcRel, ctx);
    if (!a.startsWith('!') && /^\[`?[^\]\s]*\.md(#[^\]]*)?`?\]\($/.test(a) && r.startsWith('/')) {
      const title = titleForUrl(r);
      if (title) a = `[${title.replace(/[\[\]]/g, '')}](`;
    }
    if (ctx && /^https?:/.test(r)) for (const [re, org] of OFFICIAL) if (re.test(r)) {
      const label = stripMd(a.slice(a.startsWith('!') ? 2 : 1, -2)).slice(0, 48) || org;
      ctx.specs.push({ title: label, href: r, org }); break;
    }
    return a + (/[\s()]/.test(r) ? `<${r}>` : r) + b;
  });
}

const CALLOUT = [[/^⚠️?/, 'caution'], [/^❗|^🚫|^⛔/, 'danger'], [/^💡/, 'tip'], [/^📌|^📖|^ℹ️?|^🔎|^🧭/, 'note']];
function transformBody(body, srcRel, ctx, { isTechDoc } = {}) {
  // 去掉第一个 H1（Starlight 页头已渲染标题）
  body = body.replace(/^\s*# .*\n/, '');
  // 「🌳 知识树位置」块 → 提取上一叶作为前置阅读
  body = body.replace(/^> 🌳[^\n]*\n(?:>[^\n]*\n)*/m, (blk) => {
    const prev = blk.match(/上一[叶篇][:：]\s*\[[^\]]*\]\(([^)]+)\)/);
    if (prev) ctx.prevLeaf = prev[1];
    return '';
  });
  // tech-doc 元信息行
  if (isTechDoc) body = body.replace(/^> 类型：[^\n]*\n/m, (line) => {
    for (const seg of line.replace(/^> /, '').split('｜')) {
      const [k, ...v] = seg.split('：'); const val = v.join('：').trim().replace(/`/g, '');
      if (k.trim() === '最后核对') ctx.verified = val;
      if (k.trim() === '类型') ctx.docType = val;
      if (k.trim() === '版本') ctx.version = val;
      if (k.trim() === '范围') for (const f of val.split(/,\s*/)) if (/\.(pdf|zip)$/.test(f)) ctx.scope.push(f.trim());
    }
    return '';
  });
  body = mapOutsideCode(body, (seg) => {
    // 引用块 → 提示框
    seg = seg.replace(/(^>[^\n]*\n?)+/gm, (blk) => {
      const lines = blk.replace(/\n$/, '').split('\n').map((l) => l.replace(/^> ?/, ''));
      const first = lines[0].trim();
      for (const [re, kind] of CALLOUT) if (re.test(first)) {
        lines[0] = first.replace(re, '').replace(/^\uFE0F/, '').trim();
        let title = '';
        const t = lines[0].match(/^\*\*([^*]{1,24})\*\*[：:]?\s*/);
        if (t) { title = t[1].replace(/[：:]$/, ''); lines[0] = lines[0].slice(t[0].length); }
        return `:::${kind}${title ? `[${title}]` : ''}\n${lines.join('\n').trim()}\n:::\n`;
      }
      return blk;
    });
    // 待核实 标记（跳过行内代码）
    seg = seg.split(/(`[^`\n]*`)/).map((s, i) => i % 2 ? s : s
      .replace(/\*\*待核实\*\*/g, '<span class="tbv">待核实</span>')
      .replace(/(?<![">\w])待核实(?![<\w])/g, '<span class="tbv">待核实</span>')
      .replace(/\*\*to be verified\*\*/gi, '<span class="tbv">to be verified</span>')
      .replace(/(?<![">\w])to be verified(?![<\w])/gi, '<span class="tbv">to be verified</span>')).join('');
    return rewriteLinks(seg, srcRel, ctx);
  });
  // mermaid：去掉写死浅色主题的 init 指令，让图随站点明暗切换
  body = body.replace(/(```mermaid\n)%%\{init:[^\n]*\}%%\n/g, '$1');
  ctx.tbv = (body.match(/class="tbv"/g) || []).length;
  // 标题里的「待核实 / to be verified」已被换成 span。锚点按可见文字计算，与 Starlight 的标题 id 一致。
  const tbvHead = body.match(/^#{2,3} (.*(?:待确认项|待核实|to be verified).*)$/im);
  const tbvPlain = tbvHead ? tbvHead[1].replace(/<[^>]+>/g, '') : '';
  ctx.tbvAnchor = tbvPlain.trim().toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff\s-]/g, '').trim().replace(/\s+/g, '-');
  return body;
}

// ───────────────────────────── 实验室反向映射 ─────────────────────────────
const labByConcept = {};
for (const lab of labsCfg.labs) for (const c of lab.concepts) {
  if (!pages.has(c)) { warn.push(`labs.yaml: 概念页不存在 ${c}`); continue; }
  (labByConcept[c] ||= []).push({ id: lab.id, title: lab.title, href: `/labs/${lab.id}/` });
}

// ───────────────────────────── 图谱：实体 → 文档 ─────────────────────────────
const ent = YAML.parse(read('graph/entities.yaml')).entities;
const relsAll = YAML.parse(read('graph/relations.yaml')).relations;
const entById = Object.fromEntries(ent.map((e) => [e.id, e]));
const prereqByDoc = {};
for (const r of relsAll) if (r.type === 'prerequisite') {
  const from = entById[r.from], to = entById[r.to];
  if (from?.docs && to?.docs && from.docs !== to.docs) (prereqByDoc[from.docs] ||= []).push(to.docs);
}

// ───────────────────────────── 写出页面 ─────────────────────────────
fs.rmSync(OUT, { recursive: true, force: true });
fs.rmSync(GEN, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true }); fs.mkdirSync(GEN, { recursive: true });
const writeDoc = (slug, fm, body, ext = 'md') => {
  const root = LANG === 'en' ? path.join(OUT, 'en') : OUT;
  const file = path.join(root, (slug || 'index') + '.' + ext);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const clean = Object.fromEntries(Object.entries(fm).filter(([, v]) => v !== undefined && v !== null && !(Array.isArray(v) && !v.length)));
  // Astro 把 frontmatter slug 当作内容 id。中英两份若写成同一个 slug 会互相覆盖，
  // 根路径会渲出英文正文。英文 id 必须带 en/ 前缀，Starlight 才把它当成 /en/ 路由。
  if (LANG === 'en' && !clean.description) {
    clean.description = 'USB and BLE knowledge tree: protocol core, device classes, Type-C/PD, USB 3/USB4, BLE, platform driver stacks, and virtual USB. Facts are traced to the official specifications where possible.';
  }
  if (LANG === 'en') {
    const raw = clean.slug !== undefined ? String(clean.slug) : String(slug || '');
    const base = raw.replace(/^\/+|\/+$/g, '');
    clean.slug = base === '' || base === 'index' ? 'en' : (base === 'en' || base.startsWith('en/') ? base : `en/${base}`);
  }
  let outBody = String(body);
  if (LANG === 'en' && ext === 'mdx') outBody = outBody.replace(/(from\s+['"])(\.\.\/)/g, '$1../$2');
  if (LANG === 'en') {
    outBody = outBody.replaceAll('/diagrams/usb2-packet-layouts.svg', '/diagrams/usb2-packet-layouts.en.svg');
    outBody = outBody.replace(/(\]\(|href=")(\/[^)"\s]+)/g, (m, a, u) => a + prefixHref(u));
  }
  for (const key of ['prereqs', 'labs', 'concepts']) {
    if (Array.isArray(clean[key])) clean[key] = clean[key].map((x) => (x && x.href ? { ...x, href: prefixHref(x.href) } : x));
  }
  fs.writeFileSync(file, `---\n${YAML.stringify(clean, { lineWidth: 0 })}---\n\n${outBody.trim()}\n`);
};

const localeSidebars = {};
const localePacks = {};
function emit(lang) {
  LANG = lang;
  const enYaml = (rel) => {
    const p = path.join(EN_DIR, rel);
    if (!fs.existsSync(p)) return {};
    try { return YAML.parse(fs.readFileSync(p, 'utf8')) || {}; } catch { return {}; }
  };
  const pathOver = enYaml('learn/paths.yaml');
  const labOver = enYaml('learn/labs.yaml');
  const pathEn = (id) => pathOver[id] || PATH_EN[id];
  const labEn = (id) => (typeof labOver[id] === 'string' ? labOver[id] : null) || LAB_EN[id];
_titleCache.clear();
const meta = {}; // rel -> computed meta for listings
for (const pg of pages.values()) {
  const zhSplit = splitFrontmatter(read(pg.rel));
  const { fm, body: raw } = splitFrontmatter(readLocale(pg.rel));
  let title = fm.title || (raw.match(/^# (.+)$/m) || [])[1]?.trim() || path.posix.basename(pg.rel, '.md');
  if (pg.rel.startsWith('skills/')) title = (raw.match(/^# (.+)$/m) || [])[1]?.trim() || fm.name || title;
  if (pg.rel === 'README.md') title = tr('关于 USBTree', 'About USBTree');
  const ctx = { links: [], specs: [], scope: [], prevLeaf: null };
  const isTechDoc = pg.rel.startsWith('tech-doc/');
  const body = transformBody(raw, pg.rel, ctx, { isTechDoc });
  const fl = String(fm.level ?? zhSplit.fm.level ?? '').replace(/^L/i, ''); // frontmatter level: 1~4 / L1~L4 覆盖自动推断
  const zhTitle = zhSplit.fm.title || (zhSplit.body.match(/^# (.+)$/m) || [])[1]?.trim() || title;
  const level = /^[1-4]$/.test(fl) ? +fl : levelOf(pg.rel, zhTitle);
  // 前置阅读：上一叶 + 图谱 prerequisite
  const prereqs = [];
  const pushPre = (rel) => { if (rel && pages.has(rel) && rel !== pg.rel && !prereqs.some((p) => p.rel === rel)) prereqs.push({ rel }); };
  if (ctx.prevLeaf) pushPre(path.posix.normalize(path.posix.join(path.posix.dirname(pg.rel), decodeURIComponent(ctx.prevLeaf))));
  for (const d of prereqByDoc[pg.rel] || []) pushPre(d);
  // 规范出处：去重，最多 6 条；tech-doc 的「范围」优先
  const specs = [];
  for (const f of ctx.scope) { const name = path.posix.basename(f); const hit = Object.entries(SPECS).find(([k]) => k.endsWith('/' + name)); specs.push({ title: specLabelFromFile(name), href: hit ? hit[1] : '/reference/specs/' }); }
  for (const s of ctx.specs) if (!specs.some((x) => x.href === s.href)) specs.push({ title: s.title, href: s.href });
  meta[pg.rel] = { title, level, url: pg.url, desc: fm.description || firstParagraph(body), minutes: readingMinutes(body), tbv: ctx.tbv, tbvAnchor: ctx.tbvAnchor,
    lastUpdated: lastMod[pg.rel], topic: topicOf(pg.rel), prereqs, specs: specs.slice(0, 6), verified: ctx.verified, docType: ctx.docType };
  pg.body = body; pg.title = title;
}
// ───────────────────────────── 代码视频：嵌入对应正文 ─────────────────────────────
const escA = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
function videoCopy(v) {
  const en = LANG === 'en' ? VIDEO_EN[v.id] : null;
  return en ? { ...v, title: en.title, summary: en.summary } : v;
}
function videoFigure(v, { heading = true } = {}) {
  // 字幕已烧录在画面里，不再挂 track 字幕轨（iOS Safari 等会再叠一层字幕）；字幕全文见 /videos/
  // 成片旁白仍是中文（本轮不重渲）。英文页只改标题与说明，并标明旁白语言。
  const c = videoCopy(v);
  const metaBits = [v.order ? tr(`第 ${v.order} 集`, `Episode ${v.order}`) : '', v.duration ? mmss(v.duration) : '', tr('中文旁白', 'Chinese narration'), v.bytes ? `${(v.bytes / 1048576).toFixed(1)} MB` : ''].filter(Boolean).join(' · ');
  const series = `<a href="/videos/#${v.id}">${v.order ? tr(`系列第 ${v.order} 集`, `Episode ${v.order}`) : tr('全部代码视频', 'All code videos')}</a>`;
  const script = v.script ? `<a href="${GH}/blob/main/videos/${v.script}">${tr('旁白稿', 'narration script')}</a>` : '';
  return `<figure class="ut-video" id="video-${v.id}">\n` +
    `<div class="ut-video-frame"><video controls preload="none" playsinline width="1280" height="720" poster="/videos/${v.id}.png" aria-label="${escA(c.title)}">` +
    `<source src="/videos/${v.id}.mp4" type="video/mp4"></video></div>\n` +
    `<figcaption>${heading ? `<span class="ut-video-title">🎬 ${tr('代码视频：', 'Code video: ')}${escA(c.title)}</span>` : ''}<span class="ut-video-meta">${metaBits}</span>` +
    `<span class="ut-video-sum">${escA(c.summary)}</span>` +
    `<span class="ut-video-links">${series}<a href="/videos/${v.id}.mp4" download>${tr('下载 MP4', 'Download MP4')}</a><a href="${GH}/blob/main/videos/scenes/${v.scene}">${tr('动画源码', 'animation source')}</a>${script}</span></figcaption>\n</figure>`;
}
for (const v of VIDEOS) for (const rel of v.pages || []) {
  const pg = pages.get(rel);
  if (!pg) { warn.push(`videos.yaml: 页面不存在 ${rel}`); continue; }
  const fig = videoFigure(v);
  // 放在第一个 H2 之前（导语之后）；正文没有 H2 时放最前
  const i = pg.body.search(/^## /m);
  pg.body = i >= 0 ? pg.body.slice(0, i) + fig + '\n\n' + pg.body.slice(i) : fig + '\n\n' + pg.body;
  (meta[rel].videos ||= []).push({ id: v.id, title: videoCopy(v).title });
}

for (const pg of pages.values()) {
  const m = meta[pg.rel];
  const section = pg.rel.includes('/') ? dirLabel(path.posix.dirname(pg.rel)) : '';
  writeDoc(pg.slug, {
    title: m.title, description: m.desc || undefined, slug: pg.slug, topic: m.topic,
    lastUpdated: m.lastUpdated ? new Date(m.lastUpdated) : undefined,
    editUrl: `${GH}/edit/main/${encodeURI(LANG === 'en' && fs.existsSync(path.join(EN_DIR, pg.rel)) ? 'i18n/en/' + pg.rel : pg.rel)}`,
    level: m.level, readingMinutes: m.minutes, source: pg.rel, sourceUrl: `${GH}/blob/main/${encodeURI(pg.rel)}`,
    section: section || undefined,
    prereqs: m.prereqs.slice(0, 3).map((p) => ({ title: meta[p.rel].title, href: meta[p.rel].url })),
    specs: m.specs, labs: (labByConcept[pg.rel] || []).map((l) => ({ title: LANG === 'en' && labEn(l.id) ? labEn(l.id) : l.title, href: l.href })), tbv: m.tbv || undefined, tbvAnchor: m.tbvAnchor || undefined, verified: m.verified, docType: m.docType,
  }, pg.body);
}

// ───────────────────────────── 目录落地页 ─────────────────────────────
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const levelChip = (l) => `<span class="lvl lvl-${l}">L${l} ${LANG === 'en' ? LEVEL_EN[l] : LEVEL_NAME[l]}</span>`;
function card(rel) {
  const m = meta[rel];
  return `<a class="doc-card" href="${m.url}"><span class="doc-card-title">${esc(m.title)}</span>` +
    `<span class="doc-card-desc">${esc(m.desc)}</span><span class="doc-card-meta">${levelChip(m.level)}<span>${tr(`约 ${m.minutes} 分钟`, `about ${m.minutes} min`)}</span>` +
    `${(labByConcept[rel] || []).length ? `<span class="has-lab">🧪 ${tr('有配套实验', 'has a lab')}</span>` : ''}</span></a>`;
}
const childrenOf = (dir) => {
  const files = [...pages.keys()].filter((r) => path.posix.dirname(r) === dir && !r.endsWith('/README.md'));
  const subdirs = [...dirIndex.keys()].filter((d) => path.posix.dirname(d) === dir && d !== dir).sort();
  return { files, subdirs };
};
for (const [dir, url] of dirIndex) {
  if (pages.has(dir + '/README.md')) continue;
  const { files, subdirs } = childrenOf(dir);
  const idx = files.find((f) => /\/00-[^/]*索引\.md$/.test(f));
  const intro = idx ? meta[idx].desc : '';
  let body = intro ? `${intro}\n\n` : '';
  const total = [...pages.keys()].filter((r) => r.startsWith(dir + '/')).length;
  body += `<div class="dir-stats"><span>${tr(`${total} 篇`, `${total} pages`)}</span>${[1, 2, 3, 4].map((l) => {
    const n = [...pages.keys()].filter((r) => r.startsWith(dir + '/') && meta[r].level === l).length; return n ? levelChip(l) + `<b>${n}</b>` : '';
  }).join('')}</div>\n\n`;
  if (files.length) body += `## ${tr('本分枝文档', 'Documents in this branch')}\n\n<div class="doc-grid">\n${files.map(card).join('\n')}\n</div>\n\n`;
  for (const sd of subdirs) {
    const sub = [...pages.keys()].filter((r) => r.startsWith(sd + '/'));
    body += `## [${dirLabel(sd)}](${dirIndex.get(sd)})\n\n<div class="doc-grid">\n${sub.map(card).join('\n')}\n</div>\n\n`;
  }
  const lab = labsCfg.labs.filter((l) => l.concepts.some((c) => c.startsWith(dir + '/')));
  if (lab.length) body += `## ${tr('配套实验', 'Related labs')}\n\n${lab.map((l) => `- [${LANG === 'en' && labEn(l.id) ? labEn(l.id) : l.title}](/labs/${l.id}/)`).join('\n')}\n`;
  writeDoc(dir, { title: dirLabel(dir), description: intro || (LANG === 'en' ? `${dirLabel(dir)}: overview of ${total} pages` : `${dirLabel(dir)}：${total} 篇文档总览`), slug: dir, topic: topicOf(dir + '/x.md'),
    tableOfContents: false, section: dir.includes('/') ? dirLabel(path.posix.dirname(dir)) : undefined }, body);
}

// ───────────────────────────── 手写内容（site/content） ─────────────────────────────
const authoredLinks = [];
for (const rel of walkAbs(AUTHORED)) {
  const enAuth = path.join(EN_DIR, 'site/content', rel);
  const src = (LANG === 'en' && fs.existsSync(enAuth)) ? fs.readFileSync(enAuth, 'utf8') : fs.readFileSync(path.join(AUTHORED, rel), 'utf8');
  const { fm, body } = splitFrontmatter(src);
  const slug = rel.replace(/\.(md|mdx)$/, '').replace(/(^|\/)index$/, '');
  const ext = rel.endsWith('.mdx') ? 'mdx' : 'md';
  const virtRel = '__site__/' + rel; // 相对链接按仓库根解析时不适用；手写页用 page:/labsrc:/repo: 前缀
  let out = mapOutsideCode(body, (seg) => rewriteLinks(seg, virtRel, null));
  if (RESERVED.some((r) => r.dir && (slug === r.placeholder || slug.startsWith(r.placeholder + '/')))) continue; // 正式目录已存在：占位页让位
  if (slug.startsWith('labs/')) {
    fm.topic ||= 'labs';
    const lab = labsCfg.labs.find((l) => `labs/${l.id}` === slug);
    if (lab) fm.concepts = lab.concepts.map((c) => ({ title: meta[c].title, href: meta[c].url }));
  }
  if (fm.slug === undefined && slug !== '') fm.slug = slug;
  writeDoc(slug, fm, out, ext);
}
function walkAbs(base, sub = '') {
  return fs.readdirSync(path.join(base, sub), { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walkAbs(base, posix(path.join(sub, e.name))) : /\.mdx?$/.test(e.name) ? [posix(path.join(sub, e.name))] : []);
}

// ───────────────────────────── 学习路线 ─────────────────────────────
const labTitle = Object.fromEntries(labsCfg.labs.map((l) => [l.id, LANG === 'en' && labEn(l.id) ? labEn(l.id) : l.title]));
const stages = pathsCfg.stages.map((s, i) => ({
  ...s, title: LANG === 'en' && pathEn(s.id) ? pathEn(s.id).title : s.title, goal: LANG === 'en' && pathEn(s.id) ? pathEn(s.id).goal : s.goal, n: i + 1,
  pages: s.pages.map((r) => { if (!meta[r]) { warn.push(`paths.yaml: 页面不存在 ${r}`); return null; } return { rel: r, title: meta[r].title, url: meta[r].url, level: meta[r].level, minutes: meta[r].minutes, desc: meta[r].desc }; }).filter(Boolean),
  labs: (s.labs || []).map((id) => ({ id, title: labTitle[id], url: `/labs/${id}/` })),
}));
{
  let body = tr(
    `按“由浅入深”排好的 ${stages.length} 个阶段。每个阶段列出必读文档（难度、预计阅读时长）与可以动手验证的实验。只想查资料，直接用顶部搜索或[速查卡](/reference/cheatsheets/)。\n\n`,
    `${stages.length} stages, from the map of USB to spec-level reading. Each stage lists the pages to read (level and time) and a lab you can run. To look something up, use search or the [cheat sheets](/reference/cheatsheets/).\n\n`,
  );
  body += `<ol class="path-timeline">\n`;
  for (const s of stages) {
    const mins = s.pages.reduce((a, p) => a + p.minutes, 0);
    body += `<li class="path-stage" id="${s.id}"><div class="path-stage-head"><span class="path-num">${s.n}</span><div><h2>${esc(s.title)}</h2><p>${esc(s.goal)}</p>` +
      `<p class="path-meta">${tr(`${s.pages.length} 篇 · 阅读约 ${Math.round(mins / 6) / 10 >= 1 ? (Math.round(mins / 6) / 10) + ' 小时' : mins + ' 分钟'}`, `${s.pages.length} pages · about ${Math.round(mins / 6) / 10 >= 1 ? (Math.round(mins / 6) / 10) + ' h' : mins + ' min'}`)}</p></div></div>\n<ul class="path-pages">\n` +
      s.pages.map((p) => `<li><a href="${p.url}">${esc(p.title)}</a> ${levelChip(p.level)}<span class="muted">${tr(`${p.minutes} 分钟`, `${p.minutes} min`)}</span></li>`).join('\n') +
      `\n</ul>${s.labs.length ? `<p class="path-labs">🧪 ${tr('动手：', 'Try: ')}${s.labs.map((l) => `<a href="${l.url}">${esc(l.title)}</a>`).join(' · ')}</p>` : ''}</li>\n`;
  }
  body += `</ol>\n`;
  writeDoc('guide/learning-paths', { title: tr('学习路线', 'Learning paths'), description: tr(`从入门到规范精读的 ${stages.length} 个阶段，附每阶段必读文档与配套实验。`, `${stages.length} stages from the introduction to spec-level reading, with the pages and labs for each.`), slug: 'guide/learning-paths', topic: 'guide', tableOfContents: false }, body);
}

// ───────────────────────────── 速查卡（按章节原样摘取） ─────────────────────────────
function headingIndex(body, matchRe) {
  const lines = body.split('\n');
  let inCode = false, n = 0;
  for (const line of lines) {
    if (line.startsWith('```')) { inCode = !inCode; continue; }
    const h = !inCode && line.match(/^(#{2,4}) (.*)$/);
    if (!h) continue;
    if (!matchRe || new RegExp(matchRe).test(h[2].trim())) return n;
    n++;
  }
  return -1;
}
function sectionAt(body, index) {
  const lines = body.split('\n');
  let inCode = false, n = -1, start = -1, lvl = 0;
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].startsWith('```')) { inCode = !inCode; continue; }
    const h = !inCode && lines[i].match(/^(#{2,4}) (.*)$/);
    if (!h) continue;
    n++;
    if (n === index) { start = i; lvl = h[1].length; break; }
  }
  if (start < 0) return null;
  let end = lines.length; inCode = false;
  for (let i = start + 1; i < lines.length; i++) {
    if (lines[i].startsWith('```')) inCode = !inCode;
    const h = !inCode && lines[i].match(/^(#{1,6}) /);
    if (h && h[1].length <= lvl) { end = i; break; }
  }
  return { heading: lines[start].replace(/^#+ /, ''), text: lines.slice(start + 1, end).join('\n') };
}
function extractSection(rel, matchRe) {
  const zh = splitFrontmatter(read(rel)).body;
  const index = headingIndex(zh, matchRe);
  if (index < 0) { warn.push(`cheatsheets: ${rel} 未找到 ${matchRe}`); return null; }
  const src = splitFrontmatter(readLocale(rel)).body;
  return sectionAt(src, index) || sectionAt(zh, index);
}
const sheetList = [];
for (const s of sheetsCfg.sheets) {
  let body = tr(
    `:::note[本页内容从正文原样摘取]\n每一节下方标注了出处；修改请改源文档，速查卡在构建时自动同步。\n:::\n\n`,
    `:::note[Copied from the source pages]\nEach section cites its source. Edit the source document; this card is rebuilt with the site.\n:::\n\n`,
  );
  for (const b of s.blocks) {
    const sec = extractSection(b.file, b.match);
    if (!sec) continue;
    const ctx = { links: [], specs: [], scope: [] };
    const text = transformBody(sec.text, b.file, ctx);
    body += `## ${sec.heading}\n\n${text.trim()}\n\n<p class="cheat-src">${tr('出处：', 'Source: ')}<a href="${meta[b.file].url}">${esc(meta[b.file].title)}</a></p>\n\n`;
  }
  const sheetCopy = LANG === 'en' && SHEET_EN[s.id] ? SHEET_EN[s.id] : s;
  writeDoc(`reference/cheatsheets/${s.id}`, { title: sheetCopy.title, description: sheetCopy.description, slug: `reference/cheatsheets/${s.id}`, topic: 'reference', wide: true, level: 2 }, body);
  sheetList.push({ id: s.id, title: sheetCopy.title, desc: sheetCopy.description, url: `/reference/cheatsheets/${s.id}/` });
}
const videosByOrder = [...VIDEOS].sort((a, b) => (a.order || 999) - (b.order || 999) || String(a.id).localeCompare(String(b.id))).map((v) => videoCopy(v));
const videoGroupMeta = Object.fromEntries(videoGroupsCfg.map((g) => [g.id, LANG === 'en' && VIDEO_GROUP_EN[g.id] ? { ...g, ...VIDEO_GROUP_EN[g.id] } : g]));
{
  // 代码视频索引页：只列出已经渲染的成片，按学习顺序和主题分组。成片旁白仍是中文。
  const listed = videosByOrder.slice(0, 8).map((v) => v.title).join(tr('、', ', '));
  const more = videosByOrder.length > 8 ? tr(`等 ${videosByOrder.length} 集`, `, ${videosByOrder.length} episodes`) : '';
  let body = tr(
    `用 [Manim](https://www.manim.community/) 写成的代码动画：每个场景都是一份 Python 源码（[videos/](${GH}/tree/main/videos)），画面里的数值与时序都按官方规范核对，片尾列出章节号。每个视频都配有中文旁白，字幕已烧录在画面里；视频不自动播放，点开才加载。下面先按学习顺序排，再按主题把播放器、配套文章和动画源码放在一起。\n\n`,
    `Code animations written with [Manim](https://www.manim.community/). Each scene is a Python file ([videos/](${GH}/tree/main/videos)); the numbers and timing follow the official specs, and the spec sections are listed at the end of each video. Narration and burned-in captions are in Chinese. Nothing autoplays. The list below is in learning order, then grouped by topic with the player, the related article, and the source.\n\n`,
  );
  body += `## ${tr('学习顺序', 'Learning order')}\n\n<ol class="ut-video-path">\n`;
  for (const v of videosByOrder) {
    const g = videoGroupMeta[v.group];
    body += `<li><a href="#${v.id}"><span class="ut-vp-n">${String(v.order || 0).padStart(2, '0')}</span><span class="ut-vp-t">${escA(v.title)}</span><span class="ut-vp-d">${v.duration ? mmss(v.duration) : ''}</span><span class="ut-vp-g">${escA(g?.title || '')}</span></a></li>\n`;
  }
  body += `</ol>\n\n`;
  const grouped = new Map(videoGroupsCfg.map((g) => [g.id, []]));
  for (const v of videosByOrder) {
    if (!grouped.has(v.group)) grouped.set(v.group || '_other', []);
    grouped.get(v.group || '_other').push(v);
  }
  for (const [gid, list] of grouped) {
    if (!list.length) continue;
    const g = videoGroupMeta[gid] || { title: '其他', blurb: '' };
    body += `<section class="ut-video-group"><h2>${escA(g.title)}</h2>\n`;
    if (g.blurb) body += `<p class="ut-video-blurb">${escA(g.blurb)}</p>\n`;
    for (const v of list) {
      const vtt = fs.readFileSync(path.join(VIDEO_PUB, `${v.id}.vtt`), 'utf8');
      const lines = vtt.split(/\r?\n/).filter((l) => l && !/^(WEBVTT|NOTE|\d+$|\d\d:\d\d)/.test(l));
      const pagesLinks = (v.pages || []).filter((r) => meta[r]).map((r) => `<a href="${meta[r].url}">${escA(meta[r].title)}</a>`).join(tr('、', ', '));
      const scene = `${GH}/blob/main/videos/scenes/${v.scene}`;
      const script = v.script ? `${GH}/blob/main/videos/${v.script}` : '';
      body += `<section class="ut-video-item"><h3 id="${v.id}">${escA(v.title)}</h3>\n` +
        `<p class="ut-video-kicker"><span>${tr('学习顺序', 'Order')} ${String(v.order || 0).padStart(2, '0')}</span><span>${escA(g.title)}</span>${v.duration ? `<span>${mmss(v.duration)}</span>` : ''}</p>\n` +
        `${videoFigure(v, { heading: false })}\n` +
        `<p class="ut-video-rel"><b>${tr('配套文章', 'Related articles')}</b> ${pagesLinks || '—'}</p>\n` +
        `<p class="ut-video-rel"><b>${tr('动画源码', 'Animation source')}</b> <a href="${scene}">videos/scenes/${escA(v.scene)}</a>${script ? ` · <a href="${script}">${tr('旁白稿', 'narration script')}</a>` : ''}</p>\n` +
        `<p class="ut-video-spec">${tr('规范出处：', 'Spec sources: ')}${(v.specs || []).map((s) => escA(LANG === 'en' ? s.replaceAll('附录', 'Appendix').replaceAll('表', 'Table').replaceAll('图', 'Figure') : s)).join(tr('；', '; '))}</p>\n` +
        `<details><summary>${tr('字幕全文（中文旁白）', 'Full captions (Chinese narration)')}</summary><ol>${lines.map((l) => `<li>${escA(l)}</li>`).join('')}</ol></details></section>\n`;
    }
    body += `</section>\n`;
  }
  body += tr(
    `\n## 自己渲染\n\n源码与旁白稿在仓库 [videos/](${GH}/tree/main/videos)：\`pip install -r videos/requirements.txt\` 后运行 \`videos/render.sh\`。16:9 成品写到 \`site/public/videos/\`。同一条命令会顺手生成短视频发布包（竖版 MP4、封面和可粘贴文案），放在仓库 \`videos/publish/\`，不放进站点静态资源。详见 [videos/README.md](${GH}/blob/main/videos/README.md)。\n`,
    `\n## Render it yourself\n\nSource and narration scripts live in [videos/](${GH}/tree/main/videos). After \`pip install -r videos/requirements.txt\`, run \`videos/render.sh\`. The 16:9 files are written to \`site/public/videos/\`. The same command also writes a short-video package (vertical MP4, cover, and paste-ready copy) under \`videos/publish/\` in the repo, which is not copied into the site. See [videos/README.md](${GH}/blob/main/videos/README.md).\n`,
  );
  if (VIDEOS.length) writeDoc('videos', { title: tr('代码视频讲解', 'Code videos'), description: tr(`${VIDEOS.length} 个代码动画，按主题与学习顺序编排：${listed}${more}。`, `${VIDEOS.length} code animations, grouped by topic and learning order: ${listed}${more}.`), slug: 'videos', topic: 'guide', tableOfContents: false }, body);
}
writeDoc('reference/cheatsheets', {
  title: tr('速查卡', 'Cheat sheets'),
  description: tr('开发时随手查：协议字段、请求码、类代码、PD 定时器、BLE 操作码。', 'Look up protocol fields, request codes, class codes, PD timers, and BLE opcodes.'),
  slug: 'reference/cheatsheets', topic: 'reference', tableOfContents: false,
}, tr(
  `开发时随手查的表格合集。每张卡都从正文按章节原样摘取，与正文保持同步。\n\n`,
  `Tables to keep open while you work. Each card is copied from the source pages and stays in sync with them.\n\n`,
) + `<div class="doc-grid">\n${sheetList.map((s) => `<a class="doc-card" href="${s.url}"><span class="doc-card-title">${esc(s.title)}</span><span class="doc-card-desc">${esc(s.desc)}</span></a>`).join('\n')}\n<a class="doc-card" href="${meta['90-附录/02-速查表大全.md'].url}"><span class="doc-card-title">${tr('开发者速查表大全（完整版）', 'Full developer cheat sheet')}</span><span class="doc-card-desc">${tr('所有速查表在一页，适合打印或 Ctrl+F。', 'Every table on one page, for printing or Ctrl+F.')}</span></a>\n<a class="doc-card" href="${meta['90-附录/03-时序参数全表.md'].url}"><span class="doc-card-title">${tr('时序参数全表', 'Timing-parameter table')}</span><span class="doc-card-desc">${tr('USB 2.0 / Type-C / PD / BLE 的时序参数与出处。', 'Timing parameters for USB 2.0, Type-C, PD, and BLE, with sources.')}</span></a>\n</div>\n`);

// ───────────────────────────── 规范索引 ─────────────────────────────
{
  const groups = {};
  for (const s of SPEC_LIST) (groups[s.file.split('/')[0]] ||= []).push(s);
  const GL = LANG === 'en'
    ? { 'usb-core': 'USB core / Type-C / PD', 'host-controllers': 'Host controllers', 'device-classes': 'Device classes', bluetooth: 'Bluetooth', 'bluetooth-profiles': 'Bluetooth profiles' }
    : { 'usb-core': 'USB 核心 / Type-C / PD', 'host-controllers': '主机控制器', 'device-classes': '设备类', bluetooth: '蓝牙', 'bluetooth-profiles': '蓝牙 Profile' };
  const pub = (u) => (OFFICIAL.find(([re]) => re.test(u)) || [null, new URL(u).hostname])[1];
  let body = tr(
    `USBTree 引用的官方规范清单，链接都指向发布方的官方下载地址（与 [tools/spec_fetch.sh](repo:tools/spec_fetch.sh) 同源，共 ${SPEC_LIST.length} 条）。规范原文受 USB-IF / Bluetooth SIG 许可约束，本站不转载 PDF。\n\n`,
    `Official specifications cited by USBTree. Every link is the publisher's own download (the same list as [tools/spec_fetch.sh](repo:tools/spec_fetch.sh), ${SPEC_LIST.length} entries). The texts stay under the USB-IF / Bluetooth SIG licenses; this site does not republish the PDFs.\n\n`,
  );
  body += tr(
    `:::tip[怎么用]\n正文里的规范引用会自动改写成这里的官方链接；标“需登录”的条目没有公开直链，要在发布方网站登录后手动下载。\n:::\n\n`,
    `:::tip[How to use this]\nSpec citations in the articles are rewritten to these official links. Entries marked “sign-in required” have no public direct link; download them from the publisher after signing in.\n:::\n\n`,
  );
  for (const [g, list] of Object.entries(groups)) {
    body += `## ${GL[g] || g}\n\n| ${tr('规范', 'Specification')} | ${tr('发布方', 'Publisher')} | ${tr('获取', 'Get it')} |\n|---|---|---|\n`;
    for (const s of list) body += `| ${specLabelFromFile(s.file)} | ${pub(s.url)} | ${s.manual ? `[${tr('官方页面（需登录）', 'Official page (sign-in required)')}](${s.url})` : `[${tr('官方下载', 'Official download')}](${s.url})`} |\n`;
    body += '\n';
  }
  body += tr(
    `## 平台官方文档\n\n平台驱动栈相关结论引用的是各厂商官方在线文档（不是标准组织规范），见各篇“规范出处”：\n\n- Microsoft Learn — Windows USB 驱动（WinUSB、KMDF、UCX）\n- docs.kernel.org — Linux USB / Gadget / Raw Gadget / USB/IP\n- developer.apple.com — IOKit、DriverKit、USBDriverKit、HIDDriverKit\n- source.android.com / developer.android.com — USB Host、AOA、Gadget HAL\n`,
    `## Platform documentation\n\nConclusions about a platform's driver stack cite that vendor's own online docs (not a standards-body specification). See “Spec sources” on each page:\n\n- Microsoft Learn — Windows USB drivers (WinUSB, KMDF, UCX)\n- docs.kernel.org — Linux USB / Gadget / Raw Gadget / USB/IP\n- developer.apple.com — IOKit, DriverKit, USBDriverKit, HIDDriverKit\n- source.android.com / developer.android.com — USB Host, AOA, Gadget HAL\n`,
  );
  writeDoc('reference/specs', {
    title: tr('规范索引', 'Specification index'),
    description: tr(`USBTree 引用的 ${SPEC_LIST.length} 份官方规范与下载地址。`, `${SPEC_LIST.length} official specifications cited by USBTree, with download links.`),
    slug: 'reference/specs', topic: 'reference',
  }, body);
}

// ───────────────────────────── 图谱数据 ─────────────────────────────
// 英文节点名只取已经写在术语表或唯一对应文章标题里的叫法，对不上的保留中文。
const glossEn = (() => {
  const map = new Map();
  for (const line of read('90-附录/01-术语表.md').split('\n')) {
    const m = line.match(/^-\s+(.+?)[（(](.+?)[）)]/);
    if (m) map.set(m[1].trim(), m[2].trim());
  }
  return map;
})();
const docOwners = new Map();
for (const e of ent) if (e.docs) docOwners.set(e.docs, (docOwners.get(e.docs) || 0) + 1);
const entityName = (e) => {
  if (LANG !== 'en' || !/[\u4e00-\u9fff]/.test(e.name || '')) return e.name;
  const stem = String(e.name).replace(/（.*?）/g, '').replace(/\(.*?\)/g, '').trim();
  if (glossEn.has(stem)) return glossEn.get(stem);
  if (glossEn.has(e.name)) return glossEn.get(e.name);
  if (e.docs && docOwners.get(e.docs) === 1 && meta[e.docs]) return meta[e.docs].title;
  return e.name;
};
const graph = {
  nodes: ent.map((e) => ({ id: e.id, name: entityName(e), type: e.type, code: e.code || null, doc: e.docs && meta[e.docs] ? { title: meta[e.docs].title, url: prefixHref(meta[e.docs].url) } : null })),
  edges: relsAll.map((r) => ({ id: r.id, from: r.from, to: r.to, type: r.type, note: r.note || null, evidence: r.evidence && meta[r.evidence] ? { title: meta[r.evidence].title, url: prefixHref(meta[r.evidence].url) } : null })),
};
fs.writeFileSync(path.join(GEN, LANG === 'en' ? 'graph.en.json' : 'graph.json'), JSON.stringify(graph));

// ───────────────────────────── 工具库（site/src/data/tools/*.yaml → /tools-hub/） ─────────────────────────────
const toolsHub = buildToolsHub({ SITE, GEN, writeDoc, meta, warn, lang: LANG });

// ───────────────────────────── 侧栏 topics ─────────────────────────────
const sideLabel = (t) => t.replace(/（[^）]*）$/, '').replace(/\s*\([^)]*\)$/, '');
const item = (rel) => ({ label: sideLabel(meta[rel].title), link: meta[rel].url, ...(meta[rel].level === 4 ? { badge: { text: tr('规范级', 'Spec'), variant: 'note' } } : {}) });
const filesIn = (dir) => [...pages.keys()].filter((r) => path.posix.dirname(r) === dir && !r.endsWith('/README.md'));
const group = (label, dir, collapsed = false) => ({ label, collapsed, items: [{ label: '分枝概览', link: dirIndex.get(dir) }, ...filesIn(dir).map(item)] });
const subGroups = (dir, collapsed) => [...dirIndex.keys()].filter((d) => path.posix.dirname(d) === dir).sort().map((d) => group(dirLabel(d), d, collapsed));
const techDoc = (re) => [...pages.keys()].filter((r) => r.startsWith('tech-doc/') && re.test(r)).sort().map(item);
const DIR_ZH_EN = Object.fromEntries(Object.entries(DIR_LABEL).filter(([k]) => DIR_LABEL_EN[k]).map(([k, zh]) => [zh, DIR_LABEL_EN[k]]));
function navLabel(label) {
  if (LANG !== 'en' || typeof label !== 'string') return label;
  if (NAV_EN[label]) return NAV_EN[label];
  if (DIR_ZH_EN[label]) return DIR_ZH_EN[label];
  if (DIR_LABEL_EN[label]) return DIR_LABEL_EN[label];
  let m = label.match(/^实战案例（(\d+)）$/); if (m) return `Case studies (${m[1]})`;
  m = label.match(/^代码视频讲解（(\d+)）$/); if (m) return `Code videos (${m[1]})`;
  m = label.match(/^分枝概览（(\d+) 篇）$/); if (m) return `Branch overview (${m[1]} articles)`;
  m = label.match(/^(.+)（建设中）$/); if (m) return `${NAV_EN[m[1]] || DIR_ZH_EN[m[1]] || DIR_LABEL_EN[m[1]] || m[1]} (in progress)`;
  return label;
}
function locNode(node) {
  if (Array.isArray(node)) return node.map(locNode);
  if (!node || typeof node !== 'object') return node;
  const out = { ...node };
  if (typeof out.label === 'string') out.label = navLabel(out.label);
  if (out.items) out.items = locNode(out.items);
  return out;
}
const L = (label, link) => ({ label, link });
const resItems = (id) => { const r = RES[id]; return r.dir
  ? (() => { // 案例篇 ≥3 时单独成组（工具与分析仪：10~19 篇实战案例）
      const fs_ = filesIn(r.dir), cases = fs_.filter((f) => /\/\d\d-案例-/.test(f)), rest = fs_.filter((f) => !cases.includes(f));
      return cases.length >= 3
        ? [{ label: dirLabel(r.dir), items: [L('分枝概览', `/${r.dir}/`), ...rest.map(item)] }, { label: `实战案例（${cases.length}）`, items: cases.map(item) }, ...subGroups(r.dir, false)]
        : [{ label: dirLabel(r.dir), items: [L('分枝概览', `/${r.dir}/`), ...fs_.map(item)] }, ...subGroups(r.dir, false)]; })()
  : [L(`${r.label}（建设中）`, `/${r.placeholder}/`)]; };
const items = {
  guide: [L('学习路线', '/guide/learning-paths/'), ...(VIDEOS.length ? [L(`代码视频讲解（${VIDEOS.length}）`, '/videos/')] : []), L('USB 整体架构图（海报 · 壁纸）', '/posters/'), L('研究路线：虚拟 USB · 驱动 · 固件', '/guide/research/'), L('知识树总图', '/00-知识树总图/'), L('关于 USBTree', '/about/'), L('如何阅读本站', '/guide/how-to-read/'),
    { label: '项目记录', collapsed: true, items: [L('覆盖度清单', '/COVERAGE/'), L('贡献指南', '/CONTRIBUTING/'), ...filesIn('docs').map(item)] }],
  core: [group('USB 2.0 核心（树干）', '10-树干-USB核心'), group('USB 3.x / USB4', '40-枝干-高速演进')],
  classes: [{ label: '总览', items: [L('分枝概览', '/20-枝干-设备类协议/'), ...filesIn('20-枝干-设备类协议').map(item)] }, ...subGroups('20-枝干-设备类协议', true)],
  power: [group('接口与供电', '30-枝干-接口与供电')],
  ble: [{ label: '无线关联', items: [L('分枝概览', '/50-枝干-无线关联/'), ...filesIn('50-枝干-无线关联').map(item)] }, ...subGroups('50-枝干-无线关联', false)],
  robot: [group('具身机器人协议', '72-枝干-具身机器人协议')],
  platform: [group('主机侧与实现', '60-枝干-主机侧与实现'), ...subGroups('60-枝干-主机侧与实现', false), { label: '各平台 USB 栈', items: techDoc(/\/(0[7-9]|1[0-2])-/) }, { label: '虚拟 USB', items: techDoc(/\/06-/) }],
  debug: [group('调试、测试与安全', '70-枝干-调试测试与安全'),
    ...(RES.tools.dir?.startsWith('70-') ? [{ label: '工具与分析仪', items: [L(`分枝概览（${filesIn(RES.tools.dir).length} 篇）`, `/${RES.tools.dir}/`)] }] : []), { label: '可执行技能（skills）', items: [...pages.keys()].filter((r) => r.startsWith('skills/')).map((r) => ({ label: meta[r].title, link: meta[r].url })) }],
  tools: [...resItems('tools'),
    { label: '站内相关', items: [L('协议分析仪与抓包', '/70-枝干-调试测试与安全/01-协议分析仪与抓包/'), L('枚举失败排查手册', '/70-枝干-调试测试与安全/02-枚举失败排查手册/'),
      L('抓包教学样本', '/labs/captures/'), L('usbtest 产测框架', '/labs/usbtest/'), L('USB DevStudio', '/labs/devstudio/')] }],
  frameworks: [...resItems('frameworks'),
    { label: '站内相关', items: [L('libusb 与用户态访问', '/60-枝干-主机侧与实现/04-libusb与用户态访问/'), L('实战：libusb 主机程序', '/60-枝干-主机侧与实现/06-实战-libusb主机程序/'),
      L('WebUSB 与厂商自定义类', '/20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类/'), L('macOS 与 Linux 主机开发', '/60-枝干-主机侧与实现/09-macOS与Linux主机开发/'), L('usbtest 产测框架', '/labs/usbtest/')] }],
  ai: [...resItems('ai'),
    { label: '站内相关', items: [L('给 AI 用（llms.txt / ai-kb）', '/reference/for-ai/'), L('ai-kb 主题知识库', '/ai-kb/'), L('可执行技能：抓包分析', '/skills/usb-capture-analysis/'), L('可执行技能：枚举排障', '/skills/usb-enum-troubleshoot/'), L('研究路线：虚拟 USB · 驱动 · 固件', '/guide/research/'), L('usbsim 协议仿真器', '/labs/usbsim/')] }],
  spec: [L('规范可追溯知识库', '/tech-doc/'), ...techDoc(/\/0[0-5]-/)],
  labs: [L('实验室总览', '/labs/'), { label: '七个全栈实验', items: labsCfg.labs.filter((l) => l.id.startsWith('lab')).map((l) => L(labTitle[l.id], `/labs/${l.id}/`)) },
    { label: '工具链', items: labsCfg.labs.filter((l) => !l.id.startsWith('lab')).map((l) => L(labTitle[l.id], `/labs/${l.id}/`)) }],
  reference: [L('速查与参考', '/reference/'), { label: '速查卡', items: [L('全部速查卡', '/reference/cheatsheets/'), ...sheetList.map((s) => L(s.title, s.url))] },
    L('知识图谱', '/explore/graph/'), L('术语表', '/90-附录/01-术语表/'), L('规范索引', '/reference/specs/'),
    { label: '附录', items: [L('附录概览', '/90-附录/'), ...filesIn('90-附录').map(item), L('参考资料缓存索引', '/80-参考资料/')] },
    { label: '给 AI 用', items: [L('AI 接入说明', '/reference/for-ai/'), L('ai-kb 主题知识库', '/ai-kb/')] }],
};
const KNOWN_DIR = /^(10|20|30|40|50|60|72|80|90)-|^70-枝干-/;
for (const d of CONTENT_DIRS.filter((d) => !RESERVED.some((r) => r.dir === d) && !KNOWN_DIR.test(d))) {
  items.reference.splice(1, 0, { label: dirLabel(d), collapsed: true, items: [L('分枝概览', `/${d}/`), ...filesIn(d).map(item)] }, ...subGroups(d, true));
}
if (toolsHub) items.hub = toolsHub.sidebar;
for (const id of Object.keys(items)) items[id] = locNode(items[id]);
localeSidebars[LANG] = TOPICS.map((t) => ({ id: t.id, label: t.label, link: t.link, icon: t.icon, items: items[t.id] }));

// ───────────────────────────── 站点统计（首页） ─────────────────────────────
const contentRels = [...pages.keys()].filter((r) => /^\d\d-/.test(r) && !r.startsWith('80-'));
const recent = [...pages.keys()].filter((r) => lastMod[r] && !r.startsWith('docs/')).sort((a, b) => lastMod[b].localeCompare(lastMod[a])).slice(0, 6)
  .map((r) => ({ title: meta[r].title, url: meta[r].url, date: lastMod[r].slice(0, 10), section: path.posix.dirname(r) === '.' ? tr('项目', 'Project') : dirLabel(path.posix.dirname(r)) }));
localePacks[LANG] = {
  stages, recent, cheatsheets: sheetList, labsCommit: labsCfg.commit,
  videos: videosByOrder.map((v) => {
    const rel = (v.pages || []).find((r) => meta[r]);
    const g = videoGroupMeta[v.group] || {};
    const gi = videoGroupsCfg.findIndex((x) => x.id === v.group);
    const c = videoCopy(v);
    return {
      id: v.id, title: c.title, duration: mmss(v.duration), summary: c.summary,
      order: v.order || 0, group: v.group || '', groupOrder: gi < 0 ? 999 : gi, groupTitle: g.title || tr('其他', 'Other'), groupBlurb: g.blurb || '',
      articleTitle: rel ? meta[rel].title : '', articleUrl: rel ? meta[rel].url : '',
      sceneUrl: `${GH}/blob/main/videos/scenes/${v.scene}`,
    };
  }),
  topics: TOPICS.map((t) => ({ id: t.id, icon: t.icon, link: t.link, label: LANG === 'en' ? (TOPIC_EN[t.id] || t.label) : t.label, count: [...pages.keys()].filter((r) => meta[r].topic === t.id).length })),
  stats: { pages: contentRels.length, techdoc: [...pages.keys()].filter((r) => /^tech-doc\/\d\d-/.test(r)).length, entities: ent.length, relations: relsAll.length,
    specs: SPEC_LIST.length, labs: labsCfg.labs.length, cheatsheets: sheetList.length, tools: toolsHub?.stats.total || 0 },
};

}

function mergeItems(zhItems, enItems) {
  if (!Array.isArray(zhItems)) return [];
  return zhItems.map((it, i) => {
    const en = (enItems || [])[i] || {};
    const out = { ...it };
    if (typeof en.label === 'string' && en.label !== it.label) out.translations = { en: en.label };
    if (it.badge || en.badge) {
      const zt = typeof it.badge?.text === 'string' ? it.badge.text : it.badge?.text?.['zh-CN'];
      const et = typeof en.badge?.text === 'string' ? en.badge.text : en.badge?.text?.en;
      if (zt || et) out.badge = { variant: (it.badge || en.badge).variant || 'note', text: { 'zh-CN': zt || et, en: et || zt } };
    }
    if (it.items || en.items) out.items = mergeItems(it.items, en.items);
    return out;
  });
}
emit('zh');
emit('en');
{
  const enById = Object.fromEntries((localeSidebars.en || []).map((t) => [t.id, t]));
  const topics = (localeSidebars.zh || []).map((t) => {
    const { items, label, ...rest } = t;
    return { ...rest, label: { 'zh-CN': label, en: TOPIC_EN[t.id] || label }, items: mergeItems(items, enById[t.id]?.items) };
  });
  fs.writeFileSync(path.join(GEN, 'topics.json'), JSON.stringify({ topics, exclude: ['/'] }, null, 1));
  const stats = (localePacks.zh || localePacks.en || {}).stats || {};
  fs.writeFileSync(path.join(GEN, 'site-data.json'), JSON.stringify({ stats, zh: localePacks.zh, en: localePacks.en }, null, 1));
}


const buildInfo = writeBuildInfo(ROOT, GEN, path.join(SITE, 'public'));
if (warn.length) { console.warn(`prepare: ${warn.length} 条提示`); for (const w of warn) console.warn('  · ' + w); }
console.log(`prepare: ${pages.size} 篇正文 → ${OUT}`);
console.log(`prepare: 构建标记 ${buildInfo.sha} ${buildInfo.time}`);
if (process.argv.includes('--strict') && warn.some((w) => /断链|不存在|未找到/.test(w))) process.exit(1);
