---
id: 20260808002426
type: documentation
project: context-ledger
created: 2026-08-08T00:24:26
updated: 2026-08-08T00:24:26
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — CLI Specification

`tools/brain.py` is the only interface to vault state. Commands are grouped by
whether they read, write derived state, or write the ledger.

Exit codes follow one rule: zero means the vault is in the state the command
asserts, non-zero means it is not. Nothing exits zero on a partial result.

## Integrity and truth

### `check`

Validates the vault. Read-only — deliberately, because a validator that edits
notes while validating them can make problems disappear.

| Property | Value |
|----------|-------|
| Writes | `.brain/ids.json` snapshot only |
| Exit 0 | No blocking errors |
| Exit 1 | One or more blocking errors |

Blocking conditions: unparseable frontmatter; missing required field; malformed or
duplicate `id`; unknown `type`; non-ISO timestamp; `created` disagreeing with
`id`; null `up` on a non-project note; `project` with no matching hub; blueprint
without `acceptance`; decision with `enforced_by` but no `severity` or an
unresolvable checker; log without an artifact, with an unknown outcome, or passing
with an empty `covered`; more than one task note per project; malformed,
duplicate, or underspecified task items; a status contradicting the ledger; a
hand-written `claimed` or `verified` with no ledger entry; evidence that does not
exist or is empty; a parent verified while a child is not.

Advisory conditions: unresolved wikilinks; a note whose id moved; a project hub
with a non-null `up`; a stale rendered status.

> A note showing `pending` while the ledger says `claimed` is stale and advisory.
> A note asserting `claimed` against a disagreeing ledger contradicts the record
> and blocks. Conflating the two would cry wolf until nobody looked.

### `claim <task> --evidence PATH [--evidence PATH]`

Moves a task to `claimed` and appends to the ledger. Re-renders the task note.

Refuses when: the task does not exist; it is already `claimed` or `verified`; no
evidence was supplied; any evidence path does not exist or is empty.

### `transition <task> <status> [--reason TEXT]`

Refuses when: the status is not in the configured vocabulary; the status is
`verified`, which only tally writes; the status is `claimed`, which must go
through `claim` so evidence is enforced; the task is currently in a guarded state
and no reason was given; the target is `blocked` or `dropped` and no reason was
given.

### `approve <task> --note TEXT`

Records user approval, required for targets at L3 and above. Appended as an
`approval` entry so acceptance is recorded rather than implied by silence.

### `tally [project] [--verbose]`

Recomputes the supported verification level for every claimed task and writes
`verified` where the artifacts support it. Emits a run artifact and a `log` note,
so the report is itself evidence rather than transcript output.

Level derivation:

| Level | Condition |
|-------|-----------|
| none | no `touches` declared |
| L0 | `touches` exists on disk |
| L1 | some log for this task lists `touches` in `covered` |
| L2 | such a log has `outcome: pass` |
| L3 | such a passing log's `asserts` equals the task's `criterion` |
| L4 | such a passing log also lists `reference` in `covered` |

| Exit | Meaning |
|------|---------|
| 0 | All claims supported |
| 1 | At least one overclaim, or items awaiting approval |

### `render [project]`

Rewrites status lines in the task note from the ledger. Called automatically after
`claim`, `transition` and `tally`, so drift is normally impossible; the manual
command exists for a note edited by hand.

## Context

| Command | Purpose |
|---------|---------|
| `index` | Rebuilds `graph.json`. Reports unresolved links and orphans. |
| `embed [--force]` | Chunks and embeds changed notes only. Reports counts and backend. |
| `query "<q>" [--project P] [--k N] [--hops N] [--limit N]` | Ranked notes with per-factor score breakdown. |
| `bundle "<q>" [--out FILE]` | Full context document with manifest. |
| `prime [project]` | Hub, frozen artifacts with their `not_valid_for`, live tasks, last handover. |
| `use <project>` | Sets `.brain/active`. Refuses an unknown key. |
| `doctor` | Python version, per-package availability by layer, vault state, embedding backend. |
| `provenance [--project P]` | Every frozen artifact: origin, whether it binds, quote verification, anchor state. |
| `history <note>` | Walks a supersession chain in both directions with live status at each step. |
| `anchor <note> [--update]` | Reports drift, or writes current hashes back. Refreshing is deliberately separate from detecting. |
| `weights [--set k=v,...]` | View or change retrieval weights. Rewrites individual lines in `config.yaml`, preserving its comments. Refuses an unknown key. |
| `eval add "<q>" --expect N` | Record a case from a real miss. Accepts note ids or filename stems; refuses an unresolvable reference. |
| `eval list` | Show recorded cases. |
| `eval run [--weights k=v]` | Score current weights: recall@k and MRR, plus per-case ranks and misses. Exit 1 if recall is below 1.0. |
| `eval sweep [--apply]` | Grid-search weight combinations against the cases, ranked by MRR then recall. `--apply` writes the winner to config. |

`eval` exits non-zero with an explanation when no cases exist. The set ships empty
deliberately — see ADR-015. Queries are encoded once per sweep rather than per
combination, since a sweep re-scores the same queries hundreds of times.

`prime` exits non-zero when no active project can be identified, and says so
rather than guessing. That refusal is the point: inferring the project from
conversation is how a session writes into the wrong one.

## Vault resolution

`BRAIN_VAULT` takes precedence when set, so a code repository can share a central
vault. Otherwise the tools walk up from the working directory looking for
`.brain/config.yaml`. The environment variable wins because a repository that has
opted into a shared vault should not silently fall back to a local one it happens
to contain.
