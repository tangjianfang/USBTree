---
title: "Building a Personal USB AI Assistant with a Local Model"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/13-本地模型USB助手工作流.md
---
# Building a Personal USB AI Assistant with a Local Model

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part A · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [Reading USB specifications with AI](01-用AI读USB规范-RAG与幻觉陷阱.md) · [AI-assisted capture analysis and MCP tools](03-AI辅助抓包分析与MCP工具.md)

The goal: on a workstation with an RTX-class GPU, use a local model + this library's knowledge base + read-only USB tools to build a USB assistant that **does not leave the internal network** — look up specifications, read captures, review descriptors. Firmware source, unpublished product descriptors, and a customer's captures do not have to be uploaded to the cloud.

## 1. Overall architecture

```mermaid
flowchart TB
    %% size: large — full architecture; splitting it would lose the cross-layer comparison
    subgraph KB["Knowledge base (this repository)"]
        A1["ai-kb/*.md<br/>Key Facts + original text"]
        A2["tech-doc/*.md<br/>traceable to the specification"]
        A3["80-参考资料<br/>text extracted from the specification"]
    end
    KB --> IDX["kb_rag.py index<br/>chunk by second-level heading + local embeddings"]
    IDX --> VEC[("kb_index.json")]
    Q["Question"] --> S["Retrieve the top-k chunks<br/>(with file/section/spec_refs)"]
    VEC --> S
    S --> LLM["Local chat model<br/>(Ollama / llama.cpp)"]
    TOOLS["usb-lab MCP<br/>(read-only: list devices/capture/export)"] --> AGENT["IDE / desktop Agent"]
    LLM --> AGENT
    AGENT --> OUT["Answer + sources + items not covered"]
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef ext fill:#fef9c3,stroke:#ca8a04,color:#713f12
    class A1,A2,A3 os
    class IDX,VEC,Q,S,OUT state
    class LLM,TOOLS,AGENT ext
```

## 2. How to count video memory

**[Fact]** The official RTX 5080 specification is 16 GB GDDR7, 256-bit bus width ([NVIDIA product page](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5080/)).

**[Calculation]** Weight footprint ≈ parameter count × bits per weight ÷ 8. A 4-bit quantized format averages a bit more than 4 bits per weight because of scale factors and other metadata. The table below is a rough estimate at 4.5 bits; the real figure follows the specific quantization format and the model file size.

| Parameter count | FP16 (16 bit) | 8 bit | About 4.5 bit | Fits in 16 GB (KV cache still has to be left over)? |
|---|---|---|---|---|
| 8B | 16 GB | 8 GB | 4.5 GB | 4.5 bit / 8 bit yes |
| 14B | 28 GB | 14 GB | 7.9 GB | 4.5 bit yes |
| 32B | 64 GB | 32 GB | 18 GB | Does not fit; must be offloaded to memory |

**[Calculation]** KV cache ≈ 2 (K and V) × layers × KV heads × dimension per head × bytes per element × context length. Take a **hypothetical configuration** as an example: 48 layers, 8 KV heads, 128 dimensions per head, FP16, 32K context: 2 × 48 × 8 × 128 × 2 B × 32,768 ≈ 6.4 GB. The real model's parameters are in its `config.json`.

**[Opinion]** For tasks such as "look up a specification + read a capture," a 14B-class 4-bit model plus a moderate context (8K–32K) on 16 GB of video memory is usually the balance point. RAG feeds only about 6 chunks of material each time, so a very long context is not required. When video memory is not enough, switch to a smaller model rather than relying on offloading that "moves weights into video memory layer by layer" — then link bandwidth becomes the bottleneck (see [article 08](08-USB4雷电外接GPU与AI设备供电.md)).

## 3. Runtime and embedding model

