#!/usr/bin/env node
// 学习中心数据：在 prepare.mjs 之后运行。
// 读 data/learn/{curriculum,cards}.yaml 与 quiz/*.yaml → 校验 → 写 src/generated/learn.json；
// 并对 prepare.mjs 生成的 topics.json 做两处增量：①插入「学习中心」主题 ②给目录链接加难度 data-lv（侧栏显示 L1–L4 色点）。
// 不改 prepare.mjs，便于与其他分支合并。出处片段的严格校验在 tools/check_learn.py（validate.sh 第 12 项）。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import YAML from 'yaml';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(SITE, '..');
const DATA = path.join(SITE, 'data/learn');
const DOCS = path.join(SITE, 'src/content/docs');
const GEN = path.join(SITE, 'src/generated');
const GH = 'https://github.com/tangjianfang/USBTree/blob/main';
const die = (msg) => { console.error(`prepare-learn: ${msg}`); process.exit(1); };
const readY = (f) => YAML.parse(fs.readFileSync(f, 'utf8'));

// 1) 已生成文档：源文件相对路径 → 站内 URL / 标题 / 难度 / 时长
const pages = new Map();
const titleEn = new Map();
const walk = (d, english = false) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
  const p = path.join(d, e.name);
  if (e.isDirectory()) {
    if (!english && d === DOCS && e.name === 'en') { walk(p, true); continue; }
    walk(p, english);
  } else if (/\.mdx?$/.test(e.name)) {
    const m = fs.readFileSync(p, 'utf8').match(/^---\n([\s\S]*?)\n---/);
    if (!m) continue;
    let fm; try { fm = YAML.parse(m[1]); } catch { continue; }
    if (!fm?.source || fm.slug === undefined) continue;
    if (english) { if (fm.title) titleEn.set(fm.source, fm.title); continue; }
    pages.set(fm.source, { url: fm.slug === '' ? '/' : `/${fm.slug}/`, title: fm.title, level: fm.level ?? null, minutes: fm.readingMinutes ?? null });
  }
} };
walk(DOCS);
const pageOf = (rel) => pages.get(rel) ?? (rel === 'README.md' ? { url: '/about/', title: '关于 USBTree' } : null);

// 2) 课程体系
const cur = readY(path.join(DATA, 'curriculum.yaml'));
const mods = new Map(cur.modules.map((m) => [m.id, m]));
const lessonIndex = {};
const modules = cur.modules.map((m) => {
  const lessons = m.lessons.map((rel) => {
    const pg = pageOf(rel);
    if (!pg) die(`模块 ${m.id} 的课 ${rel} 没有对应的站内页面`);
    (lessonIndex[pg.url] ??= []).push(m.id);
    return { id: rel, url: pg.url, title: pg.title, titleEn: titleEn.get(rel) || undefined, level: pg.level, minutes: pg.minutes };
  });
  for (const p of m.prereqs ?? []) if (!mods.has(p)) die(`模块 ${m.id} 的前置 ${p} 不存在`);
  return { id: m.id, category: m.category, stage: m.stage, title: m.title, goal: m.goal, prereqs: m.prereqs ?? [], lessons };
});

// 3) 题库与记忆卡（出处转站内链接）
const srcLink = (rel) => { const pg = pageOf(rel); return pg ? { url: pg.url, title: pg.title, titleEn: titleEn.get(rel) || undefined } : { url: `${GH}/${encodeURI(rel)}`, title: rel.split('/').pop().replace(/\.md$/, '') }; };
const enQuiz = new Map();
const enQuizDir = path.join(ROOT, 'i18n/en/learn/quiz');
if (fs.existsSync(enQuizDir)) {
  for (const f of fs.readdirSync(enQuizDir).filter((x) => x.endsWith('.yaml')).sort()) {
    for (const q of readY(path.join(enQuizDir, f)).questions ?? []) if (q?.id) enQuiz.set(q.id, q);
  }
}
const questions = [];
for (const f of fs.readdirSync(path.join(DATA, 'quiz')).filter((x) => x.endsWith('.yaml')).sort()) {
  for (const q of readY(path.join(DATA, 'quiz', f)).questions ?? []) {
    if (!mods.has(q.m)) die(`题 ${q.id} 的模块 ${q.m} 不存在`);
    const o = { id: q.id, m: q.m, type: q.type, q: q.q, explain: q.explain, src: srcLink(q.src) };
    if (q.options) o.options = q.options.map(String);
    if (q.items) o.items = q.items.map(String);
    if (q.type !== 'order') o.answer = q.answer;
    if (q.see) o.see = srcLink(q.see);
    const eq = enQuiz.get(q.id);
    if (eq?.q) o.qEn = String(eq.q);
    if (eq?.explain) o.explainEn = String(eq.explain);
    if (eq?.options) o.optionsEn = eq.options.map(String);
    if (eq?.items) o.itemsEn = eq.items.map(String);
    questions.push(o);
  }
}
const cardsDoc = fs.existsSync(path.join(DATA, 'cards.yaml')) ? readY(path.join(DATA, 'cards.yaml')) : { cards: [] };
const enCards = new Map();
const enCardsFile = path.join(ROOT, 'i18n/en/learn/cards.yaml');
if (fs.existsSync(enCardsFile)) for (const c of readY(enCardsFile).cards ?? []) if (c?.id) enCards.set(c.id, c);
const cards = cardsDoc.cards.map((c) => {
  const ec = enCards.get(c.id);
  return { id: c.id, m: c.m, front: String(c.front), back: String(c.back), frontEn: ec?.front ? String(ec.front) : undefined, backEn: ec?.back ? String(ec.back) : undefined, src: srcLink(c.src) };
});
const enModsFile = path.join(ROOT, 'i18n/en/learn/modules.yaml');
const enMods = fs.existsSync(enModsFile) ? readY(enModsFile) || {} : {};
for (const m of modules) {
  const em = enMods[m.id];
  if (em?.title) m.titleEn = String(em.title);
  if (em?.goal) m.goalEn = String(em.goal);
}
const ids = new Set();
for (const x of [...questions, ...cards]) { if (ids.has(x.id)) die(`id 重复：${x.id}`); ids.add(x.id); }
for (const m of modules) {
  m.q = questions.filter((q) => q.m === m.id).length;
  m.c = cards.filter((c) => c.m === m.id).length;
  m.minutes = m.lessons.reduce((a, l) => a + (l.minutes || 0), 0);
}

