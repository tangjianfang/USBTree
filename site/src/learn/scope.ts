import { data } from './engine';
/** 把范围值转成模块 id 集合 */
export function scopeMods(v: string): Set<string> {
  const d = data();
  if (v.startsWith('track:')) return new Set(d.tracks.find((t: any) => t.id === v.slice(6))?.modules ?? []);
  if (v.startsWith('cat:')) return new Set(d.modules.filter((m: any) => m.category === v.slice(4)).map((m: any) => m.id));
  if (v.startsWith('m:')) return new Set([v.slice(2)]);
  return new Set(d.modules.map((m: any) => m.id));
}
/** URL 参数 ?m= / ?track= / ?cat= → 范围值 */
export function scopeFromURL(): string | null {
  const u = new URLSearchParams(location.search);
  return u.get('m') ? `m:${u.get('m')}` : u.get('track') ? `track:${u.get('track')}` : u.get('cat') ? `cat:${u.get('cat')}` : null;
}
