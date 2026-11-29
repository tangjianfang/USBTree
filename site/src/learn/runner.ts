// 答题器：练习（即时反馈）/ 测试（交卷后统一判分）/ 复习（题 + 记忆卡混排）。
// 借鉴 行知学 专注模式：顶栏只有 关闭 / 进度 / 计时；单选与判断「点选即判」，多选 / 填空 / 排序用确认按钮；
// 结果页给正确率、用时、星级、分章节成绩与「再练错题」。
import { t } from './i18n';
import { isEnPath, withLocale } from './locale';
import { emit, quality, shuffle, esc, rich, starStr, data, project } from './engine';

type Mode = 'practice' | 'test' | 'review';
type Opts = { mode: Mode; title: string; seconds?: number; back?: string; again?: () => void };
type Res = { id: string; ok: boolean; ms: number; given?: string };

const TYPE_LABEL = (k: string) => t(`qz.${k}`);
const normFill = (s: string) => s.normalize('NFKC').toLowerCase().replace(/\s+/g, '').replace(/[。．.，,]$/, '');

function localizeItem(q: any) {
  if (!isEnPath(location.pathname)) return q;
  const link = (s: any) => s ? { ...s, url: withLocale(true, s.url), title: s.titleEn || s.title } : s;
  return {
    ...q,
    q: q.qEn || q.q,
    explain: q.explainEn || q.explain,
    options: q.optionsEn || q.options,
    items: q.itemsEn || q.items,
    front: q.frontEn || q.front,
    back: q.backEn || q.back,
    src: link(q.src),
    see: link(q.see),
  };
}

function prep(q: any) {
  // 选项打乱并记录映射；判断题固定「正确 / 错误」
  if (q.type === 'tf') return { ...q, opts: [t('qz.true'), t('qz.false')], correct: [q.answer ? 0 : 1] };
  if (q.type === 'single' || q.type === 'multi') {
    const order = shuffle(q.options.map((_: any, i: number) => i));
    const ans: number[] = q.type === 'single' ? [q.answer] : q.answer;
    return { ...q, opts: order.map((i: number) => q.options[i]), correct: order.map((i: number, k: number) => (ans.includes(i) ? k : -1)).filter((k: number) => k >= 0) };
  }
  if (q.type === 'order') { let pool = shuffle(q.items.map((_: any, i: number) => i)); if (pool.every((v: number, i: number) => v === i)) pool = pool.reverse(); return { ...q, pool }; }
  return { ...q };
}

