// 音频课播放器的静态检查：一页一个 <audio>、字幕节点、悬浮条让出正文、卡顿恢复。
// 有 dist 时再核对构建结果。不改 mp3，也不把媒体地址写成 /en/ 前缀。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { cueAt } from '../src/scripts/audio-cues.mjs';

const site = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const root = path.resolve(site, '..');
const errors = [];
const fail = (msg) => errors.push(msg);
const read = (rel) => fs.readFileSync(path.join(root, rel), 'utf8');

const episode = read('site/src/components/audio-course/Episode.astro');
const player = read('site/src/scripts/audio-float.ts');
const cues = read('site/src/scripts/audio-cues.mjs');
const courseCss = read('site/src/styles/audio-course.css');
const customCss = read('site/src/styles/custom.css');
const ui = read('site/src/data/audio-courses/ui.ts');

const audioTags = episode.match(/<audio\b/g) || [];
if (audioTags.length !== 1) fail(`Episode.astro 应只有一个 <audio>，实际 ${audioTags.length}`);
if (!episode.includes('data-audio')) fail('页面音频缺少 data-audio');
for (const hook of ['data-cap-prev', 'data-cap-now', 'data-cap-next']) {
  if (!episode.includes(hook)) fail(`缺少实时字幕节点 ${hook}`);
}
const capAt = episode.indexOf('data-cap-now');
const transportAt = episode.indexOf('class="ac-transport"');
const stageAt = episode.indexOf('data-ac-stage');
if (!(transportAt >= 0 && capAt > transportAt && stageAt > capAt)) {
  fail('实时字幕应紧挨播放条，并在图舞台之前');
}
if (!episode.includes('>{t.play}</button>')) fail('播放按钮文案应来自界面字典');
if (!episode.includes('{ready ? (')) fail('未就绪的集不应进入播放器分支');

