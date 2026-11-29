// USBTree 学习中心 · 客户端引擎（无依赖）
// 借鉴 行知学 ws-store：事件溯源（只追加事件，所有视图都是投影）、导出 / 合并导入（按事件 id 去重）、
// 艾宾浩斯阶梯 + 温和 SM-2 的间隔复习、错题本「连续答对 3 次自动移出」。状态只存在本机 localStorage。
export const KEY = 'usbtree.learn.v1';
export const LADDER = [1, 2, 4, 7, 15, 30, 60]; // 连续答对第 n 次后的间隔（天）
export const DAILY_GOAL = 20;
const DAY = 86400000;

export type Ev = { i: string; t: string; at: number; id?: string; ok?: boolean; q?: number; ms?: number; m?: string; d?: any };
export type Item = { n: number; ok: number; streak: number; reps: number; ef: number; iv: number; due: number; last: number; lastOk: boolean };
export type Data = {
  modules: any[]; tracks: any[]; categories: any[]; stages: Record<string, any>; lessonIndex: Record<string, string[]>; totals: any;
};

let cache: { events: Ev[] } | null = null;
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);

export function load(): { events: Ev[] } {
  if (cache) return cache;
  try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); cache = s && Array.isArray(s.events) ? s : { events: [] }; }
  catch { cache = { events: [] }; }
  return cache!;
}
function save() {
  const s = load();
  if (s.events.length > 30000) s.events = s.events.slice(-30000);
  try { localStorage.setItem(KEY, JSON.stringify({ v: 1, events: s.events })); } catch { /* 存储满或隐私模式 */ }
  proj = null;
  window.dispatchEvent(new CustomEvent('learn:change'));
}
export function emit(t: string, extra: Partial<Ev> = {}) { load().events.push({ i: uid(), t, at: Date.now(), ...extra }); save(); }

// ── 调度：艾宾浩斯阶梯 + SM-2 难度因子 ──
export function schedule(it: Item, q: number, now: number) {
  if (q < 3) { it.reps = 0; it.iv = 1; }
  else { it.reps += 1; it.iv = LADDER[it.reps - 1] ?? Math.round(it.iv * it.ef); }
  it.ef = Math.max(1.3, it.ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)));
  it.due = now + it.iv * DAY;
}
export const quality = (ok: boolean, ms: number) => (ok ? (ms < 20000 ? 5 : 4) : 2);

