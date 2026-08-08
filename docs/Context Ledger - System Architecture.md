---
id: 20260808002424
type: documentation
project: context-ledger
created: 2026-08-08T00:24:24
updated: 2026-08-08T00:24:24
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — System Architecture

Four layers, each usable without the ones above it. That property is deliberate:
if the retrieval layer cannot install, the verification layer still functions
completely.

## Layers

| Layer | Provides | Depends on |
|-------|----------|------------|
| Protocol | `CLAUDE.md`, note schema, templates | nothing |
| Truth | ledger, `check`, `claim`, `transition`, `tally`, `prime` | pyyaml |
| Graph | `graph.json`, typed edges, hop distances | truth layer |
| Retrieval | chunking, vectors, hybrid scoring, bundles | graph layer, numpy, fastembed |
| Enforcement | hooks at SessionStart, Stop, PreToolUse | truth layer |

## Component structure

```mermaid
graph TD
    BC["brain_core.py<br/>notes, task items, ledger, config"]
    BR["brain.py<br/>CLI dispatch and commands"]
    IX["indexer.py<br/>link resolution, graph, BFS"]
    EM["embedder.py<br/>chunking, vectors, hashing"]
    RT["retriever.py<br/>scoring, bundles, manifest"]
    HK["hooks/<br/>session_start, stop, pre_write"]

    BR --> BC
    IX --> BC
    EM --> BC
    RT --> BC
    RT --> IX
    RT --> EM
    BR --> IX
    BR --> EM
    BR --> RT
    HK --> BR
```

`brain_core.py` exists because four tools need to read the vault the same way.
Divergent parsers would eventually disagree about what a note says, and the
ledger's authority depends on everything agreeing about which task an entry
refers to.

## Key architectural properties

**The ledger is the only source of truth for task state.** Everything else is a
projection. `render` rewrites note status from the ledger; `tally` reads the
ledger to decide what is claimed; `check` compares the two and reports
disagreement. Nothing reads status from the note and treats it as authoritative.

**Timestamps are produced by tools, never passed in.** A model-authored timestamp
is indistinguishable from a real one and silently poisons recency scoring. Every
write path calls the system clock itself.

**Verification is recomputation, not assertion.** `tally` does not read a claimed
level and check whether it looks plausible. It derives the supported level from
artifacts — does the file exist, does a log list it in `covered`, did that run
pass, did it name the criterion, did it also cover the reference — and compares.

**Frozen artifacts bypass ranking.** Priming and bundling both include them by
rule. This is the only defence against a relevance score quietly dropping a
binding constraint.

**Enforcement fails open, never closed, at the session boundary.** The Stop hook
blocks at most twice per session. A gate that can trap a session gets deleted, and
a deleted gate protects nothing.

**Checks fail closed at the artifact boundary.** A decision naming a checker that
cannot be resolved is a hard error rather than a skipped check, because "delete
the checker" would otherwise become another bypass route.

## Why these choices

Each significant decision has its own record. See [[Context Ledger - Index]] for the full
list; the ones that shape the architecture most are the ledger-as-truth decision,
the choice to guard only `claimed` and `verified` rather than all transitions, and
the decision to keep the whole protocol in the project-root `CLAUDE.md` because it
is the only memory file re-injected after compaction.

## Data flow between layers

```mermaid
flowchart TB
    N["vault notes (.md)"] --> BC["brain_core parse"]
    BC --> CK["check: validation"]
    BC --> IX["indexer: resolve links"]
    IX --> GJ[("graph.json")]
    BC --> EM["embedder: chunk"]
    EM --> HS[("hashes.json")]
    EM --> VN[("vectors.npz + chunks.json")]
    GJ --> RT["retriever"]
    VN --> RT
    RT --> BU["bundle + manifest"]
    LG[("transitions.jsonl")] --> TA["tally"]
    N --> TA
    TA --> LG
    TA --> LOG["log note + run artifact"]
```
