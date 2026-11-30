---
name: usbtree-iterate
description: "Run one verified batch across USBTree. Use when the user wants to complete, harden, or iterate the knowledge tree, graph, learn dashboard, tools hub, videos, audio courses and player, posters, the English site, site chrome, or the live site at https://usbtree.gumuhub.com. Review, verify, implement, and validate; the coordinator deploys only after an independent check. Do not use it to fix everything in one change, to revive the evolve driver, or to start the EP-4 communication console."
---

# USBTree internal iteration

One invocation is one round: one verified batch small enough for one pull request. Do not fix every finding in that pull request, and do not start an infinite loop or a thousand-round driver. Do not add another driver under `scripts/`. The change that added this skill only adds the skill. It does not merge and it does not deploy.

The implementer does steps 1–4, opens the pull request, hands the coordinator the full 40-character HEAD that passed validation, and stops. The coordinator does not change that SHA. The coordinator reads that commit's CI logs, then does step 5. After something is verified, apply the recommended decision and continue. Do not stop to ask, except for the stops named below.

These need an explicit yes from the user first: rewriting git history or force-pushing, deleting data, sending a message outside the repository, and paying. A voice that needs a paid SKU is also a stop: tell the user.

## Scope

In a round, look at every surface below that can bear on the finding:

- Knowledge-tree articles, `graph/`, the learn dashboard and quiz, the tools hub, videos, audio courses and the player, posters
- `i18n/en/` and the site under `/en/`
- Site chrome, and Safari on iPhone. The owner checks on iPhone 15 Pro Safari, including Private Browsing. The layout to check is about 393×852 CSS pixels.
- `bash tools/validate.sh`, the site build, and the link check
- The live site <https://usbtree.gumuhub.com> in both locales

