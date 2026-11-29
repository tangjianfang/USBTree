// 首页 / 学习看板：用无缓存的 /version.json 判断眼前这份 HTML 是不是最新部署。
// iPhone Safari 会把带 max-age 的文档留很久，返回页面时还可能直接从往返缓存恢复。
// 所以：fetch 用 cache:'no-store'，再加一次性查询参数（边缘缓存按完整 URL 分开存）；
// pageshow(persisted) 和重新可见时再核一次。核对失败只改状态文案，不藏时间和版本。
import { judgeFreshness } from '../lib/build-fresh.mjs';

const LANG_KEY = 'usbtree.learn.lang';
type Lang = 'zh' | 'en';
type Copy = {
  updated: string; version: string; checking: string; current: string;
  stale: string; unknown: string; refresh: string;
};

function langOf(el: HTMLElement): Lang {
  const page = el.dataset.locale;
  if (page === 'en' || page === 'zh') return page;
  if (!el.closest('.learn')) return 'zh';
  try { return localStorage.getItem(LANG_KEY) === 'en' ? 'en' : 'zh'; } catch { return 'zh'; }
}

function copyOf(el: HTMLElement): Copy {
  const all = JSON.parse(el.dataset.copy || '{}') as { zh?: Copy; en?: Copy };
  return all[langOf(el)] || all.zh!;
}

function paint(el: HTMLElement) {
  const c = copyOf(el);
  const set = (key: string, text: string) => {
    const n = el.querySelector<HTMLElement>(`[data-bs="${key}"]`);
    if (n) n.textContent = text;
  };
  set('updated', c.updated);
  set('version', c.version);
  const fresh = el.querySelector<HTMLElement>('[data-build-fresh]');
  const btn = el.querySelector<HTMLButtonElement>('[data-build-refresh]');
  if (btn) btn.textContent = c.refresh;
  const state = fresh?.dataset.state || '';
  if (!fresh || !state || state === 'idle') return;
  const remote = fresh.dataset.remoteSha || '';
  fresh.textContent = state === 'stale' ? c.stale.replace('{sha}', remote) : c[state as keyof Copy] || '';
}

async function check(el: HTMLElement, force: boolean) {
  const now = Date.now();
  const prev = Number(el.dataset.checkedAt || 0);
  if (!force && prev && now - prev < 15000) return;
  if (el.dataset.inflight === '1') return;
  el.dataset.inflight = '1';
  el.dataset.checkedAt = String(now);
  const fresh = el.querySelector<HTMLElement>('[data-build-fresh]');
  const btn = el.querySelector<HTMLButtonElement>('[data-build-refresh]');
  const show = (state: string, remoteSha = '') => {
    if (!fresh) return;
    fresh.dataset.state = state;
    if (remoteSha) fresh.dataset.remoteSha = remoteSha;
    else delete fresh.dataset.remoteSha;
    fresh.hidden = false;
    if (btn) btn.hidden = state !== 'stale';
    paint(el);
  };
  if (fresh && (!fresh.dataset.state || fresh.dataset.state === 'idle')) show('checking');
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 8000);
  try {
    const res = await fetch(`/version.json?t=${Date.now()}`, {
      cache: 'no-store',
      headers: { Accept: 'application/json' },
      signal: ctrl.signal,
    });
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    const judged = judgeFreshness(el.dataset.sha || '', data);
    show(judged.state, judged.remoteSha || '');
  } catch {
    show('unknown');
  } finally {
    clearTimeout(timer);
    el.dataset.inflight = '0';
  }
}

function bind(el: HTMLElement) {
  if (el.dataset.bound === '1') return;
  el.dataset.bound = '1';
  paint(el);
  el.querySelector<HTMLButtonElement>('[data-build-refresh]')?.addEventListener('click', () => {
    const u = new URL(location.href);
    u.searchParams.set('refresh', String(Date.now()));
    location.replace(u.toString());
  });
  void check(el, true);
}

function stripRefreshParam() {
  const u = new URL(location.href);
  if (!u.searchParams.has('refresh')) return;
  u.searchParams.delete('refresh');
  history.replaceState(null, '', u.pathname + u.search + u.hash);
}

let started = false;
export function bootBuildStamps() {
  if (started || typeof document === 'undefined') return;
  started = true;
  stripRefreshParam();
  const all = () => document.querySelectorAll<HTMLElement>('[data-build-stamp]');
  all().forEach(bind);
  window.addEventListener('pageshow', (ev) => {
    if ((ev as PageTransitionEvent).persisted) all().forEach((el) => { void check(el, true); });
  });
  window.addEventListener('learn:lang', () => all().forEach(paint));
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') all().forEach((el) => { void check(el, false); });
  });
}