// ── 投影 ──
export type Proj = {
  read: Set<string>; master: Set<string>; items: Map<string, Item>; mistakes: Map<string, number>;
  days: Map<string, number>; sessions: Ev[]; recent: Ev[]; pref: Record<string, any>;
};
let proj: Proj | null = null;
export const dayKey = (t: number) => { const d = new Date(t); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
export function project(): Proj {
  if (proj) return proj;
  const p: Proj = { read: new Set(), master: new Set(), items: new Map(), mistakes: new Map(), days: new Map(), sessions: [], recent: [], pref: {} };
  for (const e of load().events) {
    switch (e.t) {
      case 'read': p.read.add(e.id!); break;
      case 'unread': p.read.delete(e.id!); p.master.delete(e.id!); break;
      case 'master': p.master.add(e.id!); p.read.add(e.id!); break;
      case 'unmaster': p.master.delete(e.id!); break;
      case 'ans': case 'card': {
        let it = p.items.get(e.id!);
        if (!it) { it = { n: 0, ok: 0, streak: 0, reps: 0, ef: 2.5, iv: 0, due: 0, last: 0, lastOk: false }; p.items.set(e.id!, it); }
        it.n++; if (e.ok) { it.ok++; it.streak++; } else it.streak = 0;
        it.last = e.at; it.lastOk = !!e.ok;
        schedule(it, e.q ?? quality(!!e.ok, e.ms ?? 30000), e.at);
        if (e.t === 'ans') {
          if (!e.ok) p.mistakes.set(e.id!, e.at);
          else if (it.streak >= 3) p.mistakes.delete(e.id!);
          p.days.set(dayKey(e.at), (p.days.get(dayKey(e.at)) || 0) + 1);
        } else p.days.set(dayKey(e.at), (p.days.get(dayKey(e.at)) || 0) + 1);
        break;
      }
      case 'unmistake': p.mistakes.delete(e.id!); break;
      case 'session': p.sessions.push(e); break;
      case 'pref': Object.assign(p.pref, e.d || {}); break;
    }
    if (['read', 'master', 'session'].includes(e.t)) {
      p.recent.push(e);
      if (e.t !== 'session') p.days.set(dayKey(e.at), p.days.get(dayKey(e.at)) || 0);
    }
  }
  p.recent = p.recent.slice(-12).reverse();
  return (proj = p);
}

// ── 掌握度 ──
export const itemScore = (it?: Item) => (!it || !it.lastOk ? 0 : it.streak >= 2 ? 1 : 0.6);
export function moduleStat(m: any, bank?: { qByM: Map<string, string[]> }) {
  const p = project();
  const lessons = m.lessons.map((l: any) => l.url);
  const readN = lessons.filter((u: string) => p.read.has(u)).length;
  const r = lessons.length ? readN / lessons.length : 0;
  const ids: string[] = bank?.qByM.get(m.id) ?? [];
  let s = 0, tried = 0;
  for (const id of ids) { const it = p.items.get(id); if (it) tried++; s += itemScore(it); }
  const quiz = ids.length ? s / ids.length : r;
  const mastery = Math.round(100 * (0.4 * r + 0.6 * quiz));
  return { readN, lessons: lessons.length, tried, total: ids.length, mastery, stars: mastery >= 90 ? 3 : mastery >= 70 ? 2 : mastery >= 40 ? 1 : 0, started: readN > 0 || tried > 0 };
}
export type NodeState = 'done' | 'doing' | 'open' | 'locked';
export function moduleStates(data: Data, bank: { qByM: Map<string, string[]> }) {
  const stats = new Map<string, ReturnType<typeof moduleStat>>();
  for (const m of data.modules) stats.set(m.id, moduleStat(m, bank));
  const states = new Map<string, NodeState>();
  for (const m of data.modules) {
    const st = stats.get(m.id)!;
    const pre = m.prereqs.every((x: string) => (stats.get(x)?.stars ?? 0) >= 1);
    states.set(m.id, st.stars >= 2 ? 'done' : st.started ? 'doing' : pre ? 'open' : 'locked');
  }
  return { stats, states };
}
/** 路径上的推荐节点：第一个未达 ★★ 且前置已过关的模块；都没有则第一个未完成的模块 */
export function recommend(track: any, states: Map<string, NodeState>) {
  return track.modules.find((id: string) => states.get(id) === 'doing') ?? track.modules.find((id: string) => states.get(id) === 'open') ?? track.modules.find((id: string) => states.get(id) !== 'done') ?? null;
}

export function streak(p = project()) {
  let n = 0; const t = Date.now();
  if (!p.days.has(dayKey(t))) { if (!p.days.has(dayKey(t - DAY))) return 0; }
  for (let d = p.days.has(dayKey(t)) ? 0 : 1; p.days.has(dayKey(t - d * DAY)); d++) n++;
  return n;
}
export const todayCount = (p = project()) => p.days.get(dayKey(Date.now())) || 0;
export function dueIds(p = project(), now = Date.now()) { return [...p.items.entries()].filter(([, it]) => it.due <= now).sort((a, b) => a[1].due - b[1].due).map(([id]) => id); }

// ── 题库 ──
let bankP: Promise<any> | null = null;
export function bank(): Promise<{ questions: any[]; cards: any[]; byId: Map<string, any>; qByM: Map<string, string[]> }> {
  return (bankP ??= fetch('/learn/bank.json').then((r) => r.json()).then((b) => {
    const byId = new Map<string, any>(); const qByM = new Map<string, string[]>();
    for (const x of [...b.questions, ...b.cards.map((c: any) => ({ ...c, type: 'card' }))]) {
      byId.set(x.id, x); if (!qByM.has(x.m)) qByM.set(x.m, []); qByM.get(x.m)!.push(x.id);
    }
    return { ...b, byId, qByM };
  }));
}
export function data(): Data { return JSON.parse(document.getElementById('learn-data')!.textContent!); }

// ── 导出 / 导入 ──
export function exportJSON() { return JSON.stringify({ app: 'usbtree-learn', v: 1, exportedAt: new Date().toISOString(), events: load().events }, null, 0); }
export function importMerge(text: string) {
  const o = JSON.parse(text);
  if (!o || !Array.isArray(o.events)) throw new Error('不是 USBTree 学习记录文件');
  const s = load(); const have = new Set(s.events.map((e) => e.i)); let n = 0;
  for (const e of o.events) if (e && e.i && e.t && typeof e.at === 'number' && !have.has(e.i)) { s.events.push(e); n++; }
  s.events.sort((a, b) => a.at - b.at); save(); return n;
}
export function reset() { load().events = []; save(); }

// ── 小工具 ──
export const shuffle = <T,>(a: T[]) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
export const esc = (s: unknown) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));
/** 题干里的 `code` 渲染为 <code> */
export const rich = (s: unknown) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
export const starStr = (n: number) => '★'.repeat(n) + '☆'.repeat(3 - n);
export const ago = (t: number) => { const s = (Date.now() - t) / 1000; return s < 60 ? '刚刚' : s < 3600 ? `${Math.floor(s / 60)} 分钟前` : s < 86400 ? `${Math.floor(s / 3600)} 小时前` : `${Math.floor(s / 86400)} 天前`; };
export const currentPath = () => decodeURI(location.pathname);
