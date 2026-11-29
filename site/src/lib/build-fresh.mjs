// 纯函数：眼前这份页面的提交号，和刚拉到的 /version.json 是否同一构建。
// 形状不对或网络层没给到合法 SHA 时返回 unknown，调用方仍显示页面里烤进去的时间和版本。
const SHA = /^[0-9a-f]{7,40}$/;

export function judgeFreshness(pageSha, remote) {
  if (!remote || typeof remote !== 'object') return { state: 'unknown' };
  const sha = remote.sha;
  if (typeof sha !== 'string' || !SHA.test(sha)) return { state: 'unknown' };
  if (typeof pageSha !== 'string' || !SHA.test(pageSha)) return { state: 'unknown' };
  if (sha === pageSha) return { state: 'current' };
  return { state: 'stale', remoteSha: sha };
}
