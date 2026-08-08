---
id: 20260808002436
type: decision
project: context-ledger
created: 2026-08-08T00:24:36
updated: 2026-08-08T00:24:36
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["instructions that must survive compaction"]
not_valid_for: ["per-directory conventions"]
supersedes: null
retires: null
reinstates: null
topic: protocol-location
source: derived
enforced_by: null
severity: null
---

# ADR-009 — Protocol lives in the root CLAUDE.md

## Decision

All eleven protocol sections live in the project-root `CLAUDE.md`. Path-scoped
`.claude/rules/` is reserved for per-domain conventions that are not load-bearing.

## Context

The initial plan split the protocol: general rules in `CLAUDE.md`, project- and
domain-specific conventions in `.claude/rules/` with `paths:` frontmatter, to keep
the always-loaded file small.

Checking the documentation revealed the deciding fact: the project-root
`CLAUDE.md` is re-read from disk and re-injected after compaction. Nested
`CLAUDE.md` files and path-scoped rules are not — they reload only the next time a
matching file is read.

Since surviving compaction is one of the four problems this system exists to
solve, a protocol rule parked in `rules/` would be exactly the false-safety case
being designed against.

## Consequences

The file runs to about 185 lines against a documented guidance of 200. There is
little headroom, and anything added should displace something rather than
accumulate.

Anything mechanically checkable is deliberately left out of the file and delegated
to the validator: enum membership, id uniqueness, timestamp format, broken links.
Prose restating a check would consume budget while decaying across sessions.

The documentation is also explicit that `CLAUDE.md` is context rather than
enforced configuration, which is the direct argument for the hook layer in
ADR-012.
