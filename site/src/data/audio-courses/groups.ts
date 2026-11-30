// 首页和 /audio-courses/ 的分组。英文页只用 titleEn / blurbEn / albumEn。
// tools/audio-course/validate.py 会核对这里的课程 id 和 catalog 一致。

export interface AudioGroup {
  id: string;
  title: string;
  titleEn: string;
  blurb: string;
  blurbEn: string;
  courses: string[];
}

export const audioGroups: AudioGroup[] = [
  {
    id: 'path',
    title: '由入门到精通',
    titleEn: 'From first steps to mastery',
    blurb: '协议主干按这个顺序听：入门、进阶，然后是时序表和 Test Mode。',
    blurbEn: 'The protocol path, in order: a first pass, hubs and power, then timing tables and test mode.',
    courses: ['usb-beginner', 'usb-intermediate', 'usb-advanced'],
  },
  {
    id: 'topics',
    title: '专题',
    titleEn: 'Topic albums',
    blurb: '人机接口、Type-C 与 PD、USB 3.x。不插进上面的顺序。',
    blurbEn: 'HID, Type-C with USB PD, and USB 3.x. Separate from the path above.',
    courses: ['usb-hid', 'usb-typec-pd', 'usb-superspeed'],
  },
];

export interface AlbumEn {
  title: string;
  blurb: string;
  pageTitle: string;
  pageDesc: string;
}

export const albumEn: Record<string, AlbumEn> = {
  'usb-beginner': {
    title: 'USB beginner',
    blurb: 'Six episodes for a first pass through USB: the map, the wires and encoding, packets, descriptors, the four transfer types, and enumeration. The English voiceover uses Azure Ava. Until that file is published, this page does not play the Chinese recording.',
    pageTitle: 'USB beginner audio course',
    pageDesc: 'An English voiceover of the USB beginner course. Until it is published, this page does not play the Chinese recording.',
  },
  'usb-intermediate': {
    title: 'USB intermediate',
    blurb: 'Hubs, split transactions, suspend and remote wake, then babble and retries. The English voiceover is not on this site until the audio files are added. This page does not play the Chinese recording in its place.',
    pageTitle: 'USB intermediate audio course',
    pageDesc: 'An English voiceover on USB hubs, suspend, and error recovery. It does not play the Chinese recording while that file is missing.',
  },
  'usb-advanced': {
    title: 'USB mastery',
    blurb: 'Reset, chirp, suspend, resume, and transaction timeouts from the specification tables, then the USB 2.0 test-mode selectors. The English voiceover is pending and this page does not fall back to Chinese audio.',
    pageTitle: 'USB mastery audio course',
    pageDesc: 'An English voiceover on USB timing tables and test mode. It does not play the Chinese recording while that file is missing.',
  },
  'usb-hid': {
    title: 'HID',
    blurb: 'The human interface class: descriptors, report items, usages, boot keyboard and mouse. This album does not teach Bluetooth. The English voiceover is pending and this page does not play the Chinese recording.',
    pageTitle: 'HID audio course',
    pageDesc: 'An English voiceover on the USB HID class. It does not play the Chinese recording while that file is missing.',
  },
  'usb-typec-pd': {
    title: 'Type-C and USB PD',
    blurb: 'CC orientation, alternate modes, BC 1.2, then USB Power Delivery contracts and the PPS timers. The English voiceover is pending and this page does not play the Chinese recording.',
    pageTitle: 'Type-C and USB PD audio course',
    pageDesc: 'An English voiceover on USB Type-C and USB Power Delivery. It does not play the Chinese recording while that file is missing.',
  },
  'usb-superspeed': {
    title: 'USB 3.x and LTSSM',
    blurb: 'SuperSpeed wires and encoding, link packets, and the link training state machine. The English voiceover is pending and this page does not play the Chinese recording.',
    pageTitle: 'USB 3.x and LTSSM audio course',
    pageDesc: 'An English voiceover on USB 3.x and the link training state machine. It does not play the Chinese recording while that file is missing.',
  },
};

export function albumDurationSec(episodes: { durationSec?: number | null; status?: string }[]): number | null {
  if (!episodes.length) return null;
  if (!episodes.every((e) => e.status === 'ready' && typeof e.durationSec === 'number' && (e.durationSec as number) > 0)) return null;
  return episodes.reduce((sum, e) => sum + (e.durationSec as number), 0);
}

export function formatClock(sec: number): string {
  const total = Math.max(0, Math.round(sec));
  const s = total % 60;
  const m = Math.floor(total / 60);
  if (m >= 60) {
    const h = Math.floor(m / 60);
    return `${h}:${String(m % 60).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }
  return `${m}:${String(s).padStart(2, '0')}`;
}
