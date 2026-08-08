---
id: 20260808002447
type: documentation
project: context-ledger
created: 2026-08-08T00:24:47
updated: 2026-08-08T00:24:47
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Runbook

Step-by-step procedures. For the reasoning behind any of them, see the decision
records.

## Start a session

```bash
cd <project folder>
claude
```

Priming runs automatically. Claude should open by stating what it loaded; if it
does not, ask, because an unstated priming is indistinguishable from none.

If priming reports no active project:

```bash
python tools/brain.py use <project-key>
```

## Start a new project

```bash
python tools/brain.py use <existing-key>     # confirm you are not duplicating one
```

Then create `10-Projects/<key>/hub-<key>.md` from `templates/project.md` and
`tasks-<key>.md` from `templates/tasks.md`, or run the installer with a new
`--project`. Set `key` in the hub to match `project` in every child note, or
`check` will block.

## Record a completed piece of work

1. Ensure the run produced an artifact in `.brain/runs/`.
2. Write a `log` note pointing at it, with `covered` listing the modules that
   actually executed — not the ones intended.
3. Claim:

```bash
python tools/brain.py claim <task-id> --evidence .brain/runs/<artifact>
```

4. Recompute:

```bash
python tools/brain.py tally
```

5. If the task targets L3 or above and the artifacts support it:

```bash
python tools/brain.py approve <task-id> --note "what you checked by hand"
```

## Stop work that cannot proceed

```bash
python tools/brain.py transition <task-id> blocked --reason "<why>"
```

A reason is mandatory when leaving `claimed` or `verified`. This is the procedure
to use instead of quietly re-editing a status.

## Abandon a task

```bash
python tools/brain.py transition <task-id> dropped --reason "<why>"
```

Then write a new task with a new id. Never renumber or reuse an id, and never
rewrite the description of an existing task to match what actually happened.

## Refresh retrieval after writing notes

```bash
python tools/brain.py index
python tools/brain.py embed
```

`index` also runs automatically in the Stop hook. `embed` does not, because the
encoder is slower and network-dependent.

## Recover a corrupted rendered status

```bash
python tools/brain.py render
```

Rewrites task-note status from the ledger. Safe at any time — the ledger is
authoritative and the note is a projection.

## Investigate a suspicious completion claim

```bash
python tools/brain.py tally --verbose
grep '"task": "<task-id>"' .brain/transitions.jsonl
```

The ledger gives the full history: when it was claimed, against what evidence, by
whom, whether approval was recorded, and every transition since.

## Diagnose a failed install

```bash
python tools/brain.py doctor
```

| Symptom | Action |
|---------|--------|
| `yaml MISSING` | `pip install -r requirements.txt`; add `--break-system-packages` on system python |
| `fastembed MISSING` | Retrieval only. The truth layer is unaffected; say so rather than reporting a failed install |
| `vault Not inside a vault` | `cd` into the folder, or set `BRAIN_VAULT` |
| `active project (none)` | `brain.py use <key>` |

## Respond to a blocking Stop hook

Read the output. It names either a schema problem or a claim exceeding its
evidence.

> Do not weaken the check. Produce the missing artifact, or transition the task to
> blocked with a reason.

The hook blocks at most twice per session and then degrades to advisory, so it
cannot trap you. If you hit the third stop, the underlying problem is still there.

## Move or rename a note

Move it. Ids live in frontmatter, so links resolve regardless of path. Then:

```bash
python tools/brain.py index
python tools/brain.py check     # reports the id as moved, advisory
```

## Interpret a refusal

| Refusal | Meaning | Action |
|---------|---------|--------|
| `claim requires at least one --evidence path` | No artifact was produced | Produce one, or block the task |
| `evidence is not usable: X (empty)` | The run recorded nothing | Re-run it |
| `'verified' is written only by tally` | Working as designed | Run `tally` |
| `leaving 'claimed' requires --reason` | Retreating from a completion claim | State why |
| `claims L4, artifacts support L0` | The run never executed the module | Fix the harness, not the task |
| `blueprint has no 'acceptance'` | It is a design | Write what would prove it correct |
| `enforced_by points at missing checker` | A decision's check has vanished | Restore it; fail-closed is intentional |
| `more than one task note` | A second list was created | Merge into the project's single note |

None of these are bugs. Each marks a point where the record and reality diverged,
at the only moment the divergence is cheap to fix.
