---
id: 20260808002500
type: index
project: context-ledger
created: 2026-08-08T00:25:00
updated: 2026-08-08T00:25:00
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Retrieval for Agents — Index

A permanent reference on building a memory an agent can load in seconds,
repeatably — why repeatability rather than relevance is the binding requirement,
and what the mechanisms look like.

This is one of two halves. This topic covers getting the right context into a
session fast. [[Verification-Gated Agent Work - Index]] covers keeping what is in
the vault true, which is what makes fast context safe to rely on. Both were
developed in the same session; read this one first if the goal is memory, that one
first if the goal is trust.

| File | Covers |
|------|--------|
| [[Context Retrieval for Agents - Why This Exists]] | The human-years versus model-seconds asymmetry; why variation in retrieval becomes variation in belief; why ordinary RAG is the wrong shape |
| [[Context Retrieval for Agents - Mental Model and Mechanism]] | Vector entry with graph expansion; chunking, incremental re-embedding, the scoring function term by term, the unconditional set, the manifest |
| [[Context Retrieval for Agents - The Details That Matter]] | High-volume types poisoning similarity, universal tags destroying hop distance, provenance carrying forward, no silent fallback, flat storage, recall versus MRR |
| [[Context Retrieval for Agents - Tradeoffs and In Practice]] | What it costs, how to read a bundle, tuning from recorded misses, open threads |

Setup, working habits, and dos and don'ts are common to both topics and live in [[Context Ledger in Practice - Setup, Habits and Pitfalls]].

## The Argument in Five Lines

The expensive part of expertise is accumulated orientation, and a model can load
it in seconds if it exists on disk in a loadable form.

For an agent with no continuity between sessions, variation in what is retrieved
becomes variation in what is believed — so consistency matters more than peak
relevance.

Similarity is an entry point, not an answer; explicit structure decides what
travels with it.

Constraints are not ranked, because anything a threshold can drop will eventually
be dropped, and the session that missed one looks entirely normal.

Every assembled context states what it contains and why, because retrieval you
cannot audit is a claim about what the model saw rather than a record of it.

## Connected Concepts

See: Retrieval-augmented generation, Hybrid search, Reciprocal rank fusion,
Graph-based retrieval, Embedding drift, Provenance tracking, Overfitting to a
benchmark.
