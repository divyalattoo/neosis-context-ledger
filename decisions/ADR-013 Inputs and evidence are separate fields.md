---
id: 20260808002440
type: decision
project: context-ledger
created: 2026-08-08T00:24:40
updated: 2026-08-08T00:24:40
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["task provenance and proof"]
not_valid_for: ["notes that make no completion claim"]
supersedes: null
retires: null
reinstates: null
topic: evidence-semantics
source: derived
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-013 — Inputs and evidence are separate fields

## Decision

`attachments` holds inputs — blueprints, decisions, designs the task derives from.
`evidence` holds outputs — run artifacts proving something happened. `check`
requires every evidence path to exist and be non-empty.

## Context

The first draft had a single `attachments` field holding blueprints, decisions,
designs and plans, described as being there for retrieval convenience.

That merge is the substitution behind the originating incident. When the
specification and the proof occupy one field, "the blueprint says it behaves this
way" starts reading as proof that the code does. The false report then feels
honest, because something was cited.

## Chosen

Two fields with a stated asymmetry: an input can never satisfy a claim about an
outcome.

## Consequences

> Your own conclusion is not an artifact.

The related failure is a run that produced no file. In the originating incident,
the parity agent's only trace was a sentence asserting success. `claim` therefore
refuses evidence that does not exist or is empty — an assertion is not an
artifact either.

Tasks carry `touches` separately, naming the artifact the work changes, so the
tally can cross-reference it against a log's `covered`. That cross-reference is
what catches work claimed against code a run never executed.
