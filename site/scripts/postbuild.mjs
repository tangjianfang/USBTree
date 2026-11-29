#!/usr/bin/env node
// 构建后：把给 AI / 离线阅读的原始文件原样放进 dist（Pagefind 不索引它们）。规范 PDF/ZIP 一律不发布。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(SITE, '..');
const DIST = path.join(SITE, 'dist');
const copy = (from, to) => { fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(from, to); };
let n = 0;
for (const [dir, re] of [['tech-doc', /\.(html|md)$/], ['ai-kb', /\.md$/], ['graph', /\.(yaml|mmd)$/]]) {
  for (const f of fs.readdirSync(path.join(ROOT, dir))) {
    if (!re.test(f) || f === 'README.md') continue;
    copy(path.join(ROOT, dir, f), path.join(DIST, dir, f)); n++;
  }
}
copy(path.join(ROOT, 'LICENSE'), path.join(DIST, 'LICENSE.txt'));
copy(path.join(SITE, 'src/generated/graph.json'), path.join(DIST, 'data/graph.json'));
// 例外：posters/ 下由 posters/build.sh 生成的架构图海报 PDF（usb-architecture-*.pdf）是本仓库自有作品，照常发布。
// 音频课的 album-text.zip 是口播稿和封面的文本包，不是规范 ZIP。
const POSTERS = path.join(DIST, 'posters');
const ownPoster = (d, name) => d === POSTERS && /^usb-architecture-a[1-4](-bleed3mm)?\.pdf$/.test(name);
const ownAudioPack = (d, name) => name === 'album-text.zip' && d.split(path.sep).includes('audio-courses');
const purge = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
  const p = path.join(d, e.name);
  if (e.isDirectory()) purge(p);
  else if (/\.(pdf|zip)$/i.test(e.name) && !ownPoster(d, e.name) && !ownAudioPack(d, e.name)) fs.rmSync(p);
} };
purge(DIST);
const html = (d) => fs.readdirSync(d, { withFileTypes: true }).reduce((a, e) => a + (e.isDirectory() ? html(path.join(d, e.name)) : e.name.endsWith('.html') ? 1 : 0), 0);
const baked = JSON.parse(fs.readFileSync(path.join(SITE, 'src/generated/build.json'), 'utf8'));
const versionPath = path.join(DIST, 'version.json');
if (!fs.existsSync(versionPath)) {
  console.error('postbuild: dist/version.json 缺失（public/version.json 未打进产物）');
  process.exit(1);
}
const published = JSON.parse(fs.readFileSync(versionPath, 'utf8'));
if (published.sha !== baked.sha || published.time !== baked.time) {
  console.error(`postbuild: version.json ${published.sha} ${published.time} 与页面构建标记 ${baked.sha} ${baked.time} 不一致`);
  process.exit(1);
}
console.log(`postbuild: 原样文件 ${n} 个；HTML ${html(DIST)} 个；版本 ${published.sha} ${published.time}`);
