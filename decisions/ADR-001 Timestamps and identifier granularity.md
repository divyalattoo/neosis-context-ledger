---
id: 20260808002428
type: decision
project: context-ledger
created: 2026-08-08T00:24:28
updated: 2026-08-08T00:24:28
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["note identity", "recency scoring"]
not_valid_for: ["high-volume machine-generated notes"]
supersedes: null
retires: null
reinstates: null
topic: note-identity
source: derived
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-001 — Timestamps and identifier granularity

## Decision

Note ids are 14-digit second-granular timestamps. `created` is the ISO 8601
rendering of the same instant, and `check` asserts the two agree. Timestamps are
always read from the system clock by a tool, never authored by a model.

## Context

The first draft used minute granularity for `id` and second granularity for
`created`, which allowed the two to disagree, leaving no way to tell which was
correct. Separately, YAML deserialises bare timestamps into datetime objects, so
a non-ISO format like `2026-08-06-14:32:11` silently becomes a string and breaks
every sort and filter downstream.

The deeper problem is that a language model cannot know the current time and will
produce a plausible timestamp on request. A fabricated timestamp is
indistinguishable from a real one and permanently poisons recency scoring.

## Options considered

Keep `created` and derive `id` from it. Drop `created` and render it from `id` at
read time. Keep both at second granularity and validate agreement.

## Chosen

Both at second granularity with a validated agreement, because `created` stays
greppable and human-readable in the file while the redundancy provides a free
check on tampering.

## Consequences

Two notes created in the same second collide. This is not theoretical — it
occurred on the first installer run, and again across two installer invocations in
the same second. Any code creating notes must scan existing ids and advance past
collisions.

`updated` means "last time a tool or Claude touched this", not "last modified".
Edits made directly in Obsidian do not move it. Deriving it from git would be more
accurate but invisible inside the editor.
