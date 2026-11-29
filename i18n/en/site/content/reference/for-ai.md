---
title: For AI
description: "Plain-text entry points for large models and RAG: llms.txt, the ai-kb topic knowledge base, the full tech-doc text, and the knowledge-graph YAML."
topic: reference
---

The site also publishes a set of raw text for machines to read. All of it is UTF-8 plain text and may be read cross-origin (`Access-Control-Allow-Origin: *`):

| URL | Contents |
|---|---|
| [`/llms.txt`](/llms.txt) | Entry index (the [llms.txt convention](https://llmstxt.org/)) |
| [`/ai-kb/llms-full.md`](/ai-kb/llms-full.md) | 38 topics merged into one file, with Key Facts tables |
| [`/ai-kb/index.md`](/ai-kb/index.md) | Entry point for each topic file; fetch a single topic as needed |
| [`/tech-doc/llms-full.md`](/tech-doc/llms-full.md) | Full text of the 13 specification close-readings (chapter numbers marked) |
| [`/graph/entities.yaml`](/graph/entities.yaml) · [`/graph/relations.yaml`](/graph/relations.yaml) | Knowledge-graph entities and relations |
| [`/tech-doc/*.html`](/tech-doc/01-usb2-ch9-control.html) | Offline single-file HTML editions of tech-doc |

ai-kb is generated from the body text by [tools/ai-kb/build_kb.py](repo:tools/ai-kb/build_kb.py). See [ai-kb topic knowledge base](page:ai-kb/README.md).