Touch the companion repository [usb-labs](https://github.com/tangjianfang/usb-labs) only when the finding is about a lab page this repository publishes: `site/content/labs/`, `site/data/labs.yaml`, and the live `/labs/` pages. Do not start EP-4 from this skill, and do not start the usb-labs engineer communication console (see [epics](../../docs/epics.md)).

Do not revive the driver recorded in the [evolve log](../../docs/evolve-log.md). Its status is terminated on 2026-09-10, the pointer is void, and the scripts are under `scripts/retired/`. Record rounds in the [iteration log](../../docs/iterate-log.md). When a listed item changes status, update section 5 of the [roadmap](../../docs/platform-roadmap.md), the in-progress table.

## 1. Review

Find real problems, or propose a feature. Look at each source that applies:

- The live Chinese site and `/en/`
- [platform-roadmap.md](../../docs/platform-roadmap.md) and [epics.md](../../docs/epics.md)
- Open issues in this repository
- [COVERAGE.md](../../COVERAGE.md) and in-body items still marked `to be verified`
- `bash tools/validate.sh`, and the link check from `cd site && npm ci && npm run build`
- iPhone width and iOS Safari (player seeking, cache, Private Browsing)
- The player, the audio course, and the learn dashboard UI
- Recent reports from the user

Mark each item as a bug or a feature, and attach evidence: a URL, a file, a screenshot note, command output, or a specification section. An item with no evidence does not enter the batch. Do not widen the round into a new topic album, a new publishing platform, or a paid Azure SKU unless the user asked for that in this round.

Take only a batch that fits in one small pull request. Take reproduced bugs first. Leave other verified items in the log for a later round. Do not push to a branch that already belongs to someone else's open pull request.

## 2. Verify

Reproduce a bug. For a feature, confirm it is missing, and that the roadmap, a user request, or a clear product gap says it should exist. Drop anything that does not verify, and write down why.

A specification number has to match a USB-IF, Bluetooth SIG, or platform citation already in this repository, or a passage extracted from the local specification cache with `bash tools/spec_extract.sh`. Otherwise mark it `to be verified` and do not invent the number. The Chinese articles use `待核实` for that mark. The facts below are locked. Do not rewrite them:

| Fact | Source |
|---|---|
| TATTDB ≥ 100 ms | USB 2.0 §7.1.7.3 Fig 7-29 |
| A PING response is ACK or NAK, not NYET | USB 2.0 §5.8.4 / §8.5.1 |
| Data payload LS ≤8 / FS ≤1023 / HS ≤1024 | USB 2.0 §8.4.4 |
| Bits 12–11 of `wMaxPacketSize` apply to high-speed isochronous and high-speed interrupt. Additional transactions 0/1/2 mean 1/2/3 per microframe | USB 2.0 §9.6.6 / §5.7.4 |
| Bit stuffing runs from the last 1 of SYNC through the PID and the CRC. The EOP is not stuffed. If the last six bits of the CRC are 1s, a stuffed 0 is inserted after the CRC and before the EOP | USB 2.0 §7.1.9 / §8.3.5 |
| `tPPSRequest` max 10 s. `tPPSTimeout` min 12.0 / typ 13.5 / max 15.0 s. Do not use `tSenderResponse` as the keep-alive window | PD R3.3 Table 7.10 |
| Setup `bmRequestType`: D6–D5 is the type, D4–D0 is the recipient. 00000 device, 00001 interface, 00010 endpoint, 00011 other, 00100–11111 reserved | USB 2.0 Setup |
| Type-C `tCCDebounce` ≈100–200 ms | Type-C Table 4-34 |

Write a range with an en dash `–` (U+2013). Do not write a range with `~`. In Markdown that character starts strikethrough.

## 3. Implement

Keep the knowledge in repository folders. A zip is not the only copy. Draw diagrams in the mermaid or SVG style already used here. Node labels are English. Where a figure already has a Chinese `caption` and `caption_en`, fill both. Do not invent a new caption format.

Do not weaken the numbering in `tools/validate.sh`. Item 16 stays `python3 tools/check_en_locale.py`. Item 17 stays `tools/audio-course/course.py validate`. Do not weaken `_check_measured` in `tools/audio-course/validate.py`, and do not weaken the English-locale checker. Do not hide a leak by growing `tools/en-locale-fallbacks.txt`. Visible Chinese on `/en/` is handled by [en-locale-visible-zh](../en-locale-visible-zh/SKILL.md). If a round edits the statistic sentences in the README, run `python3 tools/gen_stats.py --check`. Do not invent article counts.

Do not commit specification PDFs or ZIPs. Do not print a secret into a log, a command line, or a commit message. Do not change the Azure Speech resource: name `usbtree-speech`, SKU SpeechServices F0, region `southeastasia`. The Chinese voice stays `zh-CN-Xiaochen:DragonHDLatestNeural`. English course audio and site narration use the standard neural voice `en-US-AvaMultilingualNeural` only. Do not use Dragon HD, Omni, or Flash for English. If a voice needs a paid SKU, stop and tell the user.

Do not resynthesize the beginner Chinese course mp3 files already in the tree (`audio.mp3` for `01-core-map` through `06-core-enum` under `site/public/audio-courses/usb-beginner/`). Do not auto-upload to Ximalaya or to a short-video platform.

English course audio is the lowest priority (user, 2026-11-30). A round must not block on it. A pending English course with no fake SRT, no silent mp3, and no `<audio>` element is a valid state.

Site media URLs stay unprefixed: `/img`, `/audio`, `/assets`, `/audio-courses/...`. Do not write `/en/audio-courses/` or `/en/img/`. An English course file, when one exists, is `/audio-courses/<course>/<ep>/en/audio.mp3`. The per-file Pages limit is 25 MiB. Do not put a WAV or `vertical.mp4` on the site. Touch no Cloudflare Pages project other than `usbtree`.

## 4. Validate

The implementer finishes every item below on the pull-request HEAD, then hands that full 40-character SHA to the coordinator:

1. `bash tools/validate.sh` is 17/17.
2. `cd site && npm ci && npm run build` succeeds with 0 broken links (`npm run check`, and the check in the site workflow).
3. Read the CI logs for this pull-request HEAD (`.github/workflows/validate.yml` and `.github/workflows/site.yml`). A green check has to belong to this SHA.
4. Look at the change on a narrow screen and in both locales, wherever it is visible. For player, cache, or Private Browsing changes, check the behavior the owner sees on iPhone 15 Pro Safari.
5. If the beginner Chinese mp3 files are still in the tree, `sha1sum site/public/audio-courses/usb-beginner/*/audio.mp3` matches the hashes from the start of the round.
6. Walk the original bug again and show it fixed, or show the feature working.

If any item fails, do not ask the coordinator to deploy.

## 5. Deploy

Only the coordinator does this, and only after an independent check of that 40-character HEAD. The implementer does not merge and does not deploy.

1. Confirm the pull-request HEAD is still the reviewed 40-character SHA, with no newer commit. Squash-merge that pull request. Do not force-push. Do not amend a commit that has been pushed.
2. Deploy from that merge commit on `main`, not from the pull-request branch. On that commit, run:

```bash
cd site && npm ci && npm run build
npx wrangler@4 pages deploy dist --project-name=usbtree --branch=main
```

The `dist` argument is the same one `.github/workflows/site.yml` and `site/README.md` use. The build writes the merge commit's 7-character SHA into `/version.json` (`sha`, `time`, and `iso` from `site/scripts/build-info.mjs`).

3. Purge the Cloudflare cache. The prefix is the host only. The request body is `{"prefixes":["usbtree.gumuhub.com/"]}`. Do not send `https://usbtree.gumuhub.com/`. That is error 1119. Do not print the API token.
4. Check the live site with a browser User-Agent. Bare Python urllib receives 403. The `sha` in `/version.json` equals `git rev-parse --short=7` of that merge commit. The build stamp on `/` and on `/en/` is that same SHA. `/en/version.json` is not a version file. Open the changed pages in both locales.
5. Give the user one report in Chinese. Use the level-3 heading in section 5 of the Chinese copy of this skill as the report title, and do not translate that title. The report says what was found, what verification kept or dropped, what shipped, the live short SHA, and the time in Asia/Shanghai. Do not report that the pull request is open, that CI is green, or that you are still waiting.

If the live check fails, do not report success. Fix forward with a new commit, or redeploy the previous known-good build of `main`. Do not force-push, and do not modify the merge commit that was already pushed.

## Record

In the pull request, the implementer appends one row to the [iteration log](../../docs/iterate-log.md): the findings, what verification kept or dropped, and the verified 40-character HEAD. In the Chinese report, the coordinator adds the live short SHA and the Asia/Shanghai time, and fills those two fields into the same row. A follow-up that writes those two fields into the repository is a commit that touches only this log. Do not deploy again for that commit, and do not force-push. The live SHA is the one `/version.json` serves.

## Fallback

Drop an item that fails verification, write down why, and do not implement it. If the whole round is dropped, update the iteration log only. Do not open an empty pull request, and do not deploy.
