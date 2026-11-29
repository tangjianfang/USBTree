// 页面语言由 URL 决定：/en/… 为英文，其余为中文。进度仍用去掉 /en 的路径，两套语言共用已读记录。
export type SiteLang = 'zh' | 'en';

export function isEnPath(pathname: string): boolean {
  return pathname === '/en' || pathname.startsWith('/en/');
}

export function siteLang(pathname: string): SiteLang {
  return isEnPath(pathname) ? 'en' : 'zh';
}

export function barePath(pathname: string): string {
  if (pathname === '/en' || pathname === '/en/') return '/';
  return pathname.startsWith('/en/') ? pathname.slice(3) : pathname;
}

const ASSET = /^\/(audio|assets|_astro|data|img)(\/|$)/;

export function withLocale(en: boolean, href: string): string {
  if (!en || !href.startsWith('/') || href.startsWith('//') || href.startsWith('/en/') || href === '/en') return href;
  const hashAt = href.indexOf('#');
  const queryAt = href.indexOf('?');
  const cut = [hashAt, queryAt].filter((n) => n >= 0).sort((a, b) => a - b)[0] ?? href.length;
  const pathOnly = href.slice(0, cut);
  if (ASSET.test(pathOnly)) return href;
  if (/\.(mp4|webm|mp3|wav|png|jpe?g|svg|gif|webp|vtt|srt|lrc|pdf|zip|ya?ml|json|txt|mmd|md|html|pcapng?)$/i.test(pathOnly)) return href;
  return '/en' + href;
}

export function pickTitle(en: boolean, item: { title?: string; titleEn?: string } | null | undefined): string {
  if (!item) return '';
  return en && item.titleEn ? item.titleEn : (item.title || '');
}
