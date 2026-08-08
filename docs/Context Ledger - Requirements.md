---
id: 20260808002422
type: documentation
project: context-ledger
created: 2026-08-08T00:24:22
updated: 2026-08-08T00:24:22
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Requirements

No formal requirements process took place. These are derived from what was built
and from the failures that motivated it, stated as testable statements so that a
future change can be checked against them.

## Functional requirements

| ID | Requirement |
|----|-------------|
| F1 | Task state is recorded in an append-only ledger; no operation rewrites or deletes a prior entry. |
| F2 | The `verified` status is writable only by the tally process, and no CLI path exposes it to a caller. |
| F3 | A task may enter `claimed` only with at least one evidence path that exists and is non-empty. |
| F4 | Leaving `claimed` or `verified` requires a stated reason. |
| F5 | The system recomputes the supported verification level from artifacts, independently of any claimed level. |
| F6 | A task whose claimed level exceeds its supported level causes a non-zero exit. |
| F7 | Verification at L3 or above requires explicit user approval, and the approval is recorded in the ledger. |
| F8 | Session priming loads the project hub, all frozen artifacts, the task note and the last handover, unconditionally. |
| F9 | Priming fails loudly when the active project cannot be identified; it never infers one. |
| F10 | Frontmatter is validated against a closed vocabulary of note types and a required field set. |
| F11 | A note whose rendered status contradicts the ledger is reported as a blocking error; a merely stale note is advisory. |
| F12 | Wikilinks are resolved to note ids in a graph artifact, so traversal does not require reading files. |
| F13 | Notes are chunked and embedded incrementally; unchanged notes are not re-embedded. |
| F14 | Context bundles include a manifest stating what was included, why, at what score, what was excluded, and which embedding backend produced the scores. |
| F15 | Log notes are excluded from similarity retrieval but remain reachable through the graph. |
| F16 | Session start, session stop and note creation are instrumented by hooks. |
| F17 | The system installs into any folder, standalone or linked to a central vault. |

## Non-functional requirements

| ID | Requirement | Target |
|----|-------------|--------|
| N1 | Retrieval latency at personal-vault scale | Under 50 ms for the vector search on fewer than 10,000 chunks |
| N2 | Install footprint | No multi-gigabyte dependency; ONNX runtime rather than torch |
| N3 | Dependency isolation | The verification layer functions with `pyyaml` alone |
| N4 | Cross-platform | macOS, Linux and Windows; no shell-specific timestamp calls |
| N5 | Idempotence | Re-running the installer never overwrites existing files without `--force` |
| N6 | Fail-closed | A decision naming a missing checker is a hard error, not a skipped check |
| N7 | Non-trapping | Enforcement cannot make a session unable to terminate |
| N8 | Auditability | Every state change carries a system-clock timestamp, an actor and, where applicable, evidence |

## Constraints

> A constraint that can be edited to make work pass is not a constraint.

The system must not rely on the model remembering anything that can be checked
mechanically. This rules out designs where a rule exists only as prose.

The protocol must survive compaction. This constrains where instructions live:
only the project-root `CLAUDE.md` is re-injected after compaction, so anything
load-bearing belongs there rather than in path-scoped rules.

Enforcement must not become a permissions system. The vault is a working
knowledge base, and guards that create routine friction get disabled, taking
their guarantees with them.

## Explicit non-requirements

Multi-user concurrency. The ledger is append-only but not locked; simultaneous
writers on a shared vault are out of scope.

Retrieval quality benchmarking. No relevance evaluation was performed; the
scoring weights are starting values to be tuned against real queries.

Automatic semantic verification. Confirming that a test's assertion is meaningful
is not attempted and is delegated to human approval.
