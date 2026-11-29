# Contribution Guide

Welcome to adding branches and leaves to USBTree. The repository's role and four-layer structure are in the [README](README.md). Before writing, read the [knowledge tree map](00-知识树总图.md).

## What to submit

| Type | Where it goes | Requirement |
|---|---|---|
| Erratum | Correct the body directly + an erratum note | Must give evidence (cached specification page/section, official documentation link, kernel source), following the existing `⚠️ erratum` format in the text |
| New knowledge point (leaf) | Place it in the matching branch directory | Mark the knowledge-tree location and parent-node link at the start of the file; "Related nodes" at the end |
| New protocol / new mechanism | First land the entity in [graph/entities.yaml](graph/entities.yaml) → add an edge in [graph/relations.yaml](graph/relations.yaml) (with evidence) → `bash tools/gen_graph.sh` | Use the existing relation-type vocabulary; a new type must be registered first |
| Newly cached specification | `80-参考资料/<subdirectory>/` + update the [index](80-参考资料/README.md) | Add only, do not modify; **do not commit binaries** (gitignore will block them; write the direct link into the index) |
| Tool improvement | `tools/` | bash must be portable (must pass on both Git Bash and Ubuntu CI) |

## Hard gates (a PR must meet them)

1. `bash tools/validate.sh` **passes 17/17** — including frontmatter title ≡ H1, graph edge-endpoint existence, orphan-page reachability, and statistics;
2. Do not introduce TODOs or placeholders; for an uncertain number write "see the specification text", and **never invent**;
3. Prefer extracting specification numbers from the original with `bash tools/spec_extract.sh <cached file> [search term]` and cite the section;
4. Do not redistribute official specification binaries (license constraint; see the scope note in [LICENSE](LICENSE));
5. A single PR diff should stay ≤300 lines; discuss a large change in an issue first.

## Rules for adding a knowledge-tree node

1. Judge the layer: a core mechanism → trunk; a protocol family → a new branch directory (register it on the map first); a submodule inside a family → a subdirectory; a single-point fact → a section inside a file;
2. Bidirectional links: a new file must be referenced by at least one parent or sibling node, and must itself link back to the trunk;
3. Update the mindmap in the [00 knowledge tree map](00-知识树总图.md) and the directory tree in the [README](README.md).

## Commit convention

- Format: `<type>: <one sentence>` (types: fix/feat/docs/chore/evolve); one commit is one complete action;
- When graph data changes, `graph/export.mmd` must be regenerated in the same commit.

## Local verification

```bash
bash tools/validate.sh        # 17 checks: links / fences / graph references / frontmatter / edge endpoints / title≡H1 / export freshness / unique H1 / naming block / orphan pages / statistics / learning-center question bank / tool-library data / narration audio / homepage version marker / visible Chinese in English mode / audio course
bash tools/gen_graph.sh       # regenerate export.mmd after the graph data changes
python3 tools/gen_tts.py --all # narration audio: regenerate after the articles or voices in tools/tts.yaml change (cd site && npm run build first)
bash tools/spec_extract.sh "80-参考资料/usb-core/USB4-Specification-v2-2025-11.zip" "tunnel"   # specification lookup
```
