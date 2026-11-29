---
name: en-locale-visible-zh
description: Keep English mode free of visible Chinese. Use when a page under /en/ shows Chinese titles, sidebar labels, tool copy, map prerequisites, or other chrome, or when adding a string that English mode will render.
---

# English mode: no visible Chinese

Chinese stays the source language. English mode reads a parallel string. A component that prints `.title`, `.goal`, or `.desc` on an English page is a bug even when the dashboard chrome around it is already English.

## What to scan

1. Build the site (`cd site && npm run build`) and read `site/dist/en/**/*.html` with `python3 tools/check_en_locale.py`. The script strips `script` and `style`. It still reads visible text, `alt`, `aria-label`, `title`, and description meta tags. Do not skip `/en/learn/`, `/en/tools-hub/`, or the sidebar.
2. Before a build, the same script (with `--allow-missing-dist`, which `tools/validate.sh` passes) checks the sources below. `tools/validate.sh` is the hard check. The site workflow runs the script again after the build, without the flag, so the HTML scan is a real gate.
3. Search `site/src` for a learn or map template that joins `.title` with `、`. `site/src/pages/learn/map.astro` must call `pickTitle` and an English comma, the way `PathTree.astro` does.

## Where the English strings live

| What the reader sees | English source | How it is chosen |
|---|---|---|
| Article body and title | `i18n/en/<same path as the Chinese file>` | `prepare.mjs` `readLocale`. A missing twin falls back to the Chinese article. |
| Module title and goal | `i18n/en/learn/modules.yaml` (`title`, `goal`) | `prepare-learn.mjs` writes `titleEn` / `goalEn`. Pages and `dash.ts` use `pickTitle`. |
| Lesson title | the English article's frontmatter `title` | `LearnPage.astro` must keep `titleEn` in the embedded JSON. Dropping it makes the dashboard fall back to `.title`. |
| Quiz and cards | `i18n/en/learn/quiz/*.yaml`, `i18n/en/learn/cards.yaml` | `qEn`, `explainEn`, `optionsEn`, `frontEn`, `backEn` |
| Dashboard chrome, category, stage, track | `site/data/learn/i18n.yaml` (`en:` on each string; `categories` / `stages` / `tracks`) | `T()` / `<I>`. Do not render `curriculum.yaml` `label` on an English page. |
| Starlight sidebar and directory labels | `site/scripts/i18n-copy.mjs` (`DIR_LABEL_EN`, `NAV_EN`, `SHEET_EN`) and `navLabel()` | Chinese URL pathnames stay. Only the visible label changes. |
| Tool names, descriptions, pros, limits | `site/src/data/tools/_en.yaml` (keyed by id) | The Chinese YAML is unchanged. `tools-hub.mjs` `pick()` shows the overlay on `/en/`. Exact `待核实` / `待补充` render as “to be verified” / “to be filled in”. |
| Knowledge-graph node name | glossary stem in `90-附录/01-术语表.md`, or the English article title when that article is the entity's only `docs` | `prepare.mjs` `entityName`. Do not invent a spec term. A shared article does not rename every entity on it. |
| Zoom and poster chrome | `MermaidZoom.astro`, `PosterGallery.astro` | Branch on `Astro.currentLocale` / `isEnPath`. |
| Code-block copy button and terminal label | `site/src/content/i18n/en.json` | Starlight's built-in English dictionary has no `expressiveCode.*` strings, so they otherwise fall back to zh-CN. |

`pickTitle(en, item)` is `item.titleEn` when `en` is true and `titleEn` is non-empty, otherwise `item.title`. Client code that runs on `/en/` uses the same rule (`runner.ts` `localizeItem`, `dash.ts`). A session title stored in the browser can stay as the reader left it.

## Allowed Chinese on `/en/`

Recorded in `tools/en-locale-fallbacks.txt`. The checker fails if the set grows or shrinks without an edit to that file.

- The language-picker autonym `简体中文`, and the learn-page toggle whose label is the single character `中`.
- A Chinese pathname inside an href, a `doc-path`, inline code, or a mermaid node id whose visible label is already English.
- An article with no `i18n/en` twin, so the body stays Chinese. `ai-kb/` (except the README, which is a site page), `tech-doc/llms-full.md`, and `posters/README.md` are known non-site fallbacks. Do not expand them just to turn the checker green.
- The caption transcript on `/en/videos/` (`<details>`). Narration is Chinese on purpose. The page chrome is not exempt.
- A graph entity listed under `graph:` in the fallback file. Relation notes inside the graph JSON are not visible labels and are not translated here.

UI chrome, learn titles, map prerequisites, the tools hub, and sidebar labels are never an allowed fallback.

## Procedure

1. Reproduce on a built `/en/` page. Note whether the Chinese is chrome, a title, or an untranslated article body.
2. If it is chrome or a title, add the English string in the source from the table. Do not replace the Chinese source.
3. If it is an article with no twin, either add `i18n/en/<path>` or, when it is a known non-site fallback, leave it and keep the fallback file honest.
4. For a graph name, translate only from the glossary or from a unique article's English title. Otherwise keep the Chinese name and add its id to the fallback file.
5. Run `python3 tools/check_en_locale.py --allow-missing-dist`, then `cd site && npm run build` and `python3 tools/check_en_locale.py`. Both must pass. `bash tools/validate.sh` includes the source half.

## Honesty

- Do not hide a leak by widening the fallback file or by skipping `/en/learn/`, `/en/tools-hub/`, or the sidebar.
- Do not guess a specification term so a graph node looks translated. A mixed name that already contains an English token plus a Chinese gloss stays Chinese until a glossary line or a unique article title gives the English.
- Ranges use an en dash (`–`, U+2013). Unverified stays `待核实` in the Chinese data and “to be verified” on `/en/`.
- Spec numbers do not change. This skill does not regenerate audio, re-render Manim, or edit Azure voices.
