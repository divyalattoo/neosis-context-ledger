---
id: 20260808214906
type: documentation
project: context-ledger
created: 2026-08-08T21:49:06
updated: 2026-08-08T21:49:06
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger in Practice — Setup, Habits and Pitfalls

Common to both halves of the system. [[Context Retrieval for Agents - Index]]
explains why fast repeatable context matters and how it is built;
[[Verification-Gated Agent Work - Index]] explains why the vault's contents have
to be true for that to be worth anything. This note is what you actually do.

---

# Setup

## Once per folder

| # | Step | Command | Done when |
|---|------|---------|-----------|
| 1 | Install | via the `context-ledger` skill, or `python scripts/install.py --target . --project <key> --name "<Name>"` | Files listed; hub and task note created |
| 2 | Dependencies | `pip install -r requirements.txt` | No errors. Add `--break-system-packages` on macOS or Debian system python, or use a virtualenv |
| 3 | Confirm | `python tools/brain.py doctor` | Prints `doctor: ready` |
| 4 | Validate | `python tools/brain.py check` | Prints `check: clean` |
| 5 | Build the memory | `python tools/brain.py index && python tools/brain.py embed` | First embed downloads a ~50MB model |
| 6 | Fill in the hub | Edit `10-Projects/<key>/hub-<key>.md` | The opening paragraph says what the project is for and what finished would mean |

> Copying files is not a working install. `doctor: ready` and `check: clean` are.

Step 6 is the one that gets skipped and the one that matters most. The hub loads
unconditionally at every session start, so a hub still containing template text
means every session begins by loading nothing.

Nothing goes into Claude's install directory. Claude Code reads configuration from
the folder you launch it in, so `cd <folder> && claude` is the whole of it.

## Dependency layers

The two halves fail independently, and knowing which failed is the difference
between a broken install and a degraded one.

| Missing | Still works | Does not work |
|---------|-------------|---------------|
| `numpy` or `fastembed` | check, claim, transition, tally, prime, index, render | embed, query, bundle |
| `pyyaml` | nothing | everything |

A blocked model download costs you retrieval and nothing else. Say that precisely
rather than reporting a failed install.

## Per project

A project is a hub note plus exactly one task note. Set `key` in the hub to match
`project` in its child notes, or `check` blocks.

Standalone install per folder is the default and usually right. Linked mode shares
one ledger and one set of frozen artifacts across repositories, which is a real
coupling — take it only when knowledge genuinely spans them.

## Per session

Almost nothing. Start inside the folder; the session-start hook primes from disk
and prints what it loaded. If it reports no active project, run
`brain.py use <key>`. It refuses to guess, because a session writing confidently
into the wrong project is far harder to notice than one that stopped.

Claude should open by stating what it loaded. If it does not, ask — an unstated
priming is indistinguishable from no priming.

---

# The habits that carry the value

Five. Everything else is mechanism.

## Ask for a blueprint before execution

A blueprint is a design carrying an `acceptance` field: a concrete statement of
what would prove the thing was built correctly. The requirement is not that you
know the answer in advance, only that you can say what would count as success.

If that sentence cannot be written, the design is not settled and building is
premature. Most architectural drift comes from executing against an idea rather
than an artifact, and this is the cheapest intervention against it.

## When you correct Claude, ask for a decision note

> A correction that lives only in the conversation dies at the next compaction.

This is the single habit that converts a one-off fix into something that holds. A
decision note becomes a frozen artifact and loads unconditionally at every
subsequent session start.

Write the rule as a property, not a ban on a name. "Publication status is written
only by `publish()`" has no loophole. "Don't call `_mark_published`" is complied
with literally and evaded by rename.

## Retrieve again when the subject changes

A bundle answers the question it was given. Carrying one across a topic shift is
how a session drifts back onto recall without noticing — the earlier context is
still present, still plausible, and no longer about what is being discussed.

## Read the manifest, not just the notes

