---
id: 20260808002437
type: decision
project: context-ledger
created: 2026-08-08T00:24:37
updated: 2026-08-08T00:24:37
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["similarity retrieval", "embedding scope"]
not_valid_for: ["graph traversal", "tally evidence lookup"]
supersedes: null
retires: null
reinstates: null
topic: retrieval-scope
source: derived
enforced_by: tools/embedder.py::build
severity: advisory
---

# ADR-010 — Logs excluded from retrieval

## Decision

`log` notes are excluded from chunking, embedding and similarity search. They
remain in the link graph and are reachable through their `task` and `asserts`
edges.

## Context

Logs are the evidence class and therefore high-volume: one per run, accumulating
indefinitely, and near-identical in wording. Embedded alongside everything else,
they dominate similarity for any operational question and crowd out the notes that
carry meaning.

## Chosen

Exclusion by type in `config.yaml`, applied at embedding time rather than filtered
at query time, so the vectors are never built and the store stays small.

## Consequences

The correct access path to a log is structural: you reach it because it belongs to
a task, not because its wording resembled your question. That is also the more
truthful relationship — a log is evidence for a specific claim, not a general
document.

Verified on the fixture: a log containing the exact query terms did not surface in
ranked results, while its graph edges to the task and the blueprint stayed intact.

Raw run output stays in `.brain/runs/` rather than in the vault. The log note is a
frontmatter wrapper pointing at the artifact, so the vault does not fill with
megabytes of machine output.
