// SVG → PDF / PNG（无头 Chrome）。用法：
//   node render.mjs pdf in.svg out.pdf <wmm> <hmm>
//   node render.mjs png in.svg out.png <wpx> <hpx>
// 依赖：puppeteer-core（POSTER_TOOLS/node_modules）与本机 Chrome（CHROME 环境变量或 google-chrome）。
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const req = createRequire(path.join(process.env.POSTER_TOOLS || process.cwd(), 'noop.js'));
const puppeteer = req('puppeteer-core');
const [mode, inp, out, w, h] = process.argv.slice(2);
const svg = fs.readFileSync(inp, 'utf8');
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox', '--font-render-hinting=none'] });
const page = await browser.newPage();
if (mode === 'pdf') {
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>@page{size:${w}mm ${h}mm;margin:0}html,body{margin:0;padding:0}svg{display:block;width:${w}mm;height:${h}mm}</style></head><body>${svg}</body></html>`;
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluateHandle('document.fonts.ready');
  await page.pdf({ path: out, preferCSSPageSize: true, printBackground: true });
} else {
  const W = +w, H = +h, dpr = 1;
  await page.setViewport({ width: W, height: H, deviceScaleFactor: dpr });
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;overflow:hidden}svg{display:block;width:${W}px;height:${H}px}</style></head><body>${svg}</body></html>`;
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluateHandle('document.fonts.ready');
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: W, height: H }, omitBackground: false });
}
await browser.close();
