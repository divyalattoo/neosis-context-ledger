---
id: 20260808002438
type: decision
project: context-ledger
created: 2026-08-08T00:24:38
updated: 2026-08-08T00:24:38
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["personal-vault scale, under ~10k chunks"]
not_valid_for: ["shared or multi-tenant vaults", "corpora above ~50k chunks"]
supersedes: null
retires: null
reinstates: null
topic: vector-storage
source: derived
enforced_by: null
severity: null
---

# ADR-011 — Flat vector store and fastembed

## Decision

Embeddings are stored as a compressed float32 matrix in `vectors.npz` with
brute-force cosine similarity. Encoding uses `fastembed` with
`BAAI/bge-small-en-v1.5`.

## Context

At personal-vault scale — under roughly 10,000 chunks — a full similarity scan is
one matrix multiply, low single-digit milliseconds. Introducing `sqlite-vec` or a
hosted vector database would add an operational dependency and an index to keep
consistent, in exchange for latency that is already imperceptible.

For the encoder, `sentence-transformers` pulls a multi-gigabyte torch install.
`fastembed` is ONNX-based at roughly 50MB for equivalent quality at this scale,
which matters when the system is meant to be installable into any folder on any
machine.

## Chosen

Flat storage, brute force, fastembed. Revisit only when a measured retrieval
problem exists.

## Consequences

> Adding a vector database now would be complexity bought against a problem that
> does not exist yet.

There is deliberately no silent fallback encoder. A hash-based stand-in would
return plausible-looking nonsense, and a retrieval layer that quietly stops
working is worse than one that refuses to start. `embed` exits with an
installation instruction instead.

The first run downloads the model, needs network access, and fails behind a
restrictive proxy. Because the layers are separated, that failure costs only
`embed`, `query` and `bundle` — the entire verification layer runs on `pyyaml`
alone.

The backend name is stored with the hashes and reported in every manifest, so a
store built by a different encoder is visible rather than assumed.
