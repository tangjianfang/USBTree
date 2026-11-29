// 构建期取中文文案（默认语言）；键不存在直接报错，防止漏翻
import learn from '../generated/learn.json';
const dict: Record<string, { zh: string; en: string }> = (learn as any).i18n;
export function T(k: string, v?: Record<string, unknown>) {
  const e = dict[k]; if (!e) throw new Error(`学习中心 i18n 缺少键：${k}`);
  let s = e.zh; for (const [a, b] of Object.entries(v || {})) s = s.split(`{${a}}`).join(typeof b === 'string' && b.startsWith('@') ? T(b.slice(1)) : String(b));
  return s;
}
export const V = (v?: Record<string, unknown>) => (v ? JSON.stringify(v) : undefined);
