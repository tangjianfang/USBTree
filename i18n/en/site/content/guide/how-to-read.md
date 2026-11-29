---
title: How to Read This Site
description: How to use the page-header marks, difficulty levels, to-be-verified marks, cheat sheets, and the graph, and where the content of this site comes from.
topic: guide
level: 1
---

## Information in the page header

Under the title of every document there is a line of metadata and a relation box:

| Mark | Meaning |
|---|---|
| <span class="lvl lvl-1">L1 Introductory</span> <span class="lvl lvl-2">L2 Fundamentals</span> <span class="lvl lvl-3">L3 Advanced</span> <span class="lvl lvl-4">L4 Expert</span> | Difficulty level. L4 is mostly “specification-level / full tables / appendices”, meant for lookup rather than reading straight through |
| ⏱ about N minutes | Reading time estimated from the body word count (code blocks excluded) |
| Updated | The date of the source file’s most recent commit in the repository |
| ✔ Specification check | The date tech-doc documents were last checked against the official specification |
| <span class="tbv">to be verified</span> | A statement for which no original basis was found in official material; do not cite it as settled |
| ↩ Prerequisite reading | Documents suggested to read first (from the knowledge tree’s “previous leaf” and the graph’s prerequisite relations) |
| 🧪 Hands-on lab | The concept in this article has a matching implementation in [usb-labs](page:labs) |
| § Specification source | The official specification or platform document cited by this article; every link points at the publisher’s site |

## Search

The search box at the top (shortcut <kbd>/</kbd> or <kbd>Ctrl</kbd>+<kbd>K</kbd>) is an offline index of the whole site. Chinese is segmented into words, and field names (`bInterval`, `bMaxPacketSize0`), abbreviations (`LLCP`, `HOGP`), and Chinese terms (descriptor, enumeration) can all be searched.

## Diagrams

A Mermaid diagram has **⤢ Enlarge** at the top right: view it full screen, zoom with the wheel or two fingers, and drag to pan.

## Where the content comes from

- The **knowledge-tree body** (directories 10–90) and the **specification close-readings** (tech-doc) both come from the [USBTree repository](https://github.com/tangjianfang/USBTree). The site is generated directly from the repository Markdown at build time, and a second copy is not maintained. “Source file” at the top right of each page jumps to GitHub.
- **Lab** pages are summaries of the [usb-labs](https://github.com/tangjianfang/usb-labs) code. Source links are pinned to a commit, so line numbers do not drift.
- **Cheat sheets** are extracted unchanged from the body text by chapter; the **knowledge graph** comes from `graph/*.yaml`.
- Specification originals (PDF/ZIP) are bound by the USB-IF / Bluetooth SIG license and are not distributed with this site. The [specification index](page:reference/specs) holds the official download addresses.
