// 当前句：开始时间已到的最后一句。句与句之间的空隙（口播里大约 0.26 秒）
// 仍算上一句，避免字幕和锁屏标题每两三秒闪成空白。
export function cueAt(cues, t) {
  if (!Array.isArray(cues) || !cues.length || !Number.isFinite(t)) return -1;
  let hit = -1;
  for (let i = 0; i < cues.length; i++) {
    const start = cues[i] && cues[i].start;
    if (start == null || !Number.isFinite(Number(start))) break;
    if (t + 0.05 >= Number(start)) hit = i;
    else break;
  }
  return hit;
}
