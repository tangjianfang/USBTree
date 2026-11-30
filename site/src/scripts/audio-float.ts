// 全站课程播放器只有一个 <audio>。本集页面用页面里的那个；离开页面后，同一标签页用
// sessionStorage 记位置，新页面再造一个元素，等用户点播放（iOS 不允许自动接着播）。
//
// iPhone 上「播一会儿没声」：currentTime 停住后 timeupdate 不再来，按钮停在「暂停」，
// 但 mediaSession 仍是 playing，系统会按上一次 setPositionState 把进度往前推（页面 0:33、
// 控制中心已经 0:53）。元素被 clip 成 0 像素、或缓冲进入 waiting/stalled/error 时，
// paused 仍是 false。这里在同一元素上先小幅回退再 play()；仍不走就 load() 回到原进度。
// 计时器里的 play() 可能被 iOS 拒绝，用户再点一次播放才算手势。
import { cueAt } from './audio-cues.mjs';
import style from '../mermaid-style.json';

const KEY = 'usbtree.ac.session';
const RATE = 'usbtree.ac.rate';
const HAN = /[\u4e00-\u9fff]/;
const STALL_MS = 4000;
const MAX_RECOVER = 4;

type Diagram = { cue: number; caption?: string; captionEn?: string; mermaid?: string };
type Cue = { subtitle?: string; start?: number | null; end?: number | null };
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
  cues?: Cue[];
  diagrams?: Diagram[];
  ui?: Record<string, string>;
};

type Saved = Boot & { t?: number; paused?: boolean; rate?: number };

function storageGet(store: Storage, key: string) {
  try { return store.getItem(key); } catch { return null; }
}

function storageSet(store: Storage, key: string, value: string) {
  try { store.setItem(key, value); return true; } catch { return false; }
}

function storageRemove(store: Storage, key: string) {
  try { store.removeItem(key); } catch { /* 私密模式或配额满 */ }
}

function readBoot(): Boot | null {
  const el = document.getElementById('ac-data');
  if (!el?.textContent) return null;
  try { return JSON.parse(el.textContent); } catch { return null; }
}

function readSession(): Saved | null {
  const raw = storageGet(sessionStorage, KEY);
  if (!raw) return null;
  try { return JSON.parse(raw); } catch { return null; }
}

function writeSession(data: Boot, audio: HTMLAudioElement) {
  const base = {
    lang: data.lang,
    id: data.id,
    audio: data.audio,
    duration: data.duration,
    cover: data.cover,
    title: data.title,
    titleZh: data.titleZh,
    titleEn: data.titleEn,
    album: data.album,
    albumZh: data.albumZh,
    albumEn: data.albumEn,
    page: data.page,
    prev: data.prev,
    next: data.next,
    cues: data.cues,
    ui: data.ui,
    t: audio.currentTime || 0,
    paused: audio.paused,
    rate: audio.playbackRate || 1,
  };
  const full = JSON.stringify({ ...base, diagrams: data.diagrams });
  if (!storageSet(sessionStorage, KEY, full)) storageSet(sessionStorage, KEY, JSON.stringify(base));
}

