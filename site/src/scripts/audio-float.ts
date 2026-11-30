// 全站只有一个 <audio>。本集页面用页面里的那个；离开页面后，同一标签页用 sessionStorage
// 记位置，新页面再造一个元素，等用户点播放（iOS 不允许自动接着播）。
import style from '../mermaid-style.json';

const KEY = 'usbtree.ac.session';
const RATE = 'usbtree.ac.rate';
const HAN = /[\u4e00-\u9fff]/;

type Diagram = { cue: number; caption?: string; captionEn?: string; mermaid?: string };
type Boot = {
  lang?: string;
  id?: string;
  audio?: string | null;
  duration?: number | null;
  cover?: string;
  title?: string;
  titleZh?: string;
  titleEn?: string;
  album?: string;
  albumZh?: string;
  albumEn?: string;
  page?: string;
  prev?: string | null;
  next?: string | null;
  cues?: { subtitle?: string; start?: number | null; end?: number | null }[];
  diagrams?: Diagram[];
  ui?: Record<string, string>;
};

function readBoot(): Boot | null {
  const el = document.getElementById('ac-data');
  if (!el?.textContent) return null;
  try { return JSON.parse(el.textContent); } catch { return null; }
}

function readSession(): Boot | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}

function writeSession(data: Boot, audio: HTMLAudioElement) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({
      ...data,
      t: audio.currentTime || 0,
      paused: audio.paused,
      rate: audio.playbackRate || 1,
    }));
  } catch { /* 配额满了就放弃跨页 */ }
}

function clearSession() {
  try { sessionStorage.removeItem(KEY); } catch { /* ignore */ }
}

function enPage() {
  return location.pathname === '/en' || location.pathname.startsWith('/en/');
}

function abs(url: string) {
  try { return new URL(url, location.origin).href; } catch { return url; }
}

function fmt(s: number) {
  if (!Number.isFinite(s) || s < 0) s = 0;
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return m + ':' + String(sec).padStart(2, '0');
}

function cueAt(data: Boot, t: number) {
  const cues = data.cues || [];
  let hit = -1;
  for (let i = 0; i < cues.length; i++) {
    const c = cues[i];
    if (c.start == null) break;
    if (t + 0.02 >= c.start && t < (c.end ?? 1e9)) hit = i;
  }
  if (hit < 0 && cues.length && t >= (cues[cues.length - 1].end || 0)) hit = cues.length - 1;
  return hit;
}

function diagramAt(data: Boot, index: number): Diagram | null {
  let hit: Diagram | null = null;
  for (const d of data.diagrams || []) {
    if (d.cue <= index) hit = d;
    else break;
  }
  return hit;
}

function captionOf(d: Diagram) {
  if (enPage()) return d.captionEn || '';
  return d.caption || d.captionEn || '';
}

function showDiagram(d: Diagram | null) {
  if (!d || !d.mermaid) return false;
  if (enPage() && (HAN.test(d.mermaid) || !d.captionEn)) return false;
  return true;
}

function titles(data: Boot) {
  const en = enPage();
  return {
    title: en ? (data.titleEn || data.title || 'Episode') : (data.titleZh || data.title || ''),
    album: en ? (data.albumEn || data.album || 'USBTree') : (data.albumZh || data.album || 'USBTree'),
  };
}

let mm: any = null;
let mmMode = '';
const svgCache = new Map<string, string>();

async function renderMermaid(host: HTMLElement, source: string) {
  const mode = document.documentElement.dataset.theme === 'light' ? 'light' : 'dark';
  if (!mm) mm = (await import('mermaid')).default;
  if (mode !== mmMode) {
    const base = (style as any).base;
    mm.initialize({ startOnLoad: false, ...base, themeVariables: { ...(style as any)[mode], fontFamily: base.fontFamily } });
    mmMode = mode;
    svgCache.clear();
  }
  const key = mode + '\n' + source;
  let svg = svgCache.get(key);
  if (!svg) {
    const id = 'acd-' + Math.random().toString(36).slice(2, 10);
    const out = await mm.render(id, source);
    svg = out.svg;
    svgCache.set(key, svg);
  }
  host.innerHTML = svg;
  const el = host.querySelector('svg');
  if (!el) return;
  const natural = el.viewBox?.baseVal?.width || 0;
  const box = host.clientWidth || window.innerWidth;
  if (natural && natural * 0.72 > box) {
    el.style.maxWidth = 'none';
    el.style.width = Math.round(natural * 0.72) + 'px';
    host.classList.add('ac-stage-scroll');
  }
}