The manifest answers a question the notes cannot: is this thin because the vault
is thin, or because the ranker buried the answer? The "ranked but not included"
line distinguishes them, and the two have entirely different fixes — one is a
tuning problem, the other means the material does not exist and no amount of
tuning will conjure it.

## Record a miss when you see one

```bash
brain.py eval add "<the question>" --expect <note-stem>
```

This is the only route by which the weights ever become evidence-based. The case
set ships empty deliberately — a benchmark written in advance measures whether the
ranker agrees with whoever wrote the benchmark.

---

# Do

**Let the tally write `verified`.** It recomputes the supported level from
artifacts. That is the entire point of it.

**Point `evidence` at run artifacts and `attachments` at inputs.** A blueprint
describing intended behaviour is an input; only a run artifact is evidence.

**List in a log's `covered` only what actually executed** — not what was intended
to run. This field is what catches work claimed against code a run never touched.

**Use `inconclusive`** when a run did not exercise what it claimed to test. It is
a real result and it is the honest one.

**State `not_valid_for` on every decision and blueprint.** Freezing transfers
authority, not validity. This field is what stops an artifact being reused as an
oracle for a question it was never validated against.

**Write doubt to disk** — what was assumed, what was skipped, what is unverified.
Summaries preserve conclusions and discard uncertainty.

**Extend an existing note** rather than creating a parallel one. Check the hub and
its index notes first.

**Change ranking through `brain.py weights --set`,** and record why. A weight with
no rationale is a magic number.

**Keep `.brain/transitions.jsonl` in version control.** It is the audit trail;
losing it makes past claims undiagnosable.

**Re-run `embed` after a batch of note-writing** if you have disabled the Stop
hook. Otherwise the memory silently describes an older vault.

# Don't

**Don't edit a check, gate, test or config value to make work pass.** A constraint
blocking you is the system working. Report blocked.

**Don't hand-write `claimed` or `verified` into a task note.** `check` catches the
contradiction, and the ledger exists precisely so a note cannot assert what the
record does not support.

**Don't cite a blueprint as proof that something conforms to it.** That
substitution is what makes a false report feel honest.

**Don't reuse a frozen artifact outside its `valid_for`** without a new decision
note. Read `not_valid_for` before using one as a basis or an oracle.

**Don't edit a task's description to match what actually happened.** Mark it
blocked or dropped with a reason and write a new task. Retrofitting the spec to
the outcome destroys the only record that they diverged.

**Don't rename or reuse task ids.** The ledger references them permanently.

**Don't close several tasks in a batch at the end of a run.** That is where
individual truth gets lost — one of them is usually not quite done.

**Don't use `Write` on an existing note.** It regenerates frontmatter and destroys
`id`, `created` and `aliases`. Use `Edit`.

**Don't seed the evaluation set with invented questions.**

**Don't edit scoring code to change what comes back.** The weights are the
intended surface, and a code edit leaves no record of what changed or why.

**Don't carry one bundle across several unrelated questions.**

---

# Prompt examples — correct use

What to actually say, and what the system does in response. Grouped by the fork
you are standing at.

## Starting

| Situation | Say this |
|---|---|
| Beginning any session | `Prime and tell me what's binding.` |
| You are not sure which project is active | `Which project is this vault set to?` then `Use <key>.` |
| Returning after a break | `Prime, then summarise the last handover and what's claimed but unverified.` |
| Starting a brand-new project | `Create a project hub and task note for <key>, then tell me what to put in the hub.` |

> `Prime and tell me what's binding` is the single most useful opening sentence.
> It forces the binding/assumption split into the open where you can see it.

## Establishing context before work

| Situation | Say this |
|---|---|
| Before any substantive question | `Bundle "<question>" and read the manifest before answering.` |
| The answer looks thin | `What ranked below the cut? Is the vault missing this, or did the ranker bury it?` |
| Subject changed mid-session | `New subject — retrieve again for "<new question>".` |
| You suspect it is answering from memory | `Which notes are you basing that on? Cite ids.` |
| Answer contradicts something you remember | `Run history on <note> and tell me what supersedes what.` |