if (player.includes('new Audio')) fail('播放器不得再 new Audio()');
if (!player.includes('audio[data-audio]')) fail('必须只查询 audio[data-audio]，不能匹配 data-audio 的 div');
if (!player.includes('nodes.slice(1)')) fail('多出来的 audio[data-audio] 应删掉');
for (const ev of ['stalled', 'waiting', 'error']) {
  if (!player.includes(`addEventListener('${ev}'`)) fail(`缺少 ${ev} 恢复`);
}
if (!player.includes('IntersectionObserver')) fail('悬浮条应在页面播放条可见时躲开');
if (!player.includes("--ac-float-space")) fail('正文下边距应跟悬浮条实测高度');
if (!player.includes('function dismissFloat')) fail('缺少 dismissFloat');
const dismiss = player.slice(player.indexOf('function dismissFloat'), player.indexOf('function dismissFloat') + 160);
if (/\bpause\b/.test(dismiss)) fail('关闭悬浮条不得暂停');
if (!/function storageGet[\s\S]{0,160}try\s*\{/.test(player)) fail('storageGet 必须 try/catch');
if (!/function storageSet[\s\S]{0,160}try\s*\{/.test(player)) fail('storageSet 必须 try/catch');
if (!/function storageRemove[\s\S]{0,120}try\s*\{/.test(player)) fail('storageRemove 必须 try/catch');
if (!/function pushMeta[\s\S]{0,120}try\s*\{/.test(player)) fail('pushMeta 必须 try/catch');
if (!/function pushPos[\s\S]{0,160}try\s*\{/.test(player)) fail('pushPos 必须 try/catch');
if (!player.includes('new MediaMetadata')) fail('应设置 mediaSession 元数据');
if (/sessionStorage\./.test(player) || /localStorage\./.test(player)) {
  fail('存储调用必须走 storageGet/storageSet/storageRemove');
}
if (player.includes('/en/audio') || player.includes("'/en/' +")) fail('媒体地址不能加 /en/ 前缀');
if (!player.includes('audio.load()')) fail('卡住后应 load() 同一元素');

if (!customCss.includes('padding-bottom: var(--ac-float-space')) fail('body 应预留 --ac-float-space');
if (!customCss.includes('.ac-float[hidden]')) fail('hidden 的悬浮条必须 display:none，避免盖住正文');
const hiddenRule = courseCss.slice(courseCss.indexOf('.ac-hidden-audio'), courseCss.indexOf('.ac-hidden-audio') + 280);
if (hiddenRule.includes('clip')) fail('音频元素不能再用 clip 裁成 0 像素');
if (!courseCss.includes('.ac-live-now')) fail('缺少当前句样式');

if (!ui.includes("play: '播放'") || !ui.includes("pause: '暂停'")) fail('中文按钮应是 播放/暂停');
if (!ui.includes("play: 'Play'") || !ui.includes("pause: 'Pause'")) fail('英文按钮应是 Play/Pause');

const sample = [
  { start: 0.4, end: 4.086, subtitle: 'a' },
  { start: 4.346, end: 7.343, subtitle: 'b' },
  { start: 31.088, end: 34.335, subtitle: 'c' },
];
if (cueAt(sample, 0) !== -1) fail('开播前不应落到第 0 句的 start 之前');
if (cueAt(sample, 2) !== 0) fail('句中应命中当前句');
if (cueAt(sample, 4.2) !== 0) fail('句间空隙应保持上一句，而不是闪成空白');
if (cueAt(sample, 33) !== 2) fail('0:33 应落在第三句');
if (cueAt([], 1) !== -1) fail('没有字幕时应是 -1');
if (!cues.includes('export function cueAt')) fail('cueAt 应可单测');

function countAudio(html) {
  return (html.match(/<audio\b/gi) || []).length;
}

const dist = path.join(site, 'dist');
if (fs.existsSync(dist)) {
  const zh = path.join(dist, 'audio-courses/usb-beginner/01-core-map/index.html');
  const en = path.join(dist, 'en/audio-courses/usb-beginner/01-core-map/index.html');
  if (!fs.existsSync(zh)) fail(`构建结果缺少 ${zh}`);
  else {
    const html = fs.readFileSync(zh, 'utf8');
    const n = countAudio(html);
    if (n !== 1) fail(`中文集页面应恰好 1 个 audio，实际 ${n}`);
    if (!html.includes('data-cap-now')) fail('构建后的中文页没有实时字幕');
    if (!html.includes('暂停') || !html.includes('播放')) fail('中文页按钮文案应含 播放/暂停');
    const data = html.match(/<script type="application\/json" id="ac-data"[^>]*>([\s\S]*?)<\/script>/);
    if (!data) fail('中文页缺少 ac-data');
    else {
      const payload = JSON.parse(data[1]);
      if (!payload.audio || payload.audio.startsWith('/en/')) fail(`中文音频地址异常: ${payload.audio}`);
    }
  }
  // 英文轨按 catalog 判断：已合成就要能播（同一个 <audio>、英文按钮、实时字幕、非 /en/ 前缀的媒体地址）；未合成仍是待生成页。
  const catalog = JSON.parse(read('site/src/data/audio-courses/catalog.json'));
  const enMeta = catalog.courses.find((c) => c.id === 'usb-beginner')?.episodes.find((e) => e.id === '01-core-map')?.en;
  const enReady = !!(enMeta && enMeta.status === 'ready' && enMeta.audio);
  if (!fs.existsSync(en)) fail(`构建结果缺少 ${en}`);
  else {
    const html = fs.readFileSync(en, 'utf8');
    const n = countAudio(html);
    const data = html.match(/<script type="application\/json" id="ac-data"[^>]*>([\s\S]*?)<\/script>/);
    if (html.includes('>暂停<') || html.includes('>播放<')) fail('英文页不应出现中文播放按钮');
    if (!data) fail('英文页缺少 ac-data');
    if (enReady) {
      if (n !== 1) fail(`英文已合成的集应恰好 1 个 audio，实际 ${n}`);
      if (!html.includes('data-cap-now')) fail('构建后的英文页没有实时字幕');
      if (!html.includes('>Play<')) fail('英文页按钮应是 Play');
      if (data) {
        const payload = JSON.parse(data[1]);
        if (payload.audio !== enMeta.audio || !payload.audio.startsWith('/audio-courses/') || !payload.audio.includes('/en/audio.mp3')) {
          fail(`英文音频地址异常: ${payload.audio}`);
        }
      }
    } else {
      if (n !== 0) fail(`英文未合成的集不应有 audio，实际 ${n}`);
      if (data && JSON.parse(data[1]).audio) fail(`英文待生成页不应有音频地址: ${JSON.parse(data[1]).audio}`);
    }
  }
  const cssHit = fs.readdirSync(path.join(dist, '_astro'), { withFileTypes: true })
    .filter((e) => e.name.endsWith('.css'))
    .some((e) => fs.readFileSync(path.join(dist, '_astro', e.name), 'utf8').includes('--ac-float-space'));
  if (!cssHit) fail('构建 CSS 没有 --ac-float-space');
} else {
  console.log('check-audio-player: 没有 dist，跳过构建结果（npm run build 会再跑一遍）');
}

if (errors.length) {
  console.error('check-audio-player: 失败');
  for (const e of errors) console.error('  ' + e);
  process.exit(1);
}
console.log('check-audio-player: 通过');
