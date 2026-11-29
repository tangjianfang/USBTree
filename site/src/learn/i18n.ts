// 学习中心界面语言跟页面 URL：/en/learn 为英文，/learn 为中文。两套偏好键一起写，和全站开关一致。
export const LANGS = ['zh', 'en'] as const;
export type Lang = (typeof LANGS)[number];
const KEY = 'usbtree.learn.lang';
const SITE_KEY = 'usbtree.lang';
let dict: Record<string, Record<string, string>> | null = null;
const D = () => (dict ??= JSON.parse(document.getElementById('learn-data')?.textContent || '{}').i18n || {});

export function lang(): Lang {
  const p = location.pathname;
  if (p === '/en' || p.startsWith('/en/')) return 'en';
  if (p.startsWith('/learn')) return 'zh';
  try { const v = localStorage.getItem(KEY); return v === 'en' ? 'en' : 'zh'; } catch { return 'zh'; }
}
export function t(k: string, v?: Record<string, unknown>) {
  const e = D()[k]; let s = e ? e[lang()] ?? e.zh : k;
  for (const [a, b] of Object.entries(v || {})) s = s.split(`{${a}}`).join(typeof b === 'string' && b.startsWith('@') ? t(b.slice(1)) : String(b)); // @键 = 嵌套引用
  return s;
}
function swap(l: Lang) {
  const p = location.pathname;
  const bare = p === '/en' || p === '/en/' ? '/' : p.startsWith('/en/') ? p.slice(3) : p;
  const next = l === 'en' ? (bare === '/' ? '/en/' : '/en' + bare) : bare;
  if (next !== p) location.assign(next + location.search + location.hash);
}
export function setLang(l: Lang) {
  try { localStorage.setItem(KEY, l); localStorage.setItem(SITE_KEY, l); } catch {}
  swap(l);
  apply();
  window.dispatchEvent(new CustomEvent('learn:lang'));
}

// 侧栏「学习中心」目录：按链接 / 中文原文找到对应键
function sidebarKeys() {
  const d = D(); const byHref: Record<string, string> = {
    '/learn/': 'nav.dashboard', '/learn/map/': 'nav.map', '/learn/practice/': 'nav.practice', '/learn/test/': 'nav.test',
    '/learn/review/': 'nav.review', '/learn/mistakes/': 'nav.mistakes', '/learn/cards/': 'nav.cards', '/learn/me/': 'nav.me',
  };
  for (const k of Object.keys(d)) { const m = k.match(/^track\.(\w+)\.title$/); if (m) byHref[`/learn/path/${m[1]}/`] = k; }
  const byZh: Record<string, string> = {};
  for (const k of ['nav.paths', 'nav.drill', 'nav.modules', ...Object.keys(d).filter((x) => /^cat\.\w+$/.test(x))]) byZh[d[k].zh] = k;
  return { byHref, byZh };
}

export function apply(root: ParentNode = document) {
  const l = lang();
  root.querySelectorAll<HTMLElement>('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n!, el.dataset.i18nVars ? JSON.parse(el.dataset.i18nVars) : undefined); });
  root.querySelectorAll<HTMLElement>('[data-i18n-attr]').forEach((el) => {
    for (const pair of el.dataset.i18nAttr!.split(';')) { const [attr, k] = pair.split(':'); el.setAttribute(attr, t(k, el.dataset.i18nVars ? JSON.parse(el.dataset.i18nVars) : undefined)); }
  });
  const box = document.querySelector<HTMLElement>('.learn');
  if (box) {
    box.lang = l === 'en' ? 'en' : 'zh-CN';
    const tk = box.dataset.titleKey; const h1 = document.querySelector<HTMLElement>('h1#_top');
    if (tk && h1) { const old = h1.textContent!; h1.textContent = t(tk); h1.lang = box.lang; document.title = document.title.replace(old, h1.textContent!); }
    document.querySelectorAll<HTMLElement>('.lang-tg [data-lang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === l)));
    const sb = document.querySelector('#starlight__sidebar nav.sidebar, nav.sidebar');
    if (sb) {
      const { byHref, byZh } = sidebarKeys();
      sb.querySelectorAll<HTMLElement>('a[href^="/learn/"] > span, a[href^="/en/learn/"] > span, summary .group-label > span, summary span.large').forEach((sp) => {
        if (!sp.dataset.i18n) {
          const a = sp.closest('a');
          const href = a ? a.getAttribute('href')!.replace(/^\/en(?=\/)/, '') : '';
          const k = a ? byHref[href] : byZh[sp.textContent!.trim()];
          if (!k) return;
          sp.dataset.i18n = k;
        }
        sp.textContent = t(sp.dataset.i18n!);
      });
    }
  }
}

export function bootLang() {
  apply();
  document.querySelectorAll<HTMLElement>('.lang-tg [data-lang]').forEach((b) => (b.onclick = () => setLang(b.dataset.lang as Lang)));
}
