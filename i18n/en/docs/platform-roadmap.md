# USBTree platform roadmap

> Goal: upgrade USBTree from a “Chinese USB knowledge tree” into a **world-class USB knowledge-sharing platform**: knowledge base, learning, tools, labs, multimedia, and community in one, with every fact traceable to an official specification.
> This document is the platform-level plan and progress sheet (the single source of truth). Every stage has acceptance checkpoints that can be ticked. Last updated: 2026-11-29.

## 1. Benchmarks: what to learn from the best references

| Reference | Where it is strongest | What USBTree takes from it |
|---|---|---|
| [MDN Web Docs](https://developer.mozilla.org/zh-CN/) | A uniform page structure, compatibility data tables, and a community maintenance and review process | A fixed template for each kind of page; **the tool library is driven by structured data** (similar to MDN’s browser-compat-data); a public contribution process |
| [USB in a NutShell (Beyond Logic)](https://www.beyondlogic.org/usbnutshell/usb1.shtml) | Points, by reader role, at which chapters of the specification to read, with a very low barrier to entry | Learning paths split by role (firmware / driver / host application / test) |
| [USB-IF document library](https://www.usb.org/documents) and [compliance tools](https://www.usb.org/compliancetools) | The only authoritative source of specifications and official tools | Facts cite only official sources; specification direct links and official tool versions are checked by date |
| [Linux kernel USB documentation](https://docs.kernel.org/usb/index.html), [Microsoft USB driver documentation](https://learn.microsoft.com/windows-hardware/drivers/usbcon/) | First-hand material on platform implementation detail and APIs | Platform chapters link to first-hand documents item by item, and sample code can be run |
| [Total Phase blog](https://www.totalphase.com/blog/), [Ellisys technology pages](https://www.ellisys.com/technology/), [Teledyne LeCroy technical library](https://www.teledynelecroy.com/support/techlib/) | Explains protocol problems with real captures, case-driven | Practical tool cases: complete data, analysis steps, official screenshots (source noted) |
| [Wireshark USB capture guide](https://wiki.wireshark.org/CaptureSetup/USB) | Community-maintained, with clear steps per platform | Software capture gives reproducible steps and sample files per platform |

**Differentiation**: Chinese; a knowledge tree + a relation graph + executable skills (skills/) + a matching implementation (usb-labs) + code videos + a learning dashboard, and `to be verified` is published as a first-class mark.

## 2. Information architecture

| Section | Address | Contents | Status |
|---|---|---|---|
| Knowledge base | `/10-…` – `/90-…`, `/tech-doc/` | Protocol core, device classes, Type-C/PD, USB3/USB4, BLE, platform drivers, debug and security, tools and analyzers, frameworks and APIs, USB in the AI era, specification close-readings | ✅ Live |
| Learning paths / learning dashboard | `/guide/learning-paths/`, learning dashboard | Category → stage (introductory/advanced/expert) → course (including prerequisites); exercises, quizzes, reinforcement of wrong answers, review | 🔄 In progress |
| **Tool library** | `/tools-hub/` | Official, open-source, commercial, and in-house software and hardware development tools; filterable by use, protocol, platform, and price; each entry carries a check date | 🆕 Added this time |
| Labs | `/labs/` | The seven full-stack usb-labs experiments + usbsim / usbtest / DevStudio | ✅ Live |
| Code videos | `/videos/` | Manim animated explanations, Azure HD Xiaochen voice | ✅ 6 episodes live; the voiced edition is waiting to be published |
| Architecture posters / wallpapers | Poster download page | A4–A1 graded-granularity SVG posters; PDF/PNG are generated from the same SVG; multi-resolution wallpapers | 🔄 In progress |
| Read-aloud | A player bar on every page | Pre-generated Xiaochen HD audio + sentence-by-sentence highlight follow-along | 📝 Proposed |
| Quick reference and graph | `/reference/`, `/explore/graph/` | Cheat sheets, glossary, specification index, knowledge graph, for AI (llms.txt / ai-kb) | ✅ Live |
| Search | Top bar | Pagefind Chinese full-text search; the tool library has its own multi-dimensional filters | ✅ Live |
| Community and contribution | CONTRIBUTING, submission templates | Errata, tool recommendations, in-house registration, review process | 🔄 Partial |
| Changelog | changelog page | Lists additions/corrections and checks by version | 📝 Planned |
| Internationalization | `/en/` | English and Chinese for the home page and the learning dashboard first (another piece of work is doing this); the English body comes later | 📝 Planned |

## 3. Quality bar

1. **Cite only official sources**: a protocol fact cites a first-hand document from USB-IF / Bluetooth SIG / the platform vendor, marked to a chapter or table number; third-party material is only supplementary and is noted as such.
2. **`to be verified`**: content with no first-hand source, content that requires a login to see, or content that disagrees with the specification is marked `to be verified` in every case. The count is shown at the top of the page and collected under “items to be confirmed”.
3. **Tool-library check**: every tool record has `verified` (the check date) and `verify_status`; a link that will not open, or a version that cannot be found, is marked `to be verified` and the reason is written. Descriptions are self-written summaries and do not copy vendor copy or images; official screenshots are used only on case pages and the source is noted.
4. **Automatic checks**: all 17 items of `bash tools/validate.sh` must be green before merge (links, fences, graph, frontmatter, titles, export, naming block, orphan pages, statistics, learning-center question bank, tool-library data, read-aloud audio, home-page version mark, visible Chinese in English mode, audio courses, and others); the site build has an internal-link check (0 broken links).
5. **Review**: a content PR is checked against an official source at least once; a change to a specification number states the specification version and chapter in the PR description.
6. **Do not distribute specification originals**: PDF/ZIP stay in a local cache. The repository and the site carry only official direct links.

## 4. Stages and acceptance checkpoints

### Stage 0 · Foundation (done)

- [x] 155 knowledge-tree articles, 13 specification close-readings, 104 entities / 102 relations, 71 official specification direct links
- [x] The Astro Starlight reading site is live (https://usbtree.gumuhub.com), Pagefind Chinese search, mobile layout
- [x] 11 usb-labs lab pages (7 experiments + 4 toolchain pages), 7 cheat sheets, the knowledge graph
- [x] Three branches: tools and analyzers, frameworks and APIs, USB in the AI era (PR #7)
- [x] 6 Manim code-video episodes (PR #8)
- [x] Site-wide Mermaid diagrams unified to the tech-doc style, with overview mind maps on partitions and long articles (live; the patch is waiting to merge into main)

### Stage 1 · The learning loop (in progress)

- [ ] Learning dashboard: the three-level structure category → stage → course, learning progress, a path diagram, and a suggestion for what is next
- [ ] Exercises and quizzes: questions with each lesson, a wrong-answer notebook and spaced review; progress is stored locally
- [ ] English and Chinese for the home page and the learning dashboard
- [ ] Deeper practical tool cases: real capture data, step-by-step analysis, official screenshots (source noted)
- [ ] Replace the videos with the Azure HD Xiaochen voiced edition and remove the duplicate subtitles (rendered, waiting to be published)
- [ ] Overall USB architecture posters: A4/A3/A2/A1 graded SVG + PDF/PNG, multi-resolution wallpapers (light/dark) and a download page

### Stage 2 · Tool library and labs (started this time)

- [x] Tool library v1: 90 entries (software 63 / hardware 27; official 24, open source 34, commercial 21, free closed source 1, in-house 10, of which 2 are reserved in-house slots), structured YAML + detail pages + a filterable index
- [x] Data checks folded into validate item 13 (fields, enums, https, deduplication, check date, related articles exist)
- [x] Submission / in-house registration template page
- [ ] Clear the 15 to-be-verified entries (version numbers, licenses, official sites that require a login)
- [ ] Knowledge-base article pages show a “related tools” card in the reverse direction (generated automatically from a tool entry’s `related`)
- [ ] Selection comparison matrices: three comparison tables, for analyzers, PD testers, and device-side protocol stacks
- [ ] A once-a-quarter link and version recheck script (outputs a difference report; `verified` is updated after a person confirms)
- [ ] Register in-house tools that are already public; register a repository that is not yet public after it is made public

### Stage 3 · Multimedia and read-aloud

- [ ] Read-aloud pilot: pre-generate Xiaochen HD audio for 3–5 core pages, with sentence-by-sentence highlight, click-a-sentence jump, and playback speed
- [ ] Roll read-aloud out across the site (in batches within the Azure free quota, or generated in one paid pass), regenerating only pages that changed
- [ ] A second batch of videos: USB3 LTSSM, UVC, BLE HOGP, the xHCI ring queue

### Stage 4 · Community and operations

- [ ] A changelog page (by version, including additions, corrections, and check records), with an RSS feed
- [ ] Issue / PR templates: errata, tool recommendation, in-house registration
- [ ] Review assignment and a “reviewed” mark
- [ ] The open-source decision: about 226 MB of historical specification PDFs must be cleaned first (rewriting git history, which needs a separate confirmation) before the repository can be made public

### Stage 5 · Internationalization and AI

- [ ] An English body (core protocols and the tool library first, with a Chinese–English glossary)
- [ ] Tool-library fields and filters connected to in-site search
- [ ] llms.txt / ai-kb gain the tool-library data, so AI can retrieve it

## 5. Work in progress

| Work | Contents | Status |
|---|---|---|
| Learning dashboard + quizzes | Three-level categories and a path diagram, exercises, wrong answers, review; English and Chinese for the home page and the dashboard | In development |
| Practical tool cases | Real captures, the analysis process, official screenshots | In development |
| Architecture posters (SVG) | A4–A1 graded granularity, wallpapers at several resolutions | In development |
| Video voice | Azure HD Xiaochen, −16 LUFS, a single subtitle track | Rendered, waiting to be published |
| Read-aloud proposal | Pre-generated HD audio + sentence-by-sentence highlight | Waiting for the pilot |
| Tool library v1 | Submitted in the same batch as this document | Waiting to merge |
| Embodied-robot communication | EtherCAT, CAN/CANopen/CiA 402, ROS 2 (DDS/RTPS), TSN, RS-485/Modbus; 6 articles in each language. Camera links stay in the overview | Written this round, waiting to merge |

## 6. Maintenance conventions

- This file updates its tick state with every release; a new stage checkpoint must state its acceptance criteria.
- Tool-library data: `site/src/data/tools/*.yaml`, field notes in `_schema.yaml`, check script `tools/check_tools.py`.
- Progress numbers stay consistent with the statistics block in `README.md` (`python3 tools/gen_stats.py --check`).
