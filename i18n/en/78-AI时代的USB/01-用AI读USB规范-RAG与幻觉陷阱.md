---
title: "Reading USB Specifications with AI: RAG, Citation Discipline, and Hallucination Traps"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/01-用AI读USB规范-RAG与幻觉陷阱.md
---
# Reading USB Specifications with AI: RAG, Citation Discipline, and Hallucination Traps

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part A · leaf
> ⬆️ Back: [00-索引](00-索引.md)

A USB specification is a typical "number-dense" document: field offsets, bit fields, timer bounds, encoded values. One wrong number and a device fails to enumerate. What a large model is best at is precisely "writing something that looks right," so the core of reading a specification with AI is not "making it read more." It is **making every number it produces traceable**.

## 1. Why USB is especially easy for a model to get wrong

**[Opinion]** Four traits stack up and make USB/BLE a high-incidence area for large-model hallucinations:

1. **A field with the same name means different things across versions.** `bMaxPacketSize0` is a byte count in USB 2.0 and an exponent in SuperSpeed; `bInterval` is a number of milliseconds on a full-speed interrupt endpoint and a power-of-two exponent at high speed. Both wordings are mixed together in the training corpus.
2. **Marketing names keep changing.** USB 3.0 → 3.1 Gen 1 → 3.2 Gen 1 → "USB 5Gbps." A large number of articles on the web pair the specification name with the wrong rate (this library freezes the correct mapping in [graph/naming.yaml](../graph/naming.yaml), and item 9 of `tools/validate.sh` scans backward for the wrong binding).
3. **The specification moves on, and web articles stay on the old edition.** PD, HUT, and Bluetooth Core get a new revision every year. The model's knowledge cutoff and the specification version in your hand are often not the same one.
4. **A large number of specifications can be downloaded only after login or membership.** What circulates on public web pages is second-hand retelling, and retelling errors get learned by the model as "consensus."

## 2. Layer the sources: name the judge first, then talk about retrieval

**[Fact]** The derived library this project gives to AI sets a conflict priority in [ai-kb/README.md](../ai-kb/README.md): **official specification > each topic's "Key Facts" > the cleaned USBTree original**. This rule can be copied straight into your system prompt.

Split the retrievable material into four layers, and fall back layer by layer during retrieval:

| Layer | Contents | Where it lives in this library | Use |
|---|---|---|---|
| L0 | The specification text itself (text extracted from the PDF, with section numbers/table numbers/page numbers) | [80-参考资料](../80-参考资料/README.md) (binaries are not stored in the repo; `bash tools/spec_fetch.sh` fetches them) | The final judge |
| L1 | Fact tables a person has checked | Key Facts of each topic in [ai-kb/](../ai-kb/index.md), [the big quick-reference collection](../90-附录/02-速查表大全.md) | Looking up numbers that come up often |
| L2 | Structured explanation | The body of 10–90, [tech-doc/](../tech-doc/README.md) | Explaining "why" |
| L3 | Platform documentation and source | Microsoft Learn, kernel.org, Apple Developer | Implementation details |

