---
name: usb-audio-course
description: "Turn the USBTree knowledge base into a spoken Chinese course with subtitles, covers, an upload pack, and website player data. Use it when adding a course, editing a script, running a dry-run before synthesis, synthesizing on a machine that has the Azure key, or checking that the player data matches the script. Do not use it to upload to any platform, and do not change the Azure speech resource or the voice name."
---

# USB audio course

This is a spoken course, not a reading of the knowledge-base articles. Tables, figures, and code are explained in words. A number that is spoken has to come from an article in this repo, or from a specification section that article already cites. Anything that cannot be traced is marked to-be-verified and is not spoken.

The course that exists now is [USB beginner](../../audio-courses/usb-beginner/course.yaml): the first six modules of the general track, in the same order as `tracks.general` in [curriculum.yaml](../../site/data/learn/curriculum.yaml).

Entry point: [tools/audio-course/course.py](../../tools/audio-course/course.py).

## 0. Before you start

- Synthesis runs on another machine that already has `~/.azure-speech/env`. Dry-run and export do not need the key.
- The script reads the key and never prints it. The key file should be readable only by the current user.
- The voice stays `zh-CN-Xiaochen:DragonHDLatestNeural`, region `southeastasia`, on the Speech F0 resource. Do not switch to Dragon HD Omni or Flash, and do not move to a paid SKU.
- Dragon HD has no WordBoundary events. Subtitle times come from the sample count of each sentence's PCM, plus the inserted silences. One spoken sentence is one subtitle cue, short enough to read on a phone (at most 42 code points).
- You need `ffmpeg` and `ffprobe`. Covers need `cairosvg` and WenQuanYi Micro Hei or Noto Sans CJK.
- Do not commit silent or placeholder MP3 files. Do not put WAV on the website. Do not put a video file in the course directory or the site pack.
- F0 is about 20 REST calls per minute, with no batching. Neural speech is about 500,000 characters per month. The dry-run prints the share of that budget and warns at 80 percent.

## 1. Pick the course from the curriculum

1. Open `site/data/learn/curriculum.yaml` and choose one track.
2. Copy `audio-courses/usb-beginner/` to a new directory and change `id`, `track_id`, and `modules` in `course.yaml`.
3. `modules` must be one contiguous slice of that track, in the track's order.
4. A lesson whose name is a cheat sheet, or whose path contains `tech-doc/`, goes in that episode's `shownotes_only`. It is not its own episode.
5. The album introduction is at least 50 characters and says the voice is synthesized. Episode titles are at most 40 characters and start with the episode number.

A later course (the rest of the general track, HID, or Type-C/PD) is a new `course.yaml`. It is not an endless extension of this album.

## 2. Gather the lessons

```bash
python3 tools/audio-course/course.py gather usb-beginner
```

This lists each module's lessons, strips the knowledge-tree navigation boilerplate, and turns a Mermaid figure into a one-line note. Cheat sheets and tech-doc files are marked as show notes.

## 3. Write the script

Each episode is one Markdown file:

- Front matter: `id`, `module`, `title`, `cover`, `sources`, and optional `shownotes_only`.
- A spoken section with an opening, what the listener will learn, the teaching chapters, a recap, and a tease of the next episode.
- Each bullet is one subtitle and one synthesis request.
- A special pronunciation goes on the next indented line and is not run through the pronunciation rules again.
- A specification table with four columns: claim, source, note, status.
- Show notes with links for a human reader.

The first spoken line says the voice is synthesized. Number ranges use an en dash, not a tilde.

Pronunciation rules live in `tools/audio-course/spoken.py`. They were copied from `spoken()` in `tools/gen_tts.py` and from `videos/tools/voiceover.py`. Do not edit those two files.

## 4. Check the facts

Only three statuses are allowed: checked against a specification section already cited in the repo, stated in the knowledge tree without a section number, or `to be verified`. A to-be-verified row says it is not spoken, and the spoken text does not say that it is unverified.

Facts this album has to keep: TATTDB is at least 100 ms (USB 2.0 section 7.1.7.3, figure 7-29). A PING response is ACK or NAK, not NYET. Data payload limits are 8 bytes at low speed, 1023 at full speed, and 1024 at high speed (section 8.4.4). Bits 12-11 of `wMaxPacketSize` apply to high-speed isochronous and interrupt endpoints (sections 9.6.6 and 5.7.4). Bit stuffing runs from the last 1 of SYNC through the PID and CRC, and the EOP is not stuffed. If the last six bits of the CRC are 1s, a stuffed 0 is inserted after the CRC and before the EOP (sections 7.1.9 and 8.3.5). Setup recipients are device, interface, endpoint, and other, and the remaining codes are reserved.