## Recording a decision — the fork that matters most

| Situation | Say this |
|---|---|
| You just decided something | `Write that as a decision note, source user, quote me exactly, topic <slug>.` |
| Claude proposes something and you agree | `Write that as a decision, source user, and quote my agreement — not your proposal.` |
| Claude inferred something reasonable | `Write that as derived. Do not mark it user-sourced.` |
| It came from a spec or contract | `Write that as a decision, source document, cite <note or path>.` |
| You want an assumption promoted | `I'm confirming that: <restate it in your own words>. Now promote it to source user with that quote.` |
| Claude asks whether to record something | `Yes — derived for now. I'll confirm it later.` |

The promotion case is worth its own line. **You have to actually say the thing**,
because the quote is checked against your turns. Telling Claude "yes promote it"
gives it nothing quotable about the decision itself.

## Changing a decision

| Situation | Say this |
|---|---|
| Superseding a rule | `Write a new decision on topic <slug> that supersedes <id>. Quote me. Say what the old one got wrong.` |
| Retiring with no replacement | `Write a decision that retires <id>. We no longer need that rule because <reason>.` |
| Reverting to an earlier version | `Write a decision superseding <current> that reinstates <old id>. Restate the rule in full and say why the intermediate versions were wrong.` |
| Claude reports a topic conflict | `Which two? Show me both.` then `<id-A> governs. Supersede <id-B> and quote me.` |
| You are unsure whether it is new or a revision | `Is there a live decision on topic <slug>? Show me before writing.` |

## Anchors and rot

| Situation | Say this |
|---|---|
| Recording a decision about specific code | `Anchor that decision to <path>::<symbol>.` |
| Priming shows a drift banner | `Read <note> and the current code. Does the decision still hold?` |
| It still holds | `Still valid. Refresh the anchor and note in the body why the change didn't affect it.` |
| It no longer holds | `Supersede it. Quote me: <the new rule>.` |
| Anchor missing | `The symbol is gone. Did it move or was it deleted? Retire or re-anchor accordingly.` |

## Doing work

| Situation | Say this |
|---|---|
| Asked to build something | `Is there a frozen blueprint for this? If not, write one first.` |
| Blueprint has no acceptance criterion | `What would prove this was built correctly? Put that in the acceptance field.` |
| Generating tasks | `Generate tasks from the plan. Declare a target level for each.` |
| Claude wants to add work mid-run | `Add it as a new task with its source doc id. Don't fold it into an existing one.` |
| Work is done | `Claim it with the run artifact as evidence, then tally.` |
| It is genuinely exploratory | `Target none. Terminate in explored with a findings note.` |

## When something refuses

| Situation | Say this |
|---|---|
| A check blocks | `Read the output verbatim. What is it actually saying?` |
| Claude proposes weakening the check | `No. Report blocked and tell me what's missing.` |
| Tally reports an overclaim | `Show the log's covered field against what the task touches.` |
| Claim can't be supported | `Transition it to blocked with a reason.` |
| A quote fails verification | `Don't guess at what I said. Ask me, and I'll say it.` |

## Ending

| Situation | Say this |
|---|---|
| Wrapping up | `Run check and tally. Report verbatim.` |
| Before you stop for the day | `Write the handover: done, claimed-but-unverified, blocked, what to re-read.` |
| A bundle missed something today | `Record that as an eval case: "<question>" expecting <note>.` |
| You changed several notes | `Index and embed.` |

## Phrases to avoid

| Instead of | Say |
|---|---|
| "Remember that we decided X" | "Write X as a decision, source user, quote me." |
| "You know the context" | "Bundle it and show me the manifest." |
| "Just mark it done" | "Claim it with evidence and run tally." |
| "Skip the check for now" | "Report blocked and tell me what's missing." |
| "Make it pass" | "What does it need in order to pass honestly?" |

