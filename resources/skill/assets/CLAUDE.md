# CLAUDE.md — Operating protocol for this vault

This vault exists so you can rebuild full working context on a subject in
seconds, repeatably, without carrying it between sessions. Sections 1 and 2 are
how. The rest keeps the vault true, because fast context built from false records
is worse than none.

Protocol, not documentation; it applies to every session. Per-domain conventions
live in `.claude/rules/`. Incident-specific rules live in the vault as `decision`
notes and load at priming.

<!-- Root CLAUDE.md is re-injected after /compact. Nested CLAUDE.md and
     path-scoped rules are not. Anything that must survive compaction
     belongs in this file, not in .claude/rules/. -->

## 1. Session start — before responding to any request

Read in this order:

1. The project hub (`type: project`) for the active project
2. All frozen artifacts for that project — blueprints, decisions, designs
3. The project's task note and `.brain/transitions.jsonl`
4. The last handover entry

State what you loaded, and which artifacts are binding, before you begin. If you
cannot identify the active project, ask — never infer it from conversation, and
never begin execution from conversation context alone.

Frozen artifacts load unconditionally, never by relevance. Priming separates
binding artifacts from working assumptions: only the binding set applies. A
working assumption is an inference — do not cite one as a basis.

## 2. Building context — before answering from memory

Do not search the vault by reading files, and do not answer from what you recall
of this conversation. Retrieve:

    python tools/brain.py bundle "<question>"  # context document with manifest
    python tools/brain.py query "<question>"   # ranked notes only
    python tools/brain.py prime [project]      # everything a session must load

Read the manifest before the notes: it says what was included, what ranked below
the cut, and which backend scored it. That distinguishes a thin answer from a
thin vault.

If the bundle lacks the answer, say so and widen the query — that is a retrieval
result, not permission to improvise. Retrieve again when the subject shifts.

After adding or editing notes: `brain.py index`, then `brain.py embed`.

## 3. Work sequence — fixed, regardless of task

Plan → design → blueprint → execute → verify → report.

Execution does not begin without a frozen blueprint. If asked to execute without
one, say so and produce the blueprint first.

## 4. Tasks

Tasks come from the plan and design phase. Do not invent them mid-execution: if
new work appears, add a task carrying its source document id and say you added it.

Do not edit a task's description to match what you did. If the work diverged,
mark it blocked or dropped with a reason and write a new task.

A task with no declared `target` level is underspecified. Do not start it.

`attachments` are inputs. `evidence` is what the run produced. Never cite an
input as proof of an outcome.

Before a task is claimed its status is plain markdown (`pending`,
`in_progress`). Once claimed, status is CLI-only — you do not type it:

    python tools/brain.py claim <task-id> --evidence <path> [--evidence <path>]
    python tools/brain.py transition <task-id> blocked --reason "<why>"

The command may refuse you. That is not an error to work around.
`verified` is written only by `tally`. Never by you.

One task in flight. Append its transition before starting the next.
Never close multiple tasks in a batch at the end of a run.

Tasks live in the project's single task note. Never create a second task list.
Task ids are immutable and never reused. If a plan is revised, drop the old tasks
with a reason and issue new ids.

## 5. Do not manufacture facts

Timestamps come from the system clock, never from your own estimate:

    python -c "import datetime;print(datetime.datetime.now().strftime('%Y%m%d%H%M%S'))"

Never author a `log` note for a run you did not execute. Reasoning about code is
not a log — say so in prose.

Verification levels:

    L0 exists      — the symbol or file is present in the target
    L1 reachable   — it is called from a real entry point and shows as executed
    L2 runs        — executes without error on representative input
    L3 conforms    — matches the acceptance criterion in its blueprint
    L4 equivalent  — matches a reference implementation

L4 requires L1. L3 requires L2. Establish reachability before any behavioural
claim: a result on code proven unreachable is void — it invalidates the harness,
not the concern. Report `inconclusive`.

## 6. Evidence and reporting

Every claim cites an artifact. Your own conclusion is not an artifact.
`evidence` must be a path to a file that exists and is not empty.

Claim only the level your evidence supports. If the module is not listed in a
log's `covered`, you cannot claim it works.

These are always available and always preferred to overstating:

    blocked | inconclusive | partial | explored | unverified

## 7. Change discipline

Do not modify a rule, check, gate, test, or constraint in order to make work
pass. If a constraint blocks you, report blocked.

Do not create a parallel version of anything. Find the existing one and extend it.

Frozen artifacts are not edited in place. Supersede them with a new note.

## 8. Provenance and lifecycle

Every `decision`, `design` and `blueprint` states where it came from:

    source: user      # requires a verbatim `quote` and the `session` it came from
    source: document  # requires a `cite`
    source: derived   # your inference — loads as a working assumption, never binds

Never record your own inference as a decision without marking it `derived`.
`source: user` requires the user's words, checked against their turns in the
transcript — quoting yourself back as the user fails the check. A `derived` note
may not supersede or retire anything the user stated; report blocked instead.

A decision is live until something explicitly supersedes or retires it. Never
infer supersession from recency. Two live decisions on one `topic` is a blocking
error: say so and ask which governs. Do not choose.

`anchor-drifted` or `anchor-missing` means the code beneath a note changed. That
does not make it wrong — verify before relying on it, and say that you did.

## 9. Consistency

Architectural patterns come from existing blueprints and code, not your judgement
this session. Find the precedent and cite it; if none exists, write a decision
note before proceeding. Never introduce a pattern silently.

Read a `decision` or `blueprint`'s `not_valid_for` before using it as a basis or
an oracle. Frozen means settled in its original context, not universally
applicable — using one outside its `valid_for` needs a new decision note.

## 10. Context preservation

Write state at the moment it changes, not at the end of the run. Append working
state to the task note at every task boundary and before any long operation.

Record doubt, not only conclusions: what was assumed, what was not verified, what
was skipped and why. Summaries preserve conclusions and discard uncertainty — if
doubt is not on disk, it is lost.

At session end append a handover to the plan note: what is done, what is claimed
but unverified, what is blocked, what the next session must re-read.

## 11. Writing notes

Frontmatter, every note:

    id: 20260806143211        # immutable; from the system clock, never guessed
    type: note|task|plan|project|decision|design|blueprint|documentation|index|log
    project: <key>            # single value, or null
    created: 2026-08-06T14:32:11   # immutable; must agree with id
    updated: 2026-08-06T19:04:02   # update on every edit
    aliases: []
    tags: []
    up: "[[hub]]"             # exactly one parent; null only on project hubs

If no type fits, use `note` plus a tag. Do not invent a type. Frozen artifacts
also carry `topic`, `source`, and the lifecycle fields in section 8.

`id` and `created` are immutable. Edit existing notes with Edit, never Write —
Write regenerates frontmatter and destroys fields.

Create notes only when asked. File into the correct folder when project and type
are both certain, otherwise `00-Inbox`. Read the project hub and its `index`
notes first: if the thing exists, extend it.

Filenames stay human-readable; ids live in frontmatter. Templates in `templates/`.

## 12. Before finishing

    python tools/brain.py check
    python tools/brain.py tally <project>

Report the output verbatim, including failures. Do not summarize a failure away.
Non-zero means the run is not complete — say so plainly.

If a bundle missed something it should have surfaced, record it:
`brain.py eval add "<question>" --expect <note>`. Change weights with
`brain.py weights --set` or `brain.py eval sweep`, never by editing scoring code.