function clearSession() {
  storageRemove(sessionStorage, KEY);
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

function oneAudio(data: Boot): HTMLAudioElement | null {
  const nodes = Array.from(document.querySelectorAll<HTMLAudioElement>('audio[data-audio]'));
  for (const extra of nodes.slice(1)) extra.remove();
  let audio = nodes[0];
  if (!audio) {
    audio = document.createElement('audio');
    audio.setAttribute('data-audio', '');
    audio.setAttribute('data-ac-owned', '');
    audio.preload = 'metadata';
    audio.setAttribute('playsinline', '');
    document.body.appendChild(audio);
  }
  if (!audio.getAttribute('src') && !audio.src && data.audio) audio.src = abs(data.audio);
  audio.setAttribute('playsinline', '');
  return audio;
}

function boot() {
  if (document.documentElement.dataset.acBoot === '1') return;
  document.documentElement.dataset.acBoot = '1';
  const page = readBoot();
  const saved = readSession();
  if (page && !page.audio && (page.diagrams || []).length) bindPageDiagrams(page);
  const own = !!(page && page.audio);
  const savedOk = !!(saved && saved.audio && !(enPage() && saved.lang !== 'en'));
  const data = own ? page : (savedOk ? saved : null);
  if (!data || !data.audio) return;

  const audio = oneAudio(data);
  if (!audio) return;

  const ui = data.ui || {};
  const names = titles(data);
  const bar = document.createElement('div');
  bar.className = 'ac-float';
  bar.hidden = true;
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', ui.floatLabel || 'Playback');
  bar.innerHTML = `
    <div class="ac-float-diagram" data-ac-float-diagram hidden>
      <p data-ac-float-cap></p>
      <div class="ac-stage-view" data-ac-float-view tabindex="0"></div>
    </div>
    <div class="ac-float-main">
      <img class="ac-float-cover" data-ac-cover alt="" width="72" height="72" />
      <div class="ac-float-text">
        <span class="ac-float-ep" data-ac-title></span>
        <strong class="ac-float-cue" data-ac-lyric></strong>
      </div>
      <div class="ac-float-actions">
        <button type="button" data-ac-play></button>
        <button type="button" data-ac-more-btn aria-expanded="false"></button>
        <button type="button" data-ac-close></button>
      </div>
    </div>
    <div class="ac-float-more" data-ac-more hidden>
      <div class="ac-float-seek">
        <label><span data-ac-seek-label></span><input data-ac-seek type="range" min="0" max="1000" value="0" step="1" /></label>
        <span data-ac-clock>0:00</span>
        <label><span data-ac-speed-label></span>
          <select data-ac-speed>
            ${[0.75, 1, 1.25, 1.5, 1.75, 2].map((r) => `<option value="${r}"${r === 1 ? ' selected' : ''}>${r}×</option>`).join('')}
          </select>
        </label>
        <button type="button" data-ac-expand hidden></button>
      </div>
    </div>`;
  document.body.appendChild(bar);

  const floatPlay = bar.querySelector<HTMLButtonElement>('[data-ac-play]')!;
  const pagePlay = document.querySelector<HTMLButtonElement>('[data-play]');
  const closeBtn = bar.querySelector<HTMLButtonElement>('[data-ac-close]')!;
  const moreBtn = bar.querySelector<HTMLButtonElement>('[data-ac-more-btn]')!;
  const morePanel = bar.querySelector<HTMLElement>('[data-ac-more]')!;
  const cover = bar.querySelector<HTMLImageElement>('[data-ac-cover]')!;
  const titleEl = bar.querySelector<HTMLElement>('[data-ac-title]')!;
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
  const capPrev = document.querySelector<HTMLElement>('[data-cap-prev]');
  const capNow = document.querySelector<HTMLElement>('[data-cap-now]');
  const capNext = document.querySelector<HTMLElement>('[data-cap-next]');
  const cueList = document.querySelector<HTMLElement>('.ac-cues');
  const transport = document.querySelector<HTMLElement>('[data-player] .ac-transport');

  const zhUi = !enPage();
  floatPlay.textContent = ui.play || (zhUi ? '播放' : 'Play');
  if (pagePlay) pagePlay.textContent = ui.play || (zhUi ? '播放' : 'Play');
  closeBtn.textContent = ui.close || (zhUi ? '关闭' : 'Close');
  moreBtn.textContent = ui.more || (zhUi ? '展开' : 'More');
  speed.value = '1';
  expandBtn.textContent = ui.expand || 'Diagram';
  titleEl.textContent = names.title;
  if (data.cover) {
    cover.src = data.cover;
    cover.alt = ui.coverAlt || '';
  } else cover.hidden = true;
  const seekLabel = bar.querySelector('[data-ac-seek-label]');
  const speedLabel = bar.querySelector('[data-ac-speed-label]');
  if (seekLabel) seekLabel.textContent = ui.seek || 'Seek';
  if (speedLabel) speedLabel.textContent = ui.speed || 'Speed';

  let wantPlay = false;
  let heard = false;
  let stalled = false;
  let recovering = false;
  let recovers = 0;
  let recoveredAt = -1;
  let stallTimer = 0;
  let seekAfterLoad = -1;
  let pendingPos = -1;
  let resumeOnce = (saved && saved.id === data.id && (saved.t || 0) > 1) ? saved.t! : 0;
  let wantedRate = 1;
  let painting = false;
  let dismissed = false;
  let transportInView = false;
  let moreOpen = false;
  let sample = { t: 0, at: 0 };
  let advance = { t: 0, at: performance.now() };
  let rendered = '';
  let metaKey = '';
  let lastCue = -2;
  let saveAt = 0;
  let open = false;
  let userScrollAt = 0;
  let autoScroll = false;
  const cues = data.cues || [];

  function durOf() {
    const native = audio.duration;
    if (Number.isFinite(native) && native > 0) return native;
    return data.duration && Number.isFinite(data.duration) ? data.duration : 0;
  }

  function playingNow() {
    // iOS Safari 有时在 currentTime 已经往前走时仍把 paused 留在 true。
    const t = audio.currentTime || 0;
    const at = performance.now();
    const dt = at - sample.at;
    const moved = dt > 40 && dt < 2500 && t > sample.t + 0.04;
    sample = { t, at };
    return (!audio.paused && !audio.ended) || moved;
  }

  function syncButtons() {
    const playing = playingNow();
    const primary = playing ? (ui.pause || (zhUi ? '暂停' : 'Pause')) : (ui.play || (zhUi ? '播放' : 'Play'));
    floatPlay.textContent = primary;
    floatPlay.setAttribute('aria-pressed', playing ? 'true' : 'false');
    if (pagePlay) {
      pagePlay.textContent = primary;
      pagePlay.setAttribute('aria-pressed', playing ? 'true' : 'false');
    }
  }

  function lineAt(index: number) {
    if (enPage() && data.lang !== 'en') return '';
    if (index < 0 || index >= cues.length) return '';
    return cues[index].subtitle || '';
  }

  function shownIndex(t: number, index: number) {
    if (index >= 0) return index;
    if (cues.length && t <= (cues[0].start || 0)) return 0;
    return -1;
  }

  function paintCue(index: number) {
    const prev = lineAt(index - 1);
    const now = lineAt(index);
    const next = lineAt(index + 1);
    if (capPrev) capPrev.textContent = prev;
    if (capNow) capNow.textContent = now;
    if (capNext) capNext.textContent = next;
    lyricEl.lang = data.lang === 'en' ? 'en' : 'zh-CN';
    lyricEl.textContent = now || names.title;
    cueList?.querySelectorAll<HTMLElement>('[aria-current="true"]').forEach((el) => {
      el.setAttribute('aria-current', 'false');
    });
    const btn = index >= 0 ? cueList?.querySelector<HTMLElement>(`[data-cue="${index}"]`) : null;
    if (btn) {
      btn.setAttribute('aria-current', 'true');
      if (cueList && performance.now() - userScrollAt > 4000) {
        const top = btn.offsetTop - cueList.clientHeight / 2 + btn.clientHeight / 2;
        autoScroll = true;
        cueList.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
        window.setTimeout(() => { autoScroll = false; }, 700);
      }
    }
  }

  async function paintDiagram(index: number) {
    const d = diagramAt(data, index);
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
    try {
      const session = navigator.mediaSession;
      if (!session || typeof MediaMetadata === 'undefined') return;
      const t = (recovering || audio.seeking) && pendingPos >= 0 ? pendingPos : (audio.currentTime || 0);
      const index = shownIndex(t, cueAt(cues, t));
      const lyric = lineAt(index);
      const title = lyric || names.title;
      const artist = names.title;
      const album = names.album;
      const key = `${title}|${artist}|${album}`;
      if (!force && key === metaKey) return;
      metaKey = key;
      try { audio.setAttribute('title', title); } catch { /* ignore */ }
      const art = data.cover ? abs(data.cover) : '';
      const artwork = art ? [{ src: art, sizes: '1400x1400', type: 'image/png' }] : [];
      try {
        session.metadata = new MediaMetadata({ title, artist, album, artwork });
      } catch {
        session.metadata = new MediaMetadata({ title, artist, album });
      }
      const moving = wantPlay && !audio.paused && !audio.ended && !stalled && !recovering;
      session.playbackState = moving ? 'playing' : 'paused';
    } catch { /* 这台浏览器拒绝元数据 */ }
  }

  function pushPos(force = false) {
    try {
      const session = navigator.mediaSession;
      if (!session?.setPositionState) return;
      const dur = durOf();
      const raw = (recovering || audio.seeking) && pendingPos >= 0 ? pendingPos : (audio.currentTime || 0);
      const rate = audio.playbackRate || wantedRate || 1;
      if (!Number.isFinite(dur) || dur <= 0) return;
      if (!Number.isFinite(raw) || raw < 0) return;
      if (!Number.isFinite(rate) || rate === 0) return;
      const position = Math.min(dur, raw);
      const moving = wantPlay && !audio.paused && !audio.ended && !stalled && !recovering;
      try { session.playbackState = moving ? 'playing' : 'paused'; } catch { /* ignore */ }
      if (!moving && !force) return;
      session.setPositionState({
        duration: dur,
        playbackRate: moving ? rate : 1,
        position,
      });
    } catch { /* 进度不合法就跳过，不能打断 timeupdate */ }
  }

  function paint() {
    painting = true;
    try {
      const dur = durOf();
      const raw = audio.currentTime || 0;
      const now = (recovering || audio.seeking) && pendingPos >= 0 ? pendingPos : raw;
      if (pageNow) pageNow.textContent = fmt(now);
      if (pageDur) pageDur.textContent = fmt(dur);
      clock.textContent = fmt(now) + (dur ? ' / ' + fmt(dur) : '');
      const ratio = dur ? String(Math.round(now / dur * 1000)) : '0';
      if (document.activeElement !== seek) seek.value = ratio;
      if (pageSeek && document.activeElement !== pageSeek) pageSeek.value = ratio;
      const index = shownIndex(now, cueAt(cues, now));
      if (index !== lastCue) {
        lastCue = index;
        paintCue(index);
        void paintDiagram(index);
        pushMeta(false);
      }
      syncButtons();
      const t = performance.now();
      if (t - saveAt > 5000) {
        saveAt = t;
        writeSession(data, audio);
        if (!stalled && !recovering) pushPos(false);
      }
    } finally {
      painting = false;
    }
  }

  function noteHealthy(t: number) {
    if (recoveredAt >= 0 && t > recoveredAt + 5) {
      recovers = 0;
      recoveredAt = -1;
    }
  }

  function clearStall() {
    if (stallTimer) window.clearTimeout(stallTimer);
    stallTimer = 0;
  }

  function armStall() {
    if (!wantPlay || !heard || recovering || audio.seeking || document.hidden) return;
    if (stallTimer) return;
    stallTimer = window.setTimeout(() => {
      stallTimer = 0;
      if (!wantPlay || audio.paused || audio.ended || recovering || document.hidden) return;
      const t = audio.currentTime || 0;
      if (t > advance.t + 0.05 && audio.readyState >= 3) {
        advance = { t, at: performance.now() };
        return;
      }
      stalled = true;
      pushPos(true);
      recover(false);
    }, STALL_MS);
  }

  function applySeek(target: number) {
    if (!(target >= 0)) return;
    try {
      const dur = durOf();
      const next = dur ? Math.min(dur, target) : target;
      if (Math.abs((audio.currentTime || 0) - next) > 0.35) audio.currentTime = next;
    } catch { /* 还不能 seek */ }
  }

  function recover(fromGesture: boolean) {
    if (!wantPlay || recovering) return;
    if (!fromGesture && recovers >= MAX_RECOVER) return;
    recovering = true;
    recovers += 1;
    stalled = true;
    clearStall();
    const t = pendingPos >= 0 ? pendingPos : (audio.currentTime || 0);
    recoveredAt = t;
    pendingPos = t;
    // 自动恢复的前两次不换元素、不改 src：iOS 会记住这次播放的手势。小幅回退让缓冲重新要数据。
    // 用户再点播放，或已经试过两次，或元素报错，才 load() 回到原进度。
    const reload = fromGesture || recovers > 2 || !!audio.error;
    if (!reload) {
      try { audio.playbackRate = wantedRate || 1; } catch { /* ignore */ }
      try { audio.currentTime = Math.max(0, t - 0.3); } catch { /* ignore */ }
      const p = audio.play();
      if (p && typeof p.then === 'function') {
        p.then(() => { recovering = false; }).catch(() => { recovering = false; });
      } else recovering = false;
      advance = { t: audio.currentTime || 0, at: performance.now() };
      pushPos(true);
      return;
    }
    seekAfterLoad = Math.max(0, t);
    try {
      const src = audio.currentSrc || audio.src;
      if (!src) { recovering = false; return; }
      audio.src = src;
      audio.load();
    } catch { recovering = false; return; }
    window.setTimeout(() => { if (recovering) recovering = false; }, 8000);
  }

  async function play() {
    wantPlay = true;
    try { audio.preload = 'auto'; } catch { /* ignore */ }
    pushMeta(true);
    if (heard && (stalled || !!audio.error)) {
      recover(true);
      return;
    }
    try { await audio.play(); }
    catch { syncButtons(); }
    if (!wantPlay) {
      try { audio.pause(); } catch { /* ignore */ }
    }
    syncButtons();
    pushPos(true);
  }

  function pause() {
    wantPlay = false;
    stalled = false;
    clearStall();
    try { audio.pause(); } catch { /* ignore */ }
    syncButtons();
    pushMeta(true);
    pushPos(true);
    writeSession(data, audio);
  }

  function onPrimary() {
    if (playingNow()) pause();
    else void play();
  }

  function dismissFloat() {
    dismissed = true;
    layoutFloat();
  }

  function setMore(openMore: boolean) {
    moreOpen = openMore;
    morePanel.hidden = !openMore;
    moreBtn.setAttribute('aria-expanded', openMore ? 'true' : 'false');
    moreBtn.textContent = openMore ? (ui.less || (zhUi ? '收起' : 'Less')) : (ui.more || (zhUi ? '展开' : 'More'));
    layoutFloat();
  }

  function layoutFloat() {
    const vv = window.visualViewport;
    let overlap = 0;
    if (vv) overlap = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
    const show = !dismissed && !transportInView;
    bar.hidden = !show;
    if (show) bar.style.bottom = overlap + 'px';
    const space = show ? bar.offsetHeight + overlap : 0;
    document.documentElement.style.setProperty('--ac-float-space', space + 'px');
    document.documentElement.classList.toggle('ac-float-on', show);
  }

  floatPlay.addEventListener('click', () => onPrimary());
  pagePlay?.addEventListener('click', () => onPrimary());
  closeBtn.addEventListener('click', () => dismissFloat());
  moreBtn.addEventListener('click', () => setMore(!moreOpen));

  function seekToRatio(ratio: number) {
    if (painting) return;
    const dur = durOf();
    if (!dur) return;
    const next = Math.max(0, Math.min(dur, ratio / 1000 * dur));
    pendingPos = next;
    try { audio.currentTime = next; } catch { /* ignore */ }
    advance = { t: next, at: performance.now() };
    paint();
    pushPos(true);
  }
  seek.addEventListener('input', () => seekToRatio(Number(seek.value)));
  pageSeek?.addEventListener('input', () => seekToRatio(Number(pageSeek.value)));

  function applyRate(v: string) {
    const n = Number(v);
    if (!n) return;
    wantedRate = n;
    try { audio.playbackRate = n; } catch { /* ignore */ }
    speed.value = v;
    if (pageSpeed) pageSpeed.value = v;
    storageSet(localStorage, RATE, v);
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
      const index = cueAt(cues, audio.currentTime || 0);
      const d = diagramAt(data, index);
      if (d?.mermaid && showDiagram(d)) {
        try { await renderMermaid(floatView, d.mermaid); rendered = d.mermaid; } catch { /* caption already set */ }
      }
    }
    layoutFloat();
  }

  document.querySelectorAll<HTMLElement>('[data-cue]').forEach((b) => {
    b.addEventListener('click', () => {
      const start = b.getAttribute('data-start');
      if (data.audio && start) {
        const next = Math.max(0, Number(start));
        pendingPos = next;
        try { audio.currentTime = next; } catch { /* ignore */ }
        advance = { t: next, at: performance.now() };
        userScrollAt = 0;
        paint();
        pushPos(true);
      }
    });
  });

  audio.addEventListener('play', () => {
    wantPlay = true;
    syncButtons();
    pushMeta(true);
    writeSession(data, audio);
  });
  audio.addEventListener('playing', () => {
    heard = true;
    wantPlay = true;
    recovering = false;
    stalled = false;
    clearStall();
    advance = { t: audio.currentTime || 0, at: performance.now() };
    noteHealthy(audio.currentTime || 0);
    syncButtons();
    pushMeta(true);
    pushPos(true);
  });
  audio.addEventListener('pause', () => {
    // load() 恢复时也会冒出 pause。那种情况不能把用户的播放意图清掉。
    if (!recovering) wantPlay = false;
    clearStall();
    syncButtons();
    pushMeta(true);
    pushPos(true);
    writeSession(data, audio);
  });
  audio.addEventListener('timeupdate', () => {
    const t = audio.currentTime || 0;
    if (t > advance.t + 0.05) {
      advance = { t, at: performance.now() };
      if (stalled) stalled = false;
      noteHealthy(t);
      clearStall();
    }
    paint();
  });
  audio.addEventListener('waiting', armStall);
  audio.addEventListener('stalled', armStall);
  audio.addEventListener('error', () => {
    stalled = true;
    pushPos(true);
    if (wantPlay) recover(false);
  });
  audio.addEventListener('loadedmetadata', () => {
    const target = seekAfterLoad >= 0 ? seekAfterLoad : (resumeOnce > 1 ? resumeOnce : -1);
    seekAfterLoad = -1;
    resumeOnce = 0;
    if (target >= 0) pendingPos = target;
    applySeek(target);
    try { audio.playbackRate = wantedRate || 1; } catch { /* ignore */ }
    if (recovering && wantPlay) {
      const p = audio.play();
      if (p && typeof p.then === 'function') {
        p.then(() => { recovering = false; stalled = false; }).catch(() => { recovering = false; });
      } else recovering = false;
    } else recovering = false;
    paint();
  });
  audio.addEventListener('loadeddata', () => { if (pendingPos >= 0) applySeek(pendingPos); });
  audio.addEventListener('seeked', () => {
    pendingPos = -1;
    advance = { t: audio.currentTime || 0, at: performance.now() };
    paint();
  });
  audio.addEventListener('ended', () => {
    wantPlay = false;
    clearStall();
    clearSession();
    syncButtons();
    pushMeta(true);
    pushPos(true);
  });
  audio.addEventListener('ratechange', () => pushPos(true));

  try {
    const session = navigator.mediaSession;
    if (session) {
      const handlers: [MediaSessionAction, (d: MediaSessionActionDetails) => void][] = [
        ['play', () => { void play(); }],
        ['pause', () => pause()],
        ['seekto', (d) => {
          if (d.seekTime == null) return;
          pendingPos = d.seekTime;
          try { audio.currentTime = d.seekTime; } catch { /* ignore */ }
          paint();
          pushPos(true);
        }],
        ['seekbackward', (d) => {
          const next = Math.max(0, (audio.currentTime || 0) - (d.seekOffset || 10));
          pendingPos = next;
          try { audio.currentTime = next; } catch { /* ignore */ }
          paint();
          pushPos(true);
        }],
        ['seekforward', (d) => {
          const next = Math.min(durOf() || 1e9, (audio.currentTime || 0) + (d.seekOffset || 10));
          pendingPos = next;
          try { audio.currentTime = next; } catch { /* ignore */ }
          paint();
          pushPos(true);
        }],
      ];
      if (data.prev) handlers.push(['previoustrack', () => { location.assign(data.prev!); }]);
      if (data.next) handlers.push(['nexttrack', () => { location.assign(data.next!); }]);
      for (const [name, fn] of handlers) {
        try { session.setActionHandler(name, fn); } catch { /* 这台浏览器没有这个动作 */ }
      }
    }
  } catch { /* mediaSession 不可用 */ }

  const savedRate = storageGet(localStorage, RATE);
  if (savedRate) applyRate(savedRate);
  else if (saved?.rate) applyRate(String(saved.rate));

  document.addEventListener('keydown', (ev) => {
    const tag = (ev.target as HTMLElement | null)?.tagName || '';
    if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
    if (ev.key === ' ' && (bar.contains(document.activeElement) || document.querySelector('[data-player]')?.contains(document.activeElement))) {
      ev.preventDefault();
      onPrimary();
    }
  });

  cueList?.addEventListener('scroll', () => {
    if (autoScroll) return;
    userScrollAt = performance.now();
  }, { passive: true });

  if (transport && 'IntersectionObserver' in window) {
    transportInView = true;
    const io = new IntersectionObserver((entries) => {
      transportInView = entries.some((e) => e.isIntersecting);
      layoutFloat();
    }, { threshold: [0, 0.2] });
    io.observe(transport);
  }
  if ('ResizeObserver' in window) new ResizeObserver(() => layoutFloat()).observe(bar);
  layoutFloat();
  window.visualViewport?.addEventListener('resize', layoutFloat);
  window.visualViewport?.addEventListener('scroll', layoutFloat);
  window.addEventListener('pagehide', () => writeSession(data, audio));
  document.addEventListener('visibilitychange', () => {
    advance = { t: audio.currentTime || 0, at: performance.now() };
    clearStall();
    if (!document.hidden) pushPos(true);
  });

  window.setInterval(() => {
    if (!wantPlay || !heard || recovering || audio.paused || audio.ended || audio.seeking || document.hidden) {
      advance = { t: audio.currentTime || 0, at: performance.now() };
      return;
    }
    const t = audio.currentTime || 0;
    const now = performance.now();
    if (t > advance.t + 0.05) {
      advance = { t, at: now };
      if (stalled) {
        stalled = false;
        pushPos(true);
      }
      noteHealthy(t);
      return;
    }
    if (now - advance.at >= STALL_MS) {
      stalled = true;
      pushPos(true);
      recover(false);
    }
  }, 1000);

  if (audio.readyState >= 1 && resumeOnce > 1) {
    applySeek(resumeOnce);
    resumeOnce = 0;
  }
  paint();
  pushMeta(true);
  pushPos(true);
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