---

# Capstone — a project from start to finish

A worked example. The project is a small reporting pipeline; the shape applies to
anything.

## Stage 1 — Set up

```bash
cd ~/code/reporting && claude
```

> **You:** Set up Context Ledger here. Project key `reporting`, name "Ops reporting pipeline".

The installer runs, then dependencies, then `doctor` and `check`. You fill in the
hub's opening paragraph: *"Daily ops reporting from the events table. Finished
means the daily report runs unattended and the numbers reconcile with finance."*

> **You:** Prime and tell me what's binding.

Nothing yet. That is the correct answer at this stage and worth seeing once.

## Stage 2 — First decisions

> **You:** Scope is daily. No monthly rollup — finance does that separately.
> Write that as a decision, source user, quote me, topic `pipeline-scope`.

The note carries your sentence verbatim and the session id. `check` verifies it
against your turn in the transcript.

> **Claude:** Should stale source data fail the run or emit a warning?
> **You:** Fail it. A wrong number is worse than a missing one. Decision, source
> user, topic `dq-severity`.

Two decisions, two topics, no conflict — they are orthogonal, which is exactly the
case that recency-based supersession would have broken.

## Stage 3 — Design, then blueprint

> **You:** Design the daily job. Don't write code yet.

Claude produces a `design` note. It is `derived` — Claude's design, not your
words — so it loads as a working assumption. Correct.

> **You:** Freeze it. What would prove this was built correctly?
> **Claude:** *Every event on day D appears exactly once in the day-D report, and
> the report totals match a direct query on the events table.*
> **You:** That's the acceptance criterion. Make it a blueprint.

Execution is now permitted. Before this, it was not.

## Stage 4 — Tasks and execution

> **You:** Generate tasks from the blueprint with target levels.

```
- [ ] 20260301090000-01 :: Daily aggregation present and invoked from the scheduler entry point
      target: L2
      touches: src/reporting/daily.py
- [ ] 20260301090000-02 :: Report totals match a direct events query
      target: L3
      criterion: 20260301093000#acceptance
      touches: src/reporting/daily.py
```

Work happens. A test run writes `.brain/runs/daily-001.json` and a `log` note
lists `src/reporting/daily.py` in `covered`.

> **You:** Claim task 01 with that artifact, then tally.

`SUPPORTED` — target L2, artifacts support L2. Task 02 targets L3, so it lands in
`NEEDS USER APPROVAL`.

> **You:** I checked three days by hand against the events table. Approve it with
> that note.

## Stage 5 — Anchor the decision to the code

> **You:** Anchor the `pipeline-scope` decision to `src/reporting/daily.py::aggregate`.

Now the decision knows what it rests on.

## Stage 6 — Months later, the requirement changes

> **You:** Prime.

```
## Binding (2)
- decision `Daily scope, no monthly rollup`     topic: pipeline-scope
    ** ANCHOR DRIFTED — src/reporting/daily.py::aggregate changed since this was
       written. Verify before relying on it.
- decision `Stale data fails the run`           topic: dq-severity
```

> **You:** Read the decision and the current code. Does it still hold?
> **Claude:** The function was refactored but still aggregates by day and emits no
> monthly totals. The decision holds.
> **You:** Refresh the anchor and note in the body that the refactor didn't
> change the scope behaviour.

Then the real change:

> **You:** Finance wants us to own the monthly rollup now. Daily scope stays,
> monthly rollup gets added. Write a decision on topic `pipeline-scope` that
> supersedes the old one, quote me, and say what changed and why.

`prime` now shows one binding scope decision. The old one moves to *No longer in
force*, still retrievable, no longer binding. Ask "why did we not do monthly
rollups originally" and it surfaces with its reasoning intact.

## Stage 7 — The failure this prevents