**[Fact]** Ollama provides a local HTTP API. `POST /api/embed` produces vectors (the official example uses the `embeddinggemma` model, and the returned field is `embeddings`), and `POST /api/chat` runs a conversation ([Ollama API documentation](https://docs.ollama.com/api/embed)).

**[Opinion]** Choose a **multilingual** embedding model (for example [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3); see its model card), because this library's body is Chinese, the specification text and field names are English, and questions are often mixed. For the chat model, pick one that passes your own local checks for both Chinese and code. The script below is not tied to a particular model.

## 4. Index and question-answering script

The `kb_rag.py` below uses only the Python standard library: it reads the numbered topic files under `ai-kb/` and `tech-doc/`, takes `title`, `spec_refs`, and `usbtree_commit` from the frontmatter, chunks by second-level heading, calls Ollama to produce vectors and retrieve, then has the model answer under the rules of the [T1 template](11-提示词模板与检查清单.md). When this article was written, chunking and retrieval had been verified on this repository with a stand-in vector function (606 chunks in total). Real vectorization needs Ollama running locally.

```python
#!/usr/bin/env python3
"""kb_rag.py — with a local Ollama, build a retrieval index for USBTree's ai-kb/ and tech-doc/ and answer questions (standard library only).
Usage (from the USBTree repository root):
  python3 kb_rag.py index                    # chunk and embed, and write kb_index.json
  python3 kb_rag.py ask "What is the upper bound of bInterval for an HS interrupt endpoint?"
Environment variables: OLLAMA=http://127.0.0.1:11434  EMBED_MODEL=<embedding model>  CHAT_MODEL=<chat model>
"""
import json, math, os, pathlib, re, sys, urllib.request

OLLAMA = os.environ.get("OLLAMA", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "embeddinggemma")  # the embedding model used in the Ollama documentation example
CHAT_MODEL = os.environ.get("CHAT_MODEL", "")          # required: the name of the chat model you pulled in Ollama
SOURCES = ["ai-kb/[0-9]*.md", "tech-doc/[0-9]*.md"]
INDEX = pathlib.Path("kb_index.json")
MAX_CHARS = 2400          # cap on one chunk; keep a table in one chunk when you can


def post(path, payload):
    req = urllib.request.Request(OLLAMA + path, json.dumps(payload).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def embed(texts):
    return post("/api/embed", {"model": EMBED_MODEL, "input": texts})["embeddings"]


def chunks(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        body = text[m.end():]
        for key in ("title", "spec_refs", "usbtree_commit"):
            mm = re.search(rf"^{key}:\s*(.+)$", m.group(1), re.M)
            if mm:
                meta[key] = mm.group(1).strip().strip('"')
    for sec in re.split(r"\n(?=## )", body):           # split on second-level headings
        head = sec.strip().splitlines()[0] if sec.strip() else ""
        for i in range(0, len(sec), MAX_CHARS):
            piece = sec[i:i + MAX_CHARS].strip()
            if len(piece) > 40:
                yield {"file": str(path), "section": head.lstrip("# ").strip(),
                       "meta": meta, "text": piece}


def cmd_index():
    items = [c for pat in SOURCES for p in sorted(pathlib.Path().glob(pat)) for c in chunks(p)]
    for i in range(0, len(items), 32):
        batch = items[i:i + 32]
        for it, vec in zip(batch, embed([f"{b['meta'].get('title', '')} / {b['section']}\n{b['text']}" for b in batch])):
            it["vec"] = vec
        print(f"{min(i + 32, len(items))}/{len(items)}", file=sys.stderr)
    INDEX.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) or 1)


def search(q, k=6):
    items = json.loads(INDEX.read_text(encoding="utf-8"))
    qv = embed([q])[0]
    return sorted(items, key=lambda it: cos(qv, it["vec"]), reverse=True)[:k]


SYSTEM = ("You are a USB/BLE protocol assistant. Answer only from the material provided. After every number, field value, and timing parameter, mark the material number with [n], "
          "and write the specification section or table number given in the material. Where the material does not cover it, write 'not covered by the material; check the specification text', and do not guess. "
          "When the material conflicts, prefer official specification text > Key Facts > body text, and point out the conflict.")


def cmd_ask(q):
    if not CHAT_MODEL:
        sys.exit("set the CHAT_MODEL environment variable first")
    hits = search(q)
    ctx = "\n\n".join(f"[{i + 1}] {h['file']} · {h['section']} · spec_refs={h['meta'].get('spec_refs', '-')}\n{h['text']}"
                      for i, h in enumerate(hits))
    r = post("/api/chat", {"model": CHAT_MODEL, "stream": False, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Material:\n{ctx}\n\nQuestion: {q}"}]})
    print(r["message"]["content"])
    print("\n— sources —")
    for i, h in enumerate(hits):
        print(f"[{i + 1}] {h['file']} · {h['section']}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["index"]:
        cmd_index()
    elif sys.argv[1:2] == ["ask"] and len(sys.argv) > 2:
        cmd_ask(" ".join(sys.argv[2:]))
    else:
        print(__doc__)
```

```bash
cd USBTree
export EMBED_MODEL=embeddinggemma CHAT_MODEL=<your local chat model>
python3 kb_rag.py index
python3 kb_rag.py ask "What is the value range of bInterval for a high-speed interrupt endpoint, and what is the longest period?"
```

**[Experience]** To let the specification text itself take part in retrieval: first download the specifications with `bash tools/spec_fetch.sh`, then extract the text with `tools/spec_extract.sh` (see [80-参考资料](../80-参考资料/README.md)), and add the extracted text directory to `SOURCES`. A specification-text chunk should name the specification and the revision in its metadata.

## 5. Connect it to an Agent

1. **Knowledge retrieval**: wrap `search()` as an MCP tool `search_usb_kb(query) -> [{file, section, spec_refs, text}]`, written the same way as the `usb-lab` server in [article 03](03-AI辅助抓包分析与MCP工具.md);
2. **Read-only hardware tools**: also attach article 03's `usb-lab` (list devices, capture, export CSV);
3. **Prompts**: use [T1](11-提示词模板与检查清单.md) as the system prompt; use T4 for capture tasks;
4. **Checking**: check important conclusions with another model, or in a new session, using T2.

A typical local work loop:

| Step | Tool | Output |
|---|---|---|
| Plug in a new sample, enumeration is abnormal | `usb-lab.list_usb_devices` / `capture_usb` | Device list, capture file |
| Export error URBs and control transfers | `usb-lab.summarize_capture` | CSV |
| Look up the relevant specification clauses | `search_usb_kb("GET_DESCRIPTOR timeout EP0")` | Material chunks with sources |
| Generate hypotheses and the next step | Local chat model + T4 | Hypotheses + evidence frame numbers |
| Check | A new session + T2 | A list of supported / unsupported claims |

## 6. Use this library's errata as a regression evaluation

**[Experience]** Every time you change the model, the embedding, or the chunking strategy, run the 9 questions in the [error table of article 01](01-用AI读USB规范-RAG与幻觉陷阱.md) and count three things: the correct-answer rate, the citation rate (whether numbers come with a source), and the correct-refusal rate (whether it says "not covered" when the material does not have it). That is closer to your actual use than any general evaluation.

## 7. Privacy and boundaries

**[Opinion]**

- The biggest value of a local setup is that **data does not leave the internal network**: descriptors of a customer's device, captures, and unreleased firmware can all be handed to it.
- A local model's protocol knowledge is usually weaker than a large cloud model's, so it depends even more on RAG and citation discipline. Do not let it answer "from memory."
- The tool layer still follows the grading in [article 05](05-Agent硬件在环测试与安全护栏.md): local does not mean write operations can be opened up.

## Related nodes

- [AI × USB prompt templates and checklists](11-提示词模板与检查清单.md) · [Lessons and pitfalls](12-经验与坑.md)
- [ai-kb/README.md](../ai-kb/README.md) · [tech-doc/README.md](../tech-doc/README.md) · [usb-spec-lookup skill](../skills/usb-spec-lookup/SKILL.md)
