---
id: 20260808002427
type: documentation
project: context-ledger
created: 2026-08-08T00:24:27
updated: 2026-08-08T00:24:27
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Retrieval Pipeline

The data-system view of Context Ledger: where text comes from, how it is transformed, and
what the numbers attached to a retrieved note actually mean.

## Lineage

```mermaid
flowchart LR
    MD["vault .md files"] --> FLT{"type excluded?"}
    FLT -->|"log"| DROP["not embedded"]
    FLT -->|"all others"| CH["chunk:<br/>whole-note + one per H2"]
    CH --> HSH{"content hash<br/>changed?"}
    HSH -->|"no"| REUSE["reuse existing rows"]
    HSH -->|"yes"| ENC["fastembed<br/>BAAI/bge-small-en-v1.5"]
    ENC --> NRM["L2 normalise"]
    NRM --> NPZ[("vectors.npz")]
    REUSE --> NPZ
    CH --> CJ[("chunks.json<br/>note_id, chunk, heading,<br/>path, type, project")]
    HSH --> HJ[("hashes.json<br/>+ __backend__")]
```

## Chunking

Each note produces one whole-note chunk plus one chunk per H2 section, split
further at 2000 characters. The whole-note chunk exists so that a short note with
no H2 headings is not invisible; the section chunks exist so that a specific
passage in a long note is findable without the surrounding text diluting it.

Every chunk is prefixed with the note title, and section chunks also carry the
heading. Without that prefix, a section about "the cap" embeds identically
regardless of which document it came from.

## Incremental behaviour

A SHA-256 prefix of the note body is stored per note. On each run, rows belonging
to unchanged notes are carried forward and only changed notes are re-encoded.

Observed on the test fixture: 13 chunks encoded on first run, 0 on an unchanged
re-run, 3 after editing one note.

> The backend that produced the vectors is stored alongside the hashes and
> reported on every run and in every bundle manifest. This exists because an early
> version reported the default model name when nothing had been re-embedded — a
> tool misreporting its own provenance, which is precisely the failure class the
> vault was built to catch.

## Scoring

Similarity finds an entry point; the graph decides what travels with it.

```
score = w_cosine  * cosine
      + w_hop     * 1/(1 + hop_distance)
      + w_recency * 0.5^(age_days / 120)
      + w_project * (1 if same project else 0)
      + w_hub     * (1 if type is project or index else 0)
```

| Weight | Default | Rationale |
|--------|---------|-----------|
| `cosine` | 1.0 | Semantic match to the question |
| `hop` | 0.5 | Structural relevance; a note two hops from a match is usually still relevant |
| `recency` | 0.2 | Mild preference for current material, 120-day half life |
| `project` | 0.4 | Same-project notes outrank equally similar ones elsewhere |
| `hub` | 0.3 | Hubs and index notes orient the reader |

Weights live in `.brain/config.yaml` and are starting values. No relevance
evaluation has been run; they should be tuned against real queries.

## The unconditional set

Before any scoring, a bundle includes the project hub, every frozen artifact for
the project, and the task note. These cannot be dropped by a threshold.

The reasoning is not about recall. It is that a blueprint or decision which
governs the work is binding whether or not the current question happens to
resemble it, and a system where a constraint can be missed by a similarity score
will eventually miss one.

## Manifest

Every bundle states what was included and why, the cosine for retrieved items,
which types were excluded wholesale, how many candidates ranked below the cut and
what the top few of those were, the scoring weights in force, and the embedding
backend.

```
| note | type | why | score |
|---|---|---|---|
| `hub-engine` | project | project hub — loaded unconditionally | — |
| `dec-fixtures` | decision | frozen decision — loaded unconditionally | — |
| `plan-q3` | plan | retrieved (score 1.2486, 0 hop) | 0.1543 |

Excluded by type: log. Ranked but not included: 4.
Next below the cut: ref-tax (0.67), ...
Weights: cosine=1.0, hop=0.5, recency=0.2, project=0.4, hub=0.3.
```

> The manifest is the part worth insisting on. Without it you are trusting an
> opaque number about what the model saw, which is the position this vault exists
> to get out of.

## Why logs are excluded

Log notes are high-volume and near-identical in wording. Embedded, they dominate
similarity for any operational question and crowd out the notes that carry
meaning. They remain reachable through the graph via their `task` and `asserts`
edges, which is the correct access path: you reach a log because it belongs to
something, not because it sounded relevant.

Verified on the fixture — a log containing the exact query terms did not surface,
while its graph edges to the task and blueprint remained intact.

## Storage rationale

A flat `.npz` matrix with brute-force cosine. At personal-vault scale — under
roughly 10,000 chunks — this is one matrix multiply, low single-digit
milliseconds. A vector database here would be complexity purchased against a
problem that does not exist yet, and it would add an operational dependency to a
system whose main claim is that its state is inspectable.

`fastembed` rather than `sentence-transformers` because it is ONNX-based at
roughly 50MB, against a multi-gigabyte torch install for equivalent quality at
this scale.