Do not speak the article count, a 10 ms firmware deadline after reset, a synthesized PID byte, 12500 bit times in a full-speed frame, or the retracted Chirp timings.

## 5. Estimate before synthesis

```bash
python3 tools/audio-course/course.py self-test
python3 tools/audio-course/course.py --dry-run usb-beginner
```

The output is the sentence count, the spoken character count, the estimated minutes (speech plus gaps), and the estimated F0 REST calls. The default rate is 4.2 characters per second. That is an estimate. After the first real synthesis, set `chars_per_sec` in `course.yaml` from the measured sentence lengths.

This step does not call Azure.

## 6. Synthesize sentence by sentence

Only on a machine that has the key:

```bash
python3 tools/audio-course/course.py synth usb-beginner
python3 tools/audio-course/course.py synth usb-beginner --episode 01-core-map
```

The preferred format is `riff-48khz-16bit-mono-pcm`. If that format or this voice returns HTTP 400, 401, or 403, fall back to `riff-24khz-16bit-mono-pcm` (the same format `gen_tts.py` uses) and record it in that episode's `synth-format.json`. Do not change the voice or the SKU to get around the error.

`format_status: preferred-not-yet-tried` in `course.yaml` means 48 kHz has not been tried with this voice yet. After a real attempt, write down the format that was actually used.

The cache is `~/.cache/usbtree-audio-course`. Requests are spaced for F0's 20 calls per minute. A cache hit does not call the service again.

## 7. Assemble one episode

The assembler inserts the gaps from `course.yaml` before the episode, between sentences, between chapters, and after the last sentence. The timeline is those silences plus each sentence's PCM duration. There is no word-level timing.

The WAV master is written under `audio-courses/<id>/masters/` and is gitignored.

## 8. Export

`python3 tools/audio-course/course.py export usb-beginner` also works before any audio exists. It:

- Rasterizes square covers at 1400 and 960. The PNGs are committed and stay under 3 MB. The background is `#0e1116` and the accent is `#0f766e` / `#2dd4bf`. No QR code, no chat id, and no badge that claims the album is a featured pick.
- Writes the album introduction, the upload checklist, and each episode's transcript and blurb under `publish/`.
- Writes `timing.json` with null start and end times when there is no audio yet. It does not write a fake SRT.
- Builds `album-text.zip` without audio. A zip of the whole album at 128 kbps would exceed the website's per-file limit, so it does not go on Pages.
- If an episode has been synthesized and is under 24 MiB, copies `audio.mp3` and the subtitles into `site/public/audio-courses/`.
- Updates `site/src/data/audio-courses/catalog.json`. The player data does not include the pronunciation script.

Encoding: the platform file and the website file are the same CBR 128 kbps MP3 when it fits, with `-write_xing 0` and ID3v2, artist USBTree. Above 24 MiB, the website file is re-encoded at 96 kbps, then 64 kbps. If seeking fails on iPhone Safari, use the older `gen_tts.py` pattern: 24 kHz, 40 kbps, `-write_xing 0`, and `-id3v2_version 0`.

Suggested tags are USB, hardware, computers, protocol, and beginner. One help page is often quoted as 5 tags of at most 8 Chinese characters. Another page says 10 tags of 15 characters. Neither was rechecked against the live form. The person uploading should follow the form they see.

## 9. Validate

```bash
python3 tools/audio-course/course.py validate usb-beginner
```

This checks the script, the specification table, the title length, the synthesized-voice disclosure, the cover size, the subtitle length, and that the player data hash matches the scripts. When an MP3 exists, it also compares the ffprobe duration with the last cue and rejects a file whose average level looks like silence. No audio and no fake subtitles is a valid not-yet-synthesized state.

`tools/validate.sh` item 17 runs this check. Item 16 is still the English-site visible-Chinese scan. Do not renumber item 16 and do not relax it.

## 10. Website player

After export:

```bash
cd site && npm run build
python3 scripts/check_links.py dist
python3 ../tools/check_en_locale.py
```

The player is at `/audio-courses/` and `/audio-courses/usb-beginner/`. The English site uses `/en/audio-courses/`. Controls, downloads, and status labels there are English. The spoken lines, show notes, and specification table stay on the Chinese page, linked from the English page, because the English HTML scan rejects visible Chinese outside the language-name allowlist. Until the voice exists, the page does not render an `audio` element.

`withLocale` in `site/src/learn/locale.ts`, and `prefixHref` in `site/scripts/prepare.mjs`, skip `mp3`, `wav`, `srt`, and `lrc` by extension so an English page does not rewrite those files under `/en/`. HTML pages under `/audio-courses/` still receive the `/en` prefix.

Nothing here uploads. `export` and `synth` do not sign in to any platform.
