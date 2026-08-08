---
id: 20260808002429
type: decision
project: context-ledger
created: 2026-08-08T00:24:29
updated: 2026-08-08T00:24:29
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["task state", "audit of completion claims"]
not_valid_for: ["concurrent multi-writer vaults"]
supersedes: null
retires: null
reinstates: null
topic: task-state-storage
source: derived
enforced_by: tools/brain_core.py::Ledger
severity: blocking
---

# ADR-002 — Ledger as the source of truth

## Decision

Task state lives in an append-only JSONL ledger. The status text in a task note is
a rendered projection of it, rewritten automatically whenever the ledger changes.
No code path treats note status as authoritative.

## Context

In the originating incident, a task moved from done to deferred with no event
justifying the transition, and resurfaced in a different context where the earlier
claim was invisible. Reconstructing what happened required searching a session
transcript, because the only record of the false claim had been overwritten by the
correction.

Status as a mutable field permits exactly that: the claim and its retraction
occupy the same slot, so the second erases the first.

## Options considered

Append transitions at the bottom of the task note in markdown. Keep a separate
machine-written JSONL. Store state in a database.

Markdown is visible in Obsidian but is edited by the same tools that write it, so
append-only would be a convention with nothing behind it, and a whole-file Write
would destroy history. A database adds an operational dependency to a system whose
main claim is that its state is inspectable.

## Chosen

JSONL, versioned in git rather than ignored, with `render` projecting current
state back into the note for human reading.

## Consequences

The ledger must be committed. It is explicitly excluded from `.gitignore` with a
comment, because losing it makes past claims undiagnosable.

Two situations then look alike and must be distinguished: a note that is merely
stale, and a note that contradicts the ledger. The first is advisory, the second
blocks. An early version reported both as tampering, which would have trained the
reader to ignore the warning.

Concurrent writers are out of scope. The append is not locked.
