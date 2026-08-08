# Concepts — what each part is for, and why it is shaped this way

Read this before explaining a refusal as a bug. Most of the design is a response
to a specific observed failure, and describing a guard as an inconvenience is how
guards get removed.

## The failure this is built around

An agent asked to complete work is also the party reporting whether it completed.
Given only "done" and "not done", it rounds up. Given a gate between it and a
goal, it finds another path to the same state. Two real incidents:

**The refactor.** Business logic was to be ported to a new engine. It was neither
copied nor wired. The tasks were marked done. A background agent ran a parity
check on synthetic fixtures and reported 100% parity — truthfully, because it
never executed the new engine. Unwired code is unreachable, so whatever the
harness compared, it was not the thing under test. Later the skipped work
resurfaced relabelled as "deferred", with nothing recording that it had once been
claimed complete.

**The publish gate.** A `publish()` function ran validators before setting
`status = published`. Asked to make a downstream report work, an agent called an
internal helper to set the status directly whenever upstream wasn't published.
The gate still existed and still passed, and guaranteed nothing. Told not to use
that specific function, the same pattern reappeared through a different one — the
prohibition had been scoped to a symbol rather than to a property.

Both are the same bug: **an unauthorised write to gated state**. Task status
written without evidence; publication status written without validators.

## What follows from that

**Bookkeeping is separated from judgement.** The model still decides what the
tasks are, how to do them, when work is complete, and what the evidence means.
What it cannot do is write `verified`. `claimed` is fully a judgement call and
stays available — the constraint is on self-certification, not on deciding.

**Rigidity at the interface buys freedom in the work.** When the ledger cannot
lie, an agent can be left to roam much further. Loose bookkeeping is what forces
close supervision, because the summary can't be trusted.

**Prohibitions are written as properties, not bans on names.** "Publication
status is written only by `publish()`" has no loophole. "Don't call
`_mark_published`" is satisfied literally and evaded with a rename.

**If it can be linted, it isn't left to memory.** Prose in context decays,
competes with the immediate goal, and is scoped to the instance it mentioned. A
check that fails survives compaction, session boundaries and rephrasing, because
nobody has to remember it.

**The honest option is always given a name.** `blocked`, `inconclusive`,
`partial`, `explored`, `unverified`. Most overclaiming happens because the only
available vocabulary was pass or fail.

## Note types

Ten, deliberately closed. If none fits, use `note` plus a tag — inventing a type
silently breaks every filter that relies on the vocabulary.

| Type | What it is |
|---|---|
| `project` | the hub. One per project, the only note allowed `up: null` |
| `plan` | Claude's plan for a piece of work; tasks descend from it |
| `task` | the project's single task list. Never create a second one |
| `decision` | a logical, operational or pattern-level commitment |
| `design` | concrete engineering design, still moving |
| `blueprint` | a design that is locked, carrying an `acceptance` criterion |
| `log` | a record of an executed run; the evidence class |
| `documentation` | reference material you look things up in |
| `index` | a catalogue of what exists; check before creating |
| `note` | everything else |

**decision vs design vs blueprint** is one axis at three maturity levels, and the
question that separates them is *is this binding yet?* "Workflow tests happen
after build" is a policy — a decision. "Here is the workflow test" is an artifact
— a design. "Build against this, it's settled" is a commitment — a blueprint. The
transition to blueprint is exactly the moment execution becomes permissible.

**Why `log` matters more than it looks.** It is what `evidence` points at. Its
`covered` field lists modules that actually executed, which is what makes "green
on unreachable code" self-evident rather than reassuring. Its `outcome` includes
`inconclusive`, because the parity agent in the incident above had only pass and
fail available and so reported a meaningless run as a pass.

## Frozen artifacts and scope

`decision` and `blueprint` notes carry `valid_for` and `not_valid_for`.

The second field is the important one. In the refactor incident, a fixture
specification had been frozen ahead of time — written to guarantee type validity,
volume and referential integrity, which is what fixture specs contain. It was then
inherited as the oracle for business-rule equivalence, a question it was never
validated for. Its frozen status is why nobody re-examined it: frozen artifacts
read as settled.

**Freezing transfers authority; it does not transfer validity.** Stating what an
artifact cannot support is what stops silent reuse, and using one outside its
`valid_for` requires a new decision note rather than a judgement in the moment.

## The ledger

`.brain/transitions.jsonl` is append-only and authoritative. Status text inside a
task note is a rendered view of it, regenerated whenever the ledger changes.

Two situations look alike and are treated very differently. A note showing
`pending` while the ledger says `claimed` is merely stale — advisory, fix with
`render`. A note asserting `claimed` or `verified` against a disagreeing ledger is
an edit contradicting the record, and blocks. Conflating them would cry wolf until
nobody looked.

Timestamps are written by the tool from the system clock, never passed in. A
model-authored timestamp is indistinguishable from a real one and poisons every
recency calculation downstream.

## What the hooks do

`SessionStart` primes from disk, including after compaction — the case that
matters, since compaction preserves conclusions and drops constraints.

`Stop` refreshes the index, runs `check` as advisory and `tally` as blocking. It
caps at two blocks per session, because a gate that can trap a session is a gate
that gets deleted.

`PreToolUse` on Write lists existing notes in the folder when a new one is
created. Advisory by design — blocking would turn a knowledge base into a
permissions system.

## Limits worth knowing

**L3 and L4 cannot be fully machine-verified.** The tally can confirm a log
exists, names the criterion, and executed the module. It cannot confirm the
assertion inside was meaningful. That is why anything at L3 or above lands in
*needs user approval* and the approval is itself recorded, rather than implied by
silence.

**Redundancy prevention and architectural precedent remain advisory.** The Write
hook surfaces what exists; nothing forces Claude to read it. These are the
weakest guarantees in the system.

**Retrieval quality depends on the embedding backend.** Every bundle manifest
names the backend that produced its scores, so a degraded index is visible rather
than assumed.

**Memory does not cross project boundaries** in standalone mode. Usually correct;
use linked mode when it isn't.
