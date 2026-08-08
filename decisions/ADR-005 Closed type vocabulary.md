---
id: 20260808002432
type: decision
project: context-ledger
created: 2026-08-08T00:24:32
updated: 2026-08-08T00:24:32
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["note classification", "retrieval filters"]
not_valid_for: ["freeform personal journalling"]
supersedes: null
retires: null
reinstates: null
topic: note-type-vocabulary
source: user
quote: "Twelve `type` values is too many, and they collapse into about four"
session: cowork-20260808-design
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-005 — Closed type vocabulary of ten

## Decision

Ten note types: `note`, `task`, `plan`, `project`, `decision`, `design`,
`blueprint`, `documentation`, `index`, `log`. If none fits, use `note` with a tag.
Inventing a type is a blocking error.

## Context

An initial list of twelve collapsed on inspection: `reference`, `documentation`
and `catalogue` all meant "material I look things up in"; `plan`, `design` and
`blueprint` were three points on one axis.

The failure mode of an oversized vocabulary is not philosophical. Six months on,
nobody remembers whether a component specification is a design or a blueprint,
both get used, and every filter on `type` silently misses half of what it should
match — producing false confidence rather than an error.

This matters more with a model author than a human one. A person who forgets the
distinction feels friction and looks it up. A model writes `type: analysis`
confidently and moves on, and every session is a fresh opportunity to invent one.

## Chosen

Ten, enforced by the validator rather than by prose, with `note` plus a tag as the
documented escape hatch.

## Consequences

`decision`, `design` and `blueprint` remain three distinct types rather than
merging, because they answer one question at three maturity levels: is this
binding yet? A policy is a decision, an artifact is a design, a commitment is a
blueprint. The transition to blueprint is exactly the point at which execution
becomes permissible.

`invariant` was proposed as an eleventh type and rejected — see ADR-007.

Finer distinctions live in tags, which sprawl harmlessly, rather than in types,
which are load-bearing for filters.