// 3b) 界面文案（中 / EN）：strings 原样 + 路径 / 分类 / 阶段（中文取自课程体系，英文取自 i18n.yaml）
const I = readY(path.join(DATA, 'i18n.yaml'));
const i18n = {};
for (const [k, v] of Object.entries(I.strings)) { if (!v?.zh || !v?.en) die(`i18n ${k} 缺少 zh 或 en`); i18n[k] = { zh: String(v.zh), en: String(v.en) }; }
const need = (k, zh, en) => { if (!en) die(`i18n.yaml 缺少英文：${k}`); i18n[k] = { zh: String(zh), en: String(en) }; };
for (const t of cur.tracks) { need(`track.${t.id}.title`, t.title, I.tracks?.[t.id]?.title); need(`track.${t.id}.desc`, t.desc, I.tracks?.[t.id]?.desc); }
for (const c of cur.categories) { need(`cat.${c.id}`, c.label, I.categories?.[c.id]?.label); need(`cat.${c.id}.desc`, c.desc, I.categories?.[c.id]?.desc); }
for (const [n, st] of Object.entries(cur.stages)) { need(`stage.${n}`, st.label, I.stages?.[n]?.label); need(`stage.${n}.desc`, st.desc, I.stages?.[n]?.desc); }

// 4) 写 learn.json（页面结构） + 题库单独写（/learn/bank.json 端点读取）
const learn = {
  stages: cur.stages, categories: cur.categories, modules, tracks: cur.tracks, lessonIndex, i18n,
  totals: { modules: modules.length, questions: questions.length, cards: cards.length, lessons: Object.keys(lessonIndex).length },
};
fs.writeFileSync(path.join(GEN, 'learn.json'), JSON.stringify(learn));
fs.writeFileSync(path.join(GEN, 'learn-bank.json'), JSON.stringify({ questions, cards }));

// 5) topics.json：插入「学习中心」主题 + 目录链接难度标记 + 主题分组
const tp = path.join(GEN, 'topics.json');
const topics = JSON.parse(fs.readFileSync(tp, 'utf8'));
const levelByUrl = new Map([...pages.values()].map((p) => [p.url, p.level]));
const mark = (items) => items.map((it) => {
  if (it.items) return { ...it, items: mark(it.items) };
  const lv = levelByUrl.get(it.link);
  return lv ? { ...it, attrs: { ...(it.attrs || {}), 'data-lv': String(lv) } } : it;
});
topics.topics = topics.topics.filter((t) => t.id !== 'learn').map((t) => ({ ...t, items: mark(t.items) }));
const bi = (zh, en, extra = {}) => ({ label: zh, ...(en && en !== zh ? { translations: { en } } : {}), ...extra });
const nav = (key, extra = {}) => bi(i18n[key].zh, i18n[key].en, extra);
const learnTopic = {
  id: 'learn', label: { 'zh-CN': '学习中心', en: 'Learn' }, icon: 'open-book', link: '/learn/',
  items: [
    nav('nav.dashboard', { link: '/learn/' }),
    nav('nav.paths', { collapsed: false, items: cur.tracks.map((t) => bi(t.title, i18n[`track.${t.id}.title`].en, { link: `/learn/path/${t.id}/` })) }),
    nav('nav.map', { link: '/learn/map/' }),
    nav('nav.drill', { collapsed: false, items: [
      nav('nav.practice', { link: '/learn/practice/' }),
      nav('nav.test', { link: '/learn/test/' }),
      nav('nav.review', { link: '/learn/review/' }),
      nav('nav.mistakes', { link: '/learn/mistakes/' }),
      nav('nav.cards', { link: '/learn/cards/' }),
    ] }),
    nav('nav.me', { link: '/learn/me/' }),
    bi('配套资源', 'Related', { collapsed: true, items: [
      bi('代码视频讲解', 'Code videos', { link: '/videos/' }),
      bi('USB 整体架构图（海报 · 壁纸）', 'USB architecture posters', { link: '/posters/' }),
      bi('开发工具库', 'Tool catalog', { link: '/tools-hub/' }),
    ] }),
    nav('nav.modules', { collapsed: true, items: cur.categories.map((c) => ({
      ...bi(c.label, i18n[`cat.${c.id}`].en, { collapsed: true }),
      items: modules.filter((m) => m.category === c.id).map((m) => bi(m.title, m.titleEn, { link: `/learn/module/${m.id}/`, attrs: { 'data-lv': String(m.stage) } })),
    })) }),
  ],
};
topics.topics.unshift(learnTopic);
fs.writeFileSync(tp, JSON.stringify(topics, null, 1));
console.log(`prepare-learn: ${modules.length} 个模块 · ${cur.tracks.length} 条路径 · ${questions.length} 道题 · ${cards.length} 张记忆卡 · 覆盖 ${learn.totals.lessons} 篇文章`);
