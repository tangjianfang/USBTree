// 看板 / 路径 / 知识体系 / 模块页的客户端投影：把本机学习记录映射到服务端渲染好的节点上
import { t } from './i18n';
import { isEnPath, pickTitle, withLocale } from './locale';
import { data, bank, project, moduleStates, recommend, streak, todayCount, dueIds, emit, esc, starStr, ago, DAILY_GOAL } from './engine';

const SL = (s: string) => t(`state.${s}`);
/** 写入可切换语言的文案：记下键与参数，语言切换时 apply() 会重算 */
const setT = (el: Element | null, k: string, v?: Record<string, unknown>) => { if (!el) return; const h = el as HTMLElement; h.dataset.i18n = k; if (v) h.dataset.i18nVars = JSON.stringify(v); else delete h.dataset.i18nVars; h.textContent = t(k, v); };

export async function hydrate() {
  const en = isEnPath(location.pathname);
  const go = (href: string) => withLocale(en, href);
  const d = data(); const b = await bank(); const p = project();
  const { stats, states } = moduleStates(d, b);
  const M = new Map(d.modules.map((m: any) => [m.id, m]));
  const pref = p.pref.track && d.tracks.some((t: any) => t.id === p.pref.track) ? p.pref.track : 'general';

  // 路径树节点
  for (const tree of document.querySelectorAll<HTMLElement>('.ptree')) {
    const track = d.tracks.find((t: any) => t.id === tree.dataset.track);
    const rec = recommend(track, states);
    for (const li of tree.querySelectorAll<HTMLElement>('.pnode')) {
      const id = li.dataset.mod!; const st = stats.get(id)!; const s = states.get(id)!;
      li.dataset.state = s; li.classList.toggle('rec', id === rec);
      (li.querySelector('.pn-bar i') as HTMLElement).style.width = `${st.mastery}%`;
      li.querySelector('.pn-stars')!.textContent = starStr(st.stars);
      li.querySelector('.pn-state')!.textContent = id === rec ? (s === 'doing' ? `${t('state.next')} · ${st.mastery}%` : t('state.next')) : s === 'doing' ? `${SL(s)} ${st.mastery}%` : s === 'locked' ? t('state.lockedShort') : SL(s);
      const dot = li.querySelector('.pn-dot span'); if (dot && s === 'done') dot.textContent = '✓';
      li.querySelector('.pn-link')!.setAttribute('aria-label', `${pickTitle(en, M.get(id))}: ${SL(s)}, ${st.mastery}%, ${st.stars}★${id === rec ? ' · ' + t('state.next') : ''}`);
      for (const l of li.querySelectorAll<HTMLElement>('[data-lesson]')) {
        const u = l.dataset.lesson!; const mk = l.querySelector('.ls-mark')!;
        mk.textContent = p.master.has(u) ? '★' : p.read.has(u) ? '✓' : '○'; l.dataset.read = p.master.has(u) ? 'master' : p.read.has(u) ? 'read' : '';
      }
    }
  }
  // 路径卡（进度汇总）
  const trackPct = (t: any) => Math.round(t.modules.reduce((a: number, id: string) => a + stats.get(id)!.mastery, 0) / t.modules.length);
  for (const el of document.querySelectorAll<HTMLElement>('[data-track-pct]')) {
    const t = d.tracks.find((x: any) => x.id === el.dataset.trackPct); const pct = trackPct(t);
    el.querySelectorAll<HTMLElement>('.tp-bar i').forEach((i) => (i.style.width = `${pct}%`));
    el.querySelectorAll('.tp-num').forEach((n) => (n.textContent = `${pct}%`));
    el.querySelectorAll('.tp-done').forEach((n) => setT(n, 'path.stops', { d: t.modules.filter((id: string) => states.get(id) === 'done').length, n: t.modules.length }));
  }
  // 分类掌握
  for (const el of document.querySelectorAll<HTMLElement>('[data-cat]')) {
    const ms = d.modules.filter((m: any) => m.category === el.dataset.cat);
    const pct = Math.round(ms.reduce((a: number, m: any) => a + stats.get(m.id)!.mastery, 0) / ms.length);
    (el.querySelector('.tp-bar i') as HTMLElement | null)?.style.setProperty('width', `${pct}%`);
    el.querySelectorAll('.tp-num').forEach((n) => (n.textContent = `${pct}%`));
  }
  // 知识体系格子 / 模块链接
  for (const el of document.querySelectorAll<HTMLElement>('[data-node]')) {
    const id = el.dataset.node!; const st = stats.get(id)!; const s = states.get(id)!;
    el.dataset.state = s; el.querySelectorAll('.nd-stars').forEach((n) => (n.textContent = starStr(st.stars)));
    el.querySelectorAll<HTMLElement>('.nd-bar i').forEach((n) => (n.style.width = `${st.mastery}%`));
    el.querySelectorAll('.nd-pct').forEach((n) => (n.textContent = `${st.mastery}%`));
    el.title = `${SL(s)} · ${st.mastery}%`;
  }

  // 看板统计
  const all = d.modules.reduce((a: number, m: any) => a + stats.get(m.id)!.mastery, 0) / d.modules.length;
  const due = dueIds(p).length; const today = todayCount(p);
  const set = (k: string, v: string) => document.querySelectorAll(`[data-k="${k}"]`).forEach((n) => (n.textContent = v));
  set('mastery', `${Math.round(all)}%`); set('streak', String(streak(p))); set('today', String(today)); set('due', String(due));
  set('mistakes', String(p.mistakes.size)); set('read', String(p.read.size)); set('seen', String(p.items.size));
  set('mods-done', String([...states.values()].filter((s) => s === 'done').length));
  document.querySelectorAll<HTMLElement>('.ring').forEach((r) => r.style.setProperty('--p', String(Math.min(1, today / DAILY_GOAL))));
  document.querySelectorAll('[data-dyn="due"]').forEach((n) => setT(n, 'tool.review.d', { n: due }));
  document.querySelectorAll('[data-dyn="mistakes"]').forEach((n) => setT(n, 'tool.mistakes.d', { n: p.mistakes.size }));
  document.querySelectorAll<HTMLElement>('[data-show-if-due]').forEach((n) => (n.hidden = due === 0 || due >= 5));

  // 路径切换（看板）
  const sw = document.querySelector<HTMLElement>('.track-switch');
  if (sw) {
    const pick = (id: string) => {
      sw.querySelectorAll<HTMLElement>('[data-pick]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.pick === id)));
      document.querySelectorAll<HTMLElement>('.dash-tree [data-track-panel]').forEach((x) => (x.hidden = x.dataset.trackPanel !== id));
    };
    pick(pref);
    sw.onclick = (e) => { const b = (e.target as HTMLElement).closest<HTMLElement>('[data-pick]'); if (!b) return; pick(b.dataset.pick!); emit('pref', { d: { track: b.dataset.pick } }); };
  }

  // 今日到站：只给一个主操作
  const next = document.querySelector<HTMLElement>('.today');
  if (next) {
    const track = d.tracks.find((t: any) => t.id === pref);
    const recId = recommend(track, states); const m = recId ? M.get(recId) : null;
    const tt = next.querySelector('.today-title'), ts = next.querySelector('.today-sub'); let href = '', cta = '';
    const tr = t(`track.${track.id}.title`);
    if (due >= 5) { setT(tt, 'today.review.title', { n: due }); setT(ts, 'today.review.sub'); href = go('/learn/review/'); cta = 'cta.review'; }
    else if (m) {
      const unread = m.lessons.find((l: any) => !p.read.has(l.url)); const st = stats.get(m.id)!;
      if (unread) { setT(tt, 'today.read.title', { t: pickTitle(en, unread) }); setT(ts, 'today.read.sub', { track: tr, m: pickTitle(en, m), r: st.readN, n: st.lessons }); href = go(unread.url); cta = 'cta.read'; }
      else { setT(tt, 'today.practice.title', { m: pickTitle(en, m) }); setT(ts, 'today.practice.sub', { p: st.mastery }); href = go(`/learn/practice/?m=${m.id}`); cta = 'cta.practice'; }
    } else { setT(tt, 'today.done.title', { track: tr }); setT(ts, 'today.done.sub'); href = go('/learn/test/'); cta = 'cta.test'; }
    const a = next.querySelector<HTMLAnchorElement>('.today-cta')!; a.href = href; setT(a.querySelector('.cta-t'), cta);
  }

  // 最近活动
  const rec = document.querySelector('.recent');
  if (rec) {
    const lessonTitle = new Map<string, string>(); for (const m of d.modules) for (const l of m.lessons) lessonTitle.set(l.url, pickTitle(en, l));
    const items = p.recent.slice(0, 6).map((e) => {
      if (e.t === 'session') return `<li><span>${e.d.kind === 'test' ? '📝' : e.d.kind === 'review' ? '🔁' : '✏️'} ${esc(e.d.title)} · ${e.d.ok}/${e.d.n}</span><time>${ago(e.at)}</time></li>`;
      return `<li><span>${e.t === 'master' ? t('recent.master') : t('recent.read')} <a href="${go(String(e.id))}">${esc(lessonTitle.get(e.id!) ?? e.id)}</a></span><time>${ago(e.at)}</time></li>`;
    });
    rec.innerHTML = items.length ? items.join('') : `<li class="muted">${t('recent.empty')}</li>`;
  }

  // 模块页课程勾选
  for (const btn of document.querySelectorAll<HTMLElement>('[data-mark]')) {
    const u = btn.dataset.url!; const kind = btn.dataset.mark!;
    const on = kind === 'read' ? p.read.has(u) : p.master.has(u);
    btn.setAttribute('aria-pressed', String(on));
    btn.onclick = () => { emit(on ? (kind === 'read' ? 'unread' : 'unmaster') : kind, { id: u }); };
  }
}

export function boot() {
  const run = () => hydrate().catch((e) => console.error(e));
  run(); window.addEventListener('learn:change', run); window.addEventListener('learn:lang', run);
  window.addEventListener('storage', (e) => { if (e.key === 'usbtree.learn.v1') location.reload(); });
}
