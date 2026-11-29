// 这次构建对应的 git 提交：短 SHA + 提交时间（Asia/Shanghai，分钟）。
// 写入 src/generated/build.json（打进首页 HTML）和 public/version.json（部署后给页面核对）。
// 两者同一次生成，所以页面上的版本号就是这份 HTML 所属的构建。
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

export function formatShanghai(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(d);
  const g = (t) => parts.find((p) => p.type === t)?.value || '';
  let hour = g('hour');
  if (hour === '24') hour = '00';
  const s = `${g('year')}-${g('month')}-${g('day')} ${hour}:${g('minute')}`;
  return /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(s) ? s : '';
}

function git(root, args) {
  return execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
}

export function readBuildInfo(root) {
  let sha = '';
  let iso = '';
  try {
    sha = git(root, ['rev-parse', '--short=7', 'HEAD']);
    iso = git(root, ['log', '-1', '--format=%cI', 'HEAD']);
  } catch {
    sha = '';
    iso = '';
  }
  if (!/^[0-9a-f]{7,40}$/.test(sha)) sha = 'unknown';
  let time = formatShanghai(iso);
  if (!time) {
    const now = new Date();
    iso = now.toISOString();
    time = formatShanghai(iso);
  }
  return { sha, time, iso };
}

export function writeBuildInfo(root, genDir, publicDir) {
  const info = readBuildInfo(root);
  const text = `${JSON.stringify(info)}\n`;
  fs.mkdirSync(genDir, { recursive: true });
  fs.writeFileSync(path.join(genDir, 'build.json'), text);
  fs.mkdirSync(publicDir, { recursive: true });
  fs.writeFileSync(path.join(publicDir, 'version.json'), text);
  return info;
}