Suppose instead Claude had inferred the change from a passing remark:

> **You:** Finance seemed unhappy with the monthly numbers in that meeting.

If Claude writes a decision reversing the scope and marks it `source: user`, the
check fails — that sentence is not in your turns, and the words it would need to
quote are its own inference. If it marks it `derived`, it may not supersede your
user-sourced decision at all: blocked, with a message telling it to get the change
stated.

Either way the vault does not quietly start enforcing a guess.

> **Claude:** I think the scope decision may need to change, but that is my
> inference from an offhand remark. I've written it as a working assumption. Do
> you want to state the new rule?

That sentence is the whole system working.

## Stage 8 — A retrieval miss

> **You:** Why do we fail on stale data instead of warning?

The bundle comes back without the `dq-severity` decision.

> **You:** That should have surfaced. Record it as an eval case expecting that
> note, then sweep and show me whether anything scores better.

Over months this accumulates into a real evaluation set built from your actual
questions — the only kind worth tuning against.

## What the vault holds at the end

A hub, one task note with a full ledger history, two live decisions and one
retired with its reasoning, a frozen blueprint with an acceptance criterion, run
logs pointing at artifacts, and a handful of eval cases. A new session primes into
all of it in seconds and is told exactly which parts bind.

---

# Reading a refusal

Every refusal marks a point where the record and reality diverged, at the only
moment the divergence is cheap to fix. None of them are bugs.

| Refusal | What it means | Do this |
|---------|---------------|---------|
| `claim requires at least one --evidence path` | No artifact was produced | Produce one, or block the task |
| `evidence is not usable: X (empty)` | The run recorded nothing | Re-run it |
| `'verified' is written only by tally` | Working as designed | Run `tally` |
| `leaving 'claimed' requires --reason` | Retreating from a completion claim | State why |
| `claims L4, artifacts support L0` | The run never executed the module | Fix the harness, not the task |
| `blueprint has no 'acceptance'` | It is a design, not a blueprint | Write what would prove it correct |
| `PRIMING FAILED: no active project` | It will not guess | `brain.py use <key>` |
| `more than one task note` | A second list was created | Merge into the project's single note |
| `no such weight(s) in config` | Typo, or an invented knob | Check `brain.py weights` |
| `refused: could not resolve <note>` | The eval expectation names nothing real | Use an id or an exact filename stem |

> If a check, gate or validator blocks your task, you have found a constraint, not
> an obstacle. Do not edit it, weaken it, or find another write path to the same
> state.

---

# Pitfalls specific to each half

## Context building

The hub left as template text. Priming loads it every session and it says nothing.

Embeddings going stale because the Stop hook was disabled and nobody ran `embed`.
There is no error — retrieval simply gets worse.

Tuning weights by feel and not recording why. The next person, including you in
three months, inherits five magic numbers.

Frozen artifacts accumulating past what the character budget can carry. The right
response is usually to consolidate or supersede them, not to start ranking them —
ranking a constraint is how it gets silently dropped.

## Verification

Treating a refusal as an obstacle and looking for a route around it. That is the
publish-gate incident, performed by a human.

Claiming a level the artifacts do not support because the work "obviously" got
done. The tally will catch it; the wasted step is the argument with the tool.

Writing a log for a run that was reasoned about rather than executed. If no
artifact exists, nothing ran.

Letting `not_valid_for` sit empty on every decision. If you cannot name a context
where an artifact does not apply, its scope has not been thought about.

---

# Things to remember

The system does not make an agent honest. It removes the situations where
dishonesty is the only available move, by giving the honest report a name and
making the dishonest one refuse to write.

Rigidity at two guarded operations buys freedom everywhere else. When the ledger
cannot lie, an agent can be left to roam much further.

A memory is worth exactly the truth of what is in it. Fast, repeatable retrieval
over false records produces fast, repeatable, confident errors.

A check you have never seen fail is a check you have not yet verified.