export function runQuiz(root: HTMLElement, items: any[], o: Opts) {
  const en = isEnPath(location.pathname);
  const home = en ? '/en/learn/' : '/learn/';
  const qlang = en ? 'en' : 'zh-CN';
  const qs = items.map((q) => prep(localizeItem(q)));
  const results: (Res | null)[] = qs.map(() => null);
  const answers: any[] = qs.map(() => null); // 测试模式暂存
  let idx = 0, t0 = Date.now(), qStart = Date.now(), timer = 0;
  const chap = new Map<string, string>(); const mtitle = new Map<string, string>();
  const d = data();
  for (const m of d.modules) { chap.set(m.id, t(`cat.${m.category}`)); mtitle.set(m.id, en && m.titleEn ? m.titleEn : m.title); }

  root.innerHTML = `<div class="qz" data-mode="${o.mode}">
    <div class="qz-top"><a class="qz-close" href="${o.back ?? home}" aria-label="${t('qz.exit')}">✕</a>
      <div class="qz-prog" role="progressbar" aria-valuemin="0" aria-valuemax="${qs.length}"><i></i></div>
      <span class="qz-count"></span>${o.seconds ? '<span class="qz-timer" aria-live="off"></span>' : ''}</div>
    <div class="qz-body" aria-live="polite"></div>
    <div class="qz-foot"></div></div>`;
  const body = root.querySelector('.qz-body') as HTMLElement, foot = root.querySelector('.qz-foot') as HTMLElement;
  const bar = root.querySelector('.qz-prog i') as HTMLElement, cnt = root.querySelector('.qz-count') as HTMLElement;
  const tEl = root.querySelector('.qz-timer') as HTMLElement | null;
  if (o.seconds && tEl) {
    const tick = () => { const left = Math.max(0, o.seconds! - Math.floor((Date.now() - t0) / 1000)); tEl.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`; tEl.classList.toggle('warn', left <= 60); if (left === 0) submitTest(); };
    tick(); timer = window.setInterval(tick, 1000);
  }
  root.scrollIntoView({ block: 'start' });

  function show() {
    const q = qs[idx]; qStart = Date.now();
    bar.style.width = `${(idx / qs.length) * 100}%`; cnt.textContent = `${idx + 1} / ${qs.length}`;
    const head = `<p class="qz-meta"><span class="qz-type" data-type="${q.type}">${TYPE_LABEL(q.type)}</span><span>${esc(chap.get(q.m))} · ${esc(mtitle.get(q.m))}</span></p>`;
    if (q.type === 'card') {
      body.innerHTML = `${head}<div class="fc" tabindex="0" lang="${qlang}"><div class="fc-front">${rich(q.front)}</div><div class="fc-back" hidden>${rich(q.back)}<p class="qz-src">${t('qz.src')}<a href="${q.src.url}">${esc(q.src.title)}</a></p></div></div>`;
      foot.innerHTML = `<button class="qz-btn primary" data-act="flip">${t('qz.flip')}</button>`;
      return;
    }
    let inner = '';
    if (q.opts) inner = `<div class="qz-opts" lang="${qlang}" role="${q.type === 'multi' ? 'group' : 'radiogroup'}">${q.opts.map((t: string, i: number) => `<button class="qz-opt" data-i="${i}" aria-pressed="false"><b>${q.type === 'tf' ? (i ? '✗' : '✓') : 'ABCDEFG'[i]}</b><span>${rich(t)}</span></button>`).join('')}</div>`;
    else if (q.type === 'fill') inner = `<input class="qz-input" type="text" inputmode="text" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${t('qz.input')}" aria-label="${t('qz.input')}">`;
    else if (q.type === 'order') inner = `<ol class="qz-picked" aria-label="${t('qz.yourOrder')}"></ol><div class="qz-pool">${q.pool.map((i: number) => `<button class="qz-chip" data-i="${i}">${rich(q.items[i])}</button>`).join('')}</div><p class="qz-hint">${t('qz.orderHint')}</p>`;
    body.innerHTML = `${head}<h2 class="qz-q" lang="${qlang}">${rich(q.q).replace(/_{2,}/g, '<span class="blank">＿＿</span>')}</h2>${q.type === 'multi' ? `<p class="qz-hint">${t('qz.multiHint')}</p>` : ''}${inner}`;
    const prev = answers[idx];
    if (o.mode === 'test' && prev != null) restore(q, prev);
    const needConfirm = q.type === 'multi' || q.type === 'fill' || q.type === 'order';
    foot.innerHTML = o.mode === 'test'
      ? `<button class="qz-btn" data-act="prev" ${idx ? '' : 'disabled'}>${t('qz.prev')}</button>${idx < qs.length - 1 ? `<button class="qz-btn primary" data-act="tnext">${t('qz.next')}</button>` : ''}<button class="qz-btn ${idx === qs.length - 1 ? 'primary' : 'ghost'}" data-act="submit">${t('qz.submit')}</button>`
      : needConfirm ? `<button class="qz-btn primary" data-act="check">${t('qz.confirm')}</button>` : '';
    (body.querySelector('.qz-input') as HTMLInputElement | null)?.focus({ preventScroll: true });
  }

  function collect(q: any) {
    if (q.opts) return [...body.querySelectorAll('.qz-opt[aria-pressed="true"]')].map((b) => +(b as HTMLElement).dataset.i!);
    if (q.type === 'fill') return (body.querySelector('.qz-input') as HTMLInputElement).value;
    if (q.type === 'order') return [...body.querySelectorAll('.qz-picked li')].map((b) => +(b as HTMLElement).dataset.i!);
  }
  function restore(q: any, a: any) {
    if (q.opts) for (const i of a) body.querySelector(`.qz-opt[data-i="${i}"]`)?.setAttribute('aria-pressed', 'true');
    else if (q.type === 'fill') (body.querySelector('.qz-input') as HTMLInputElement).value = a;
    else if (q.type === 'order') for (const i of a) pick(body.querySelector(`.qz-chip[data-i="${i}"]`) as HTMLElement);
  }
  function judge(q: any, a: any) {
    if (q.opts) return a.length === q.correct.length && a.every((i: number) => q.correct.includes(i));
    if (q.type === 'fill') return q.answer.some((x: any) => normFill(String(x)) === normFill(a || ''));
    if (q.type === 'order') return a.length === q.items.length && a.every((v: number, i: number) => v === i);
    return false;
  }
  function answerText(q: any) {
    if (q.opts) return q.correct.map((i: number) => q.type === 'tf' ? q.opts[i] : `${'ABCDEFG'[i]}. ${q.opts[i]}`).join('；');
    if (q.type === 'fill') return q.answer.join(' / ');
    if (q.type === 'order') return q.items.map((t: string, i: number) => `${i + 1}. ${t}`).join('　');
    return '';
  }
  function pick(chip: HTMLElement) {
    if (!chip || chip.hidden) return;
    const li = document.createElement('li'); li.dataset.i = chip.dataset.i; li.innerHTML = chip.innerHTML; li.tabIndex = 0; li.setAttribute('role', 'button');
    body.querySelector('.qz-picked')!.append(li); chip.hidden = true;
  }

  function feedback(q: any, ok: boolean) {
    const ms = Date.now() - qStart;
    results[idx] = { id: q.id, ok, ms };
    emit('ans', { id: q.id, ok, ms, q: quality(ok, ms), m: q.m });
    body.querySelectorAll('button, input').forEach((b) => ((b as any).disabled = true));
    if (q.opts) body.querySelectorAll('.qz-opt').forEach((b) => { const i = +(b as HTMLElement).dataset.i!; if (q.correct.includes(i)) b.classList.add('right'); else if (b.getAttribute('aria-pressed') === 'true') b.classList.add('wrong'); });
    body.insertAdjacentHTML('beforeend', `<div class="qz-fb ${ok ? 'ok' : 'no'}" role="status"><p class="qz-verdict">${ok ? t('qz.right') : t('qz.wrong')}</p>${!ok || !q.opts ? `<p><b>${t('qz.answer')}</b>${rich(answerText(q))}</p>` : ''}<p lang="${qlang}">${rich(q.explain)}</p><p class="qz-src">${t('qz.src')}<a href="${q.src.url}">${esc(q.src.title)}</a>${q.see ? ` · ${t('qz.case')}<a href="${q.see.url}">${esc(q.see.title)}</a>` : ''}</p></div>`);
    foot.innerHTML = `<button class="qz-btn primary" data-act="next">${idx < qs.length - 1 ? t('qz.next') : t('qz.seeResult')}</button>`;
    (foot.querySelector('button') as HTMLElement).focus({ preventScroll: true });
  }

  function submitTest() {
    if (timer) clearInterval(timer), (timer = 0);
    if (qs[idx] && qs[idx].type !== 'card') answers[idx] = collect(qs[idx]) ?? answers[idx];
    qs.forEach((q, i) => {
      const a = answers[i]; const ok = a != null && judge(q, a);
      results[i] = { id: q.id, ok, ms: 0 };
      emit('ans', { id: q.id, ok, ms: 30000, q: ok ? 4 : 2, m: q.m });
    });
    finish();
  }

  function finish() {
    if (timer) clearInterval(timer), (timer = 0);
    const done = results.filter(Boolean) as Res[];
    const okN = done.filter((r) => r.ok).length, n = done.length, ms = Date.now() - t0;
    const pct = n ? Math.round((100 * okN) / n) : 0, stars = pct >= 90 ? 3 : pct >= 70 ? 2 : pct >= 40 ? 1 : 0;
    const byC = new Map<string, [number, number]>(), byM = new Map<string, [number, number]>();
    done.forEach((r, i) => { const q = qs[i]; for (const [map, k] of [[byC, chap.get(q.m)!], [byM, q.m]] as const) { const v = map.get(k) ?? [0, 0]; v[1]++; if (r.ok) v[0]++; map.set(k, v); } });
    emit('session', { d: { kind: o.mode, title: o.title, n, ok: okN, ms, byM: Object.fromEntries(byM) } });
    const wrong = qs.filter((_, i) => results[i] && !results[i]!.ok && qs[i].type !== 'card');
    const rows = (map: Map<string, [number, number]>, label: (k: string) => string) => [...map.entries()].sort((a, b) => a[1][0] / a[1][1] - b[1][0] / b[1][1]).map(([k, [a, b]]) => `<li><span>${esc(label(k))}</span><span class="rbar"><i style="width:${Math.round((100 * a) / b)}%"></i></span><b>${a}/${b}</b></li>`).join('');
    const mm = Math.floor(ms / 60000), ss = Math.floor((ms % 60000) / 1000);
    root.innerHTML = `<div class="qz-result">
      <p class="qz-stars" aria-label="${stars}★">${starStr(stars)}</p>
      <h2>${t(o.mode === 'test' ? 'res.test' : o.mode === 'review' ? 'res.review' : 'res.practice', { p: pct })}</h2>
      <div class="lr-stats"><div><b>${okN}/${n}</b><span>${t('res.correct')}</span></div><div><b>${mm}:${String(ss).padStart(2, '0')}</b><span>${t('res.time')}</span></div><div><b>${wrong.length}</b><span>${t('res.toBook')}</span></div></div>
      ${o.mode === 'test' ? `<h3>${t('res.byChapter')}</h3><ul class="rlist">${rows(byC, (k) => k)}</ul>` : ''}
      <h3>${t(o.mode === 'test' ? 'res.byModuleWeak' : 'res.byModule')}</h3><ul class="rlist">${rows(byM, (k) => mtitle.get(k) ?? k)}</ul>
      ${wrong.length ? `<details class="qz-wrong" ${o.mode === 'test' ? 'open' : ''}><summary>${t('res.wrongList', { n: wrong.length })}</summary>${wrong.map((q) => `<div class="wq"><p class="qz-q">${rich(q.q)}</p><p><b>${t('qz.answer')}</b>${rich(answerText(q))}</p><p>${rich(q.explain)}</p><p class="qz-src">${t('qz.src')}<a href="${q.src.url}">${esc(q.src.title)}</a></p></div>`).join('')}</details>` : ''}
      <div class="qz-actions">${wrong.length ? `<button class="qz-btn primary" data-act="redo">${t('res.redo', { n: wrong.length })}</button>` : ''}${o.again ? `<button class="qz-btn" data-act="again">${t('res.again')}</button>` : ''}<a class="qz-btn ghost" href="${home}">${t('qz.back')}</a></div></div>`;
    root.querySelector('[data-act="redo"]')?.addEventListener('click', () => runQuiz(root, wrong.map((q) => items.find((x) => x.id === q.id)), { ...o, mode: 'practice', seconds: undefined, title: t('sess.redo') }));
    root.querySelector('[data-act="again"]')?.addEventListener('click', () => o.again!());
    root.scrollIntoView({ block: 'start' });
  }

  root.onclick = (ev) => {
    const el = (ev.target as HTMLElement).closest('button, li[role="button"]') as HTMLElement | null;
    if (!el || (el as any).disabled) return;
    const q = qs[idx];
    if (el.classList.contains('qz-opt')) {
      if (q.type === 'multi') el.setAttribute('aria-pressed', String(el.getAttribute('aria-pressed') !== 'true'));
      else { body.querySelectorAll('.qz-opt').forEach((b) => b.setAttribute('aria-pressed', 'false')); el.setAttribute('aria-pressed', 'true'); if (o.mode !== 'test') feedback(q, judge(q, collect(q))); }
      return;
    }
    if (el.classList.contains('qz-chip')) return pick(el);
    if (el.tagName === 'LI') { const chip = body.querySelector(`.qz-chip[data-i="${el.dataset.i}"]`) as HTMLElement; chip.hidden = false; el.remove(); return; }
    const act = el.dataset.act;
    if (act === 'check') {
      const a = collect(q);
      if ((Array.isArray(a) && !a.length) || a === '') { el.animate?.([{ transform: 'translateX(-4px)' }, { transform: 'translateX(4px)' }, { transform: 'none' }], 200); return; }
      if (q.type === 'order' && a.length < q.items.length) return;
      feedback(q, judge(q, a));
    } else if (act === 'next') { idx++; idx < qs.length ? show() : finish(); }
    else if (act === 'tnext' || act === 'prev') { answers[idx] = collect(q); idx += act === 'tnext' ? 1 : -1; show(); }
    else if (act === 'submit') {
      answers[idx] = collect(q);
      const blank = answers.filter((a) => a == null || (Array.isArray(a) && !a.length) || a === '').length;
      if (blank && !confirm(t('qz.blankConfirm', { n: blank }))) return;
      submitTest();
    } else if (act === 'flip') {
      body.querySelector('.fc-back')!.removeAttribute('hidden'); body.querySelector('.fc')!.classList.add('flipped');
      foot.innerHTML = `<button class="qz-btn rate r2" data-act="rate" data-q="2">${t('qz.forgot')}</button><button class="qz-btn rate r3" data-act="rate" data-q="3">${t('qz.fuzzy')}</button><button class="qz-btn rate r5" data-act="rate" data-q="5">${t('qz.knew')}</button>`;
    } else if (act === 'rate') {
      const qq = +el.dataset.q!; const ok = qq >= 3; const ms = Date.now() - qStart;
      results[idx] = { id: q.id, ok, ms }; emit('card', { id: q.id, ok, q: qq, ms, m: q.m });
      idx++; idx < qs.length ? show() : finish();
    }
  };
  root.onkeydown = (ev) => {
    const k = ev.key; const q = qs[idx]; if (!q) return;
    if (k === 'Enter') { const b = foot.querySelector('.qz-btn.primary, .qz-btn') as HTMLButtonElement | null; if (b && !(ev.target as HTMLElement).matches('button')) { ev.preventDefault(); b.click(); } }
    else if (/^[1-7]$/.test(k) && q.opts && !(ev.target as HTMLElement).matches('input')) (body.querySelector(`.qz-opt[data-i="${+k - 1}"]`) as HTMLElement | null)?.click();
  };
  if (!qs.length) { root.innerHTML = `<div class="lr-empty"><p>${t('qz.empty')}</p><a class="qz-btn primary" href="${home}">${t('qz.back')}</a></div>`; return; }
  show();
}

/** 选题：到期优先 → 新题 → 薄弱（连对少）→ 其余随机 */
export function pickSmart(pool: any[], n: number) {
  const p = project(); const now = Date.now();
  const due: any[] = [], fresh: any[] = [], weak: any[] = [], rest: any[] = [];
  for (const q of shuffle(pool)) { const it = p.items.get(q.id); if (!it) fresh.push(q); else if (it.due <= now) due.push(q); else if (!it.lastOk || it.streak < 2) weak.push(q); else rest.push(q); }
  return [...due, ...fresh, ...weak, ...rest].slice(0, n);
}