function boot() {
  const page = readBoot();
  const saved = readSession() as (Boot & { t?: number; paused?: boolean; rate?: number }) | null;
  if (page && !page.audio && (page.diagrams || []).length) bindPageDiagrams(page);
  const own = !!(page && page.audio);
  const savedOk = saved && saved.audio && !(enPage() && saved.lang !== 'en');
  const data = own ? page : (savedOk ? saved : null);
  if (!data || !data.audio) return;

  let audio = document.querySelector<HTMLAudioElement>('[data-audio]');
  if (!audio) {
    audio = document.createElement('audio');
    audio.setAttribute('data-audio', '');
    audio.setAttribute('data-ac-owned', '');
    audio.preload = 'metadata';
    audio.setAttribute('playsinline', '');
    document.body.appendChild(audio);
  }
  if (!audio.src) audio.src = abs(data.audio);
  audio.setAttribute('playsinline', '');

  const ui = data.ui || {};
  const names = titles(data);
  const bar = document.createElement('div');
  bar.className = 'ac-float';
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', ui.floatLabel || 'Playback');
  bar.innerHTML = `
    <div class="ac-float-diagram" data-ac-float-diagram hidden>
      <p data-ac-float-cap></p>
      <div class="ac-stage-view" data-ac-float-view tabindex="0"></div>
    </div>
    <div class="ac-float-main">
      <img data-ac-cover alt="" width="72" height="72" />
      <div class="ac-float-text">
        <strong data-ac-title></strong>
        <span data-ac-album></span>
        <span data-ac-lyric lang="zh-CN"></span>
      </div>
      <div class="ac-float-actions">
        <button type="button" data-ac-play></button>
        <button type="button" data-ac-close></button>
      </div>
    </div>
    <div class="ac-float-seek">
      <label><span data-ac-seek-label></span><input data-ac-seek type="range" min="0" max="1000" value="0" step="1" /></label>
      <span data-ac-clock>0:00</span>
      <label><span data-ac-speed-label></span>
        <select data-ac-speed>
          ${[0.75, 1, 1.25, 1.5, 1.75, 2].map((r) => `<option value="${r}"${r === 1 ? ' selected' : ''}>${r}×</option>`).join('')}
        </select>
      </label>
      <button type="button" data-ac-expand hidden></button>
    </div>`;
  document.body.appendChild(bar);
  document.documentElement.classList.add('ac-float-on');

  const floatPlay = bar.querySelector<HTMLButtonElement>('[data-ac-play]')!;
  const pagePlay = document.querySelector<HTMLButtonElement>('[data-play]');
  const closeBtn = bar.querySelector<HTMLButtonElement>('[data-ac-close]')!;
  const cover = bar.querySelector<HTMLImageElement>('[data-ac-cover]')!;
  const titleEl = bar.querySelector<HTMLElement>('[data-ac-title]')!;
  const albumEl = bar.querySelector<HTMLElement>('[data-ac-album]')!;
  const lyricEl = bar.querySelector<HTMLElement>('[data-ac-lyric]')!;
  const seek = bar.querySelector<HTMLInputElement>('[data-ac-seek]')!;
  const clock = bar.querySelector<HTMLElement>('[data-ac-clock]')!;
  const speed = bar.querySelector<HTMLSelectElement>('[data-ac-speed]')!;
  const expandBtn = bar.querySelector<HTMLButtonElement>('[data-ac-expand]')!;
  const floatDiagram = bar.querySelector<HTMLElement>('[data-ac-float-diagram]')!;
  const floatCap = bar.querySelector<HTMLElement>('[data-ac-float-cap]')!;
  const floatView = bar.querySelector<HTMLElement>('[data-ac-float-view]')!;
  const stage = document.querySelector<HTMLElement>('[data-ac-stage]');
  const stageCap = document.querySelector<HTMLElement>('[data-ac-caption]');
  const stageView = document.querySelector<HTMLElement>('[data-ac-view]');
  const pageSeek = document.querySelector<HTMLInputElement>('[data-player] [data-seek]');
  const pageSpeed = document.querySelector<HTMLSelectElement>('[data-player] [data-speed]');
  const pageNow = document.querySelector<HTMLElement>('[data-now]');
  const pageDur = document.querySelector<HTMLElement>('[data-dur]');

  floatPlay.textContent = ui.play || 'Play';
  if (pagePlay) pagePlay.textContent = ui.play || 'Play';
  closeBtn.textContent = ui.close || 'Close';
  speed.value = '1';
  expandBtn.textContent = ui.expand || 'Diagram';
  titleEl.textContent = names.title;
  albumEl.textContent = names.album;
  if (data.cover) {
    cover.src = data.cover;
    cover.alt = ui.coverAlt || '';
  } else cover.hidden = true;
  const seekLabel = bar.querySelector('[data-ac-seek-label]');
  const speedLabel = bar.querySelector('[data-ac-speed-label]');
  if (seekLabel) seekLabel.textContent = ui.seek || 'Seek';
  if (speedLabel) speedLabel.textContent = ui.speed || 'Speed';

  let wantPause = false;
  let sample = { t: 0, at: 0 };
  let rendered = '';
  let metaKey = '';
  let metaAt = 0;
  let posAt = 0;
  let saveAt = 0;
  let open = false;

  function durOf() {
    return Number.isFinite(audio!.duration) && audio!.duration > 0 ? audio!.duration : (data!.duration || 0);
  }

  function playingNow() {
    // iOS Safari 有时在 currentTime 已经往前走时仍把 paused 留在 true，
    // 而且 timeupdate 可以隔一秒才来一次。按钮文案必须跟这个状态走，不能只在点击时改。
    const t = audio!.currentTime || 0;
    const at = performance.now();
    const dt = at - sample.at;
    const moved = dt > 40 && dt < 2500 && t > sample.t + 0.04;
    sample = { t, at };
    return !audio!.paused || moved;
  }
  function syncButtons() {
    const playing = playingNow();
    const primary = playing ? (ui.pause || 'Pause') : (ui.play || 'Play');
    floatPlay.textContent = primary;
    floatPlay.setAttribute('aria-pressed', playing ? 'true' : 'false');
    if (pagePlay) {
      pagePlay.textContent = primary;
      pagePlay.setAttribute('aria-pressed', playing ? 'true' : 'false');
    }
  }
  function onPrimary() {
    if (playingNow()) pause();
    else void play();
  }

  function paintLyric(index: number) {
    const cue = (data!.cues || [])[index];
    const line = cue?.subtitle || '';
    lyricEl.lang = data!.lang === 'en' ? 'en' : 'zh-CN';
    if (enPage() && data!.lang !== 'en') lyricEl.textContent = '';
    else lyricEl.textContent = line;
    document.querySelectorAll<HTMLElement>('[data-cue]').forEach((b) => {
      const on = Number(b.getAttribute('data-cue')) === index && !!b.closest('.ac-cues');
      if (b.closest('.ac-cues')) b.setAttribute('aria-current', on ? 'true' : 'false');
    });
  }

  async function paintDiagram(index: number) {
    const d = diagramAt(data!, index);
    const ok = showDiagram(d);
    const host = own ? stage : null;
    const view = own ? stageView : floatView;
    const capEl = own ? stageCap : floatCap;
    if (host) host.hidden = !ok;
    expandBtn.hidden = !ok;
    if (!ok || !d) {
      if (!own) floatDiagram.hidden = true;
      rendered = '';
      return;
    }
    const cap = captionOf(d);
    if (capEl) capEl.textContent = cap;
    const source = d.mermaid || '';
    if (rendered === source && view?.querySelector('svg')) return;
    rendered = source;
    try {
      if (view && (own || !floatDiagram.hidden)) await renderMermaid(view, source);
    } catch {
      if (view) view.textContent = cap;
    }
  }

  function pushMeta(force = false) {
    const session = navigator.mediaSession;
    if (!session || typeof MediaMetadata === 'undefined') return;
    const index = cueAt(data!, audio!.currentTime || 0);
    const lyric = (data!.cues || [])[index]?.subtitle || '';
    const title = lyric || names.title;
    const artist = names.title;
    const album = names.album;
    const key = `${title}|${artist}|${album}`;
    const now = performance.now();
    if (!force && key === metaKey) return;
    if (!force && now - metaAt < 900) return;
    metaKey = key;
    metaAt = now;
    const art = data!.cover ? abs(data!.cover) : '';
    session.metadata = new MediaMetadata({
      title,
      artist,
      album,
      artwork: art ? [{ src: art, sizes: '1400x1400', type: 'image/png' }] : [],
    });
    try { session.playbackState = audio!.paused ? 'paused' : 'playing'; } catch { /* ignore */ }
  }

  function pushPos(force = false) {
    const session = navigator.mediaSession;
    if (!session?.setPositionState) return;
    const now = performance.now();
    if (!force && now - posAt < 1000) return;
    const dur = durOf();
    if (!dur) return;
    posAt = now;
    try {
      session.setPositionState({
        duration: dur,
        playbackRate: audio!.playbackRate || 1,
        position: Math.min(dur, Math.max(0, audio!.currentTime || 0)),
      });
    } catch { /* ignore */ }
  }

  function paint() {
    const dur = durOf();
    const now = audio!.currentTime || 0;
    if (pageNow) pageNow.textContent = fmt(now);
    if (pageDur) pageDur.textContent = fmt(dur);
    clock.textContent = fmt(now) + (dur ? ' / ' + fmt(dur) : '');
    const ratio = dur ? String(Math.round(now / dur * 1000)) : '0';
    if (document.activeElement !== seek) seek.value = ratio;
    if (pageSeek && document.activeElement !== pageSeek) pageSeek.value = ratio;
    const index = cueAt(data!, now);
    paintLyric(index);
    void paintDiagram(index);
    syncButtons();
    pushMeta(false);
    pushPos(false);
    const t = performance.now();
    if (t - saveAt > 2000) {
      saveAt = t;
      writeSession(data!, audio!);
    }
  }

  async function play() {
    wantPause = false;
    try { await audio!.play(); }
    catch { syncButtons(); }
    if (wantPause) audio!.pause();
  }

  function pause() {
    wantPause = true;
    audio!.pause();
    syncButtons();
    pushMeta(true);
    pushPos(true);
    writeSession(data!, audio!);
  }

  floatPlay.addEventListener('click', () => onPrimary());
  pagePlay?.addEventListener('click', () => onPrimary());
  closeBtn.addEventListener('click', () => {
    pause();
    clearSession();
    bar.remove();
    document.documentElement.classList.remove('ac-float-on');
    if (audio!.hasAttribute('data-ac-owned')) audio!.remove();
  });

  function seekToRatio(ratio: number) {
    const dur = durOf();
    if (!dur) return;
    audio!.currentTime = Math.max(0, Math.min(dur, ratio / 1000 * dur));
    paint();
    pushPos(true);
  }
  seek.addEventListener('input', () => seekToRatio(Number(seek.value)));
  pageSeek?.addEventListener('input', () => seekToRatio(Number(pageSeek.value)));

  function applyRate(v: string) {
    const n = Number(v);
    if (!n) return;
    audio!.playbackRate = n;
    speed.value = v;
    if (pageSpeed) pageSpeed.value = v;
    try { localStorage.setItem(RATE, v); } catch { /* ignore */ }
    pushPos(true);
  }
  speed.addEventListener('change', () => applyRate(speed.value));
  pageSpeed?.addEventListener('change', () => applyRate(pageSpeed.value));

  expandBtn.addEventListener('click', () => { void toggleExpand(); });
  stageView?.addEventListener('click', () => { if (own) void toggleExpand(); });

  async function toggleExpand() {
    open = !open;
    expandBtn.textContent = open ? (ui.collapse || 'Collapse') : (ui.expand || 'Diagram');
    expandBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (own && stage) {
      stage.classList.toggle('is-open', open);
      return;
    }
    floatDiagram.hidden = !open;
    if (open) {
      const index = cueAt(data!, audio!.currentTime || 0);
      const d = diagramAt(data!, index);
      if (d?.mermaid && showDiagram(d)) {
        try { await renderMermaid(floatView, d.mermaid); } catch { /* caption already set */ }
      }
    }
  }

  document.querySelectorAll<HTMLElement>('[data-cue]').forEach((b) => {
    b.addEventListener('click', () => {
      const start = b.getAttribute('data-start');
      if (data!.audio && start) {
        audio!.currentTime = Math.max(0, Number(start));
        paint();
      }
    });
  });

  audio.addEventListener('play', () => { wantPause = false; syncButtons(); pushMeta(true); writeSession(data!, audio!); });
  audio.addEventListener('playing', () => { wantPause = false; syncButtons(); pushMeta(true); });
  audio.addEventListener('pause', () => { syncButtons(); pushMeta(true); pushPos(true); writeSession(data!, audio!); });
  audio.addEventListener('timeupdate', paint);
  audio.addEventListener('loadedmetadata', () => {
    const resume = (saved && saved.id === data!.id && (saved.t || 0) > 1) ? saved.t! : 0;
    if (resume && Math.abs((audio!.currentTime || 0) - resume) > 1) audio!.currentTime = resume;
    paint();
  });
  audio.addEventListener('ended', () => { clearSession(); syncButtons(); });
  audio.addEventListener('ratechange', () => pushPos(true));

  const session = navigator.mediaSession;
  if (session) {
    const handlers: [MediaSessionAction, (d: MediaSessionActionDetails) => void][] = [
      ['play', () => { void play(); }],
      ['pause', () => pause()],
      ['seekto', (d) => { if (d.seekTime != null) { audio!.currentTime = d.seekTime; paint(); pushPos(true); } }],
      ['seekbackward', (d) => { audio!.currentTime = Math.max(0, (audio!.currentTime || 0) - (d.seekOffset || 10)); paint(); pushPos(true); }],
      ['seekforward', (d) => { audio!.currentTime = Math.min(durOf() || 1e9, (audio!.currentTime || 0) + (d.seekOffset || 10)); paint(); pushPos(true); }],
    ];
    if (data.prev) handlers.push(['previoustrack', () => { location.assign(data.prev!); }]);
    if (data.next) handlers.push(['nexttrack', () => { location.assign(data.next!); }]);
    for (const [name, fn] of handlers) {
      try { session.setActionHandler(name, fn); } catch { /* 这台浏览器没有这个动作 */ }
    }
  }

  try {
    const savedRate = localStorage.getItem(RATE);
    if (savedRate) applyRate(savedRate);
    else if (saved?.rate) applyRate(String(saved.rate));
  } catch { /* ignore */ }

  document.addEventListener('keydown', (ev) => {
    const tag = (ev.target as HTMLElement | null)?.tagName || '';
    if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
    if (ev.key === ' ' && (bar.contains(document.activeElement) || document.querySelector('[data-player]')?.contains(document.activeElement))) {
      ev.preventDefault();
      if (audio!.paused) void play();
      else pause();
    }
  });
  function pinBar() {
    const vv = window.visualViewport;
    if (!vv) return;
    const overlap = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
    bar.style.bottom = overlap + 'px';
  }
  pinBar();
  window.visualViewport?.addEventListener('resize', pinBar);
  window.visualViewport?.addEventListener('scroll', pinBar);
  window.addEventListener('pagehide', () => writeSession(data!, audio!));
  paint();
  pushMeta(true);
}

function bindPageDiagrams(data: Boot) {
  const stage = document.querySelector<HTMLElement>('[data-ac-stage]');
  const cap = document.querySelector<HTMLElement>('[data-ac-caption]');
  const view = document.querySelector<HTMLElement>('[data-ac-view]');
  if (!stage || !view) return;
  let open = false;
  async function show(index: number) {
    const d = diagramAt(data, index);
    if (!showDiagram(d) || !d) {
      stage.hidden = true;
      return;
    }
    stage.hidden = false;
    if (cap) cap.textContent = captionOf(d);
    try { await renderMermaid(view, d.mermaid || ''); }
    catch { view.textContent = captionOf(d); }
  }
  document.querySelectorAll<HTMLElement>('[data-cue]').forEach((b) => {
    b.addEventListener('click', () => show(Number(b.getAttribute('data-cue'))));
  });
  view.addEventListener('click', () => {
    open = !open;
    stage.classList.toggle('is-open', open);
  });
  const first = (data.diagrams || [])[0];
  if (first) void show(first.cue);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
