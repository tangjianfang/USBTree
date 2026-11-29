# AI Reference Knowledge Base

This directory is **technical documentation for AI reference**: USBTree body text is collected into topic-split retrieval packs with YAML frontmatter, so an agent can pull facts by keyword, layer, and specification source. For human reading, the knowledge tree at the repository root remains authoritative. When numbers or fields conflict, the priority is: official specification > "Key Facts" inside each topic > the cleaned USBTree original.

`tools/validate.sh` does not count this directory as content articles, and does not run link, fence, frontmatter, or orphan-page checks here, so a derived library does not change the article counts and statistics of 10–90.

## Structure

| File | Role |
|---|---|
| [index.md](index.md) | Topic index, lookup by question, Chinese–English term map, and original errata that the body has not yet closed |
| `01-` … `92-*.md` | 38 topics. Frontmatter contains `level`, `keywords`, `sources` (repository paths and GitHub URLs), `spec_refs`, `related`, `usbtree_commit` |
| [llms-full.md](llms-full.md) | A single file concatenating the index and every topic in order, with topics separated by `<!-- file: … -->` |

The body order of each topic is: Key Facts (hand-written, kept in `tools/ai-kb/topics.py`) → `Original: …` (cleaned from the matching USBTree page: navigation and emoji removed, in-site links rewritten as knowledge-base links or GitHub URLs, tables, code, and Mermaid kept).

## Rebuild

Run from the repository root:

```bash
python3 tools/ai-kb/build_kb.py
```

The script reads the current checkout by in-repository relative paths and overwrites `index.md`, the topic files, and `llms-full.md` in this directory in place, keeping this README. The frontmatter `usbtree_commit` is the short hash of the latest commit on those original paths; uncommitted changes to an original add `-dirty`. Committing only `ai-kb/` does not move this field, so running it again when the body is unchanged is a no-op.

The generator is in [tools/ai-kb/](../tools/ai-kb/build_kb.py): `topics.py` defines topics and Key Facts, and `build_kb.py` cleans and writes the files.