**[Fact]** This site also provides a `/llms.txt` entry point (source file [site/public/llms.txt](../site/public/llms.txt)). The format follows the [llmstxt.org](https://llmstxt.org/) proposal: a Markdown file at the site root that lists a short entry for large models and links to the full text.

## 3. RAG for a specification: chunking and metadata

**[Experience]** 80% of the quality of specification RAG is decided by chunking, not by the embedding model:

- **Cut by section and by table, not by a fixed character count.** One table (for example USB 2.0 Table 9-8, the device descriptor) must be stored as a whole chunk. A table cut in half is the main source of "the field offset is off by one."
- **Every chunk carries metadata**: `spec` (specification name), `rev` (revision number and date), `section`, `table`, `page`. Feed the retrieved chunks to the model together with the metadata, so the answer can cite a table number.
- **Store the definitions of the same field from multiple versions side by side.** For example, `bMaxPacketSize0` retrieves USB 2.0 Table 9-8 and USB 3.2 §9.6.1 together, so the model sees the difference itself instead of retrieving only one.
- **Write Chinese and English terms together.** A Chinese question for "maximum packet length of endpoint zero" must be able to retrieve the English original `bMaxPacketSize0`. This library's [ai-kb/index.md](../ai-kb/index.md) maintains a Chinese–English term list that can be used directly as a synonym table.

**[Fact]** The frontmatter of every topic file under this library's `ai-kb/` contains `level`, `keywords`, `sources` (repository path and GitHub URL), `spec_refs`, `related`, and `usbtree_commit` (see [ai-kb/README.md](../ai-kb/README.md)). That is a ready-made sample of "chunking with metadata": `spec_refs` supplies the citation, and `usbtree_commit` supplies version traceability.

```mermaid
flowchart TB
    Q["Question: upper bound of bInterval for an HS interrupt endpoint?"] --> R1["Retrieve L1 Key Facts"]
    R1 -->|"hit, and it has spec_refs"| A["Draft the answer + citations"]
    R1 -->|"miss"| R0["Retrieve L0 specification-text chunks<br/>(spec/rev/section/table)"]
    R0 --> A
    A --> V(["Checker: can every number<br/>be found verbatim in a retrieved chunk?"])
    V -->|"Yes"| OUT["Output: answer + §/table number"]
    V -->|"No"| NO["Mark 'not covered by the specification / to be verified'<br/>do not fill it in"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class Q,R1,A,R0,OUT,NO state
    class V decision
```

## 4. Citation discipline: five hard rules

**[Experience]** Write them into the system prompt, and check them one by one at review time:

1. **Every number has a source**: specification name + revision + section/table number. A number with no source is treated as wrong.
2. **It is allowed to say "I don't know"**: if it is not in the retrieved content, output "not covered by the specification / to be verified." "Inferring from common sense" is forbidden.
3. **Separate the specification from the implementation**: Windows/Linux behavior is platform documentation, not a USB-IF specification, and must be labeled separately (the opening of this library's [tech-doc/06](../tech-doc/06-linux-virtual-usb.md) already makes that distinction).
4. **Pin the version number**: "the PD specification says……" fails. "USB PD R3.2 V1.1 §6.6.x says……" passes.
5. **The second check uses a different path**: have a second model (or a new session of the same model) check the first answer against only the retrieved original text, instead of asking the same session to "check it again."

## 5. Real errors: "looks-true" mistakes this library has itself fixed

Every row below appeared in this library's history and has been corrected against the specification. They are the best regression cases for testing your RAG pipeline — **give your assistant the question in the left column; a wrong answer means retrieval or citation discipline has a hole.**

| Question | Common wrong answer | Correct answer and source | The commit that fixed it in this library |
|---|---|---|---|
| Is `bMaxPacketSize0` a 2^n encoding? | "It is the only field encoded as 2^n" | USB 2.0 and earlier are a **byte count** (8/16/32/64; high speed must be 64; USB 2.0 Table 9-8, §5.5.3); only SuperSpeed is an exponent, and the only legal value is 09H = 512 bytes (USB 3.2 §9.6.1) | `5202cf1` |
| Upper bound of `bInterval` on a high-speed interrupt endpoint? | "1–16 microframes, that is 125 µs–256 ms" | 2^(bInterval−1) × 125 µs, bInterval 1–16, upper bound **4.096 s** (USB 2.0 §9.6.6, §5.7.4) | `5202cf1` |
| How is a 1000 Hz mouse implemented? | "High-speed bInterval=1 plus multiple transactions inside a microframe" | Full-speed interrupt bInterval=1 is 1 ms = 1000 Hz; high-speed bInterval=1 is 8000 Hz, and bInterval=4 is 1000 Hz; high-bandwidth multiple transactions only add bytes and require bInterval=1 (§5.7.4) | `5202cf1` |
| Why is the effective USB 2.0 rate below 480 Mbit/s? | "8b/10b encoding loss" | USB 2.0 uses **NRZI + bit stuffing** (§7.1.8, §7.1.9) and has no block encoding; 8b/10b begins with USB 3.0 Gen 1 | `5202cf1` |
| Does a BC 1.2 CDP short D+ and D−? | "Yes, the same as a DCP" | No. What shorts D+ and D− is a DCP; a CDP does not short them (BC 1.2 §1.4.4). The rated current is in Table 5-2 | `819e5db` |
| Does the xHCI specification require membership to download? | "USB-IF members only" | xHCI 1.2 / EHCI 1.0 are public Intel downloads (see [80-参考资料](../80-参考资料/README.md)) | `819e5db` |
| What is Usage Page 0x11 in the HUT? | In HUT 1.3, which this library originally cited, 0x11 is reserved, and models often answer "reserved" | In HUT 1.7, 0x11 = SoC (see [HID specification-level appendix](../20-枝干-设备类协议/HID-人机接口设备/12-HID规范级附录.md)) | `819e5db` |
| What is the maximum BLE LLCP opcode? | Stopped at the Core 5.x value | Core 7.0 extends it to 0x4A (LL_CIS_UPDATE_RSP and others; see [LLCP control-procedure tables](../50-枝干-无线关联/BLE-低功耗蓝牙/12-LLCP控制过程全表.md)) | `b930a3c` |
| What rate is USB 3.2 Gen 1? | "10 Gbps" | 5 Gbps (marketing name USB 5Gbps); the mapping is in [graph/naming.yaml](../graph/naming.yaml) | Standing defense by validate item 9 |

**[Opinion]** This table shows a pattern: **errors almost all happen on a "version boundary"** — the difference of the same field between 2.0 and 3.x, old and new revisions of the same specification, old and new names of the same product. When you build an evaluation set for a RAG pipeline, collect this kind of boundary question first.

## 6. A question-answering flow you can actually land

1. Check L1 first: `grep -rn "bInterval" ai-kb/`, or the four-level retrieval strategy of the [usb-spec-lookup skill](../skills/usb-spec-lookup/SKILL.md);
2. If L1 hits but has no `spec_refs`, drop down to the L0 specification text and check;
3. Have the model output the three-part form "conclusion + source + items not covered" using [prompt template T1](11-提示词模板与检查清单.md);
4. Check it in another session using template T2;
5. When the specification and this library disagree, the specification wins, and open a PR against this library (that is where the commits in the table above came from).

## Related nodes

- [Generating and reviewing descriptors with AI](02-AI生成与审查描述符.md) · [Prompt templates and checklists](11-提示词模板与检查清单.md) · [A local-model USB assistant workflow](13-本地模型USB助手工作流.md)
- Originals that were corrected: [Descriptors in detail](../10-树干-USB核心/07-描述符详解.md) · [Four transfer types](../10-树干-USB核心/06-四种传输类型.md) · [Overview and version history](../10-树干-USB核心/01-概述与版本演进.md) · [BC 1.2 and proprietary fast charge](../30-枝干-接口与供电/03-BC1.2与专有快充.md)
