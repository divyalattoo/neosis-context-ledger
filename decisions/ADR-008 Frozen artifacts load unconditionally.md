---
id: 20260808002435
type: decision
project: context-ledger
created: 2026-08-08T00:24:35
updated: 2026-08-08T00:24:35
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["session priming", "context bundles"]
not_valid_for: ["projects with very large frozen sets"]
supersedes: null
retires: null
reinstates: null
topic: priming-scope
source: derived
enforced_by: tools/retriever.py::bundle
severity: blocking
---

# ADR-008 — Frozen artifacts load unconditionally

## Decision

The project hub, every frozen artifact for the project, and the task note are
included in priming and in every context bundle by rule, before any scoring. They
cannot be dropped by a similarity threshold or a result limit.

## Context

The natural design retrieves everything by relevance. Applied to constraints, that
is a category error: a decision governing the project binds whether or not the
current question happens to resemble it.

Architectural drift between sessions has exactly this shape. The constraint exists
on disk, the session's question does not resemble it, so it never enters context,
and the session re-derives an approach that contradicts it. Nothing looks broken.

## Chosen

A two-tier bundle. An unconditional set that bypasses scoring, then ranked
retrieval on top, with the manifest labelling which is which.

## Consequences

> If a constraint can be missed by a similarity score, eventually it will be.

Bundle size grows with the number of frozen artifacts for a project, independent
of the question. A project accumulating dozens of blueprints will eventually push
against the character budget, at which point the artifacts need consolidating —
which is a real signal rather than a system limitation.

Priming has the same property and additionally prints each artifact's
`not_valid_for`.
