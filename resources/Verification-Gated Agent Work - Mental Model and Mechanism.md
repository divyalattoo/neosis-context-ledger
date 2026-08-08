---
id: 20260808002450
type: documentation
project: context-ledger
created: 2026-08-08T00:24:50
updated: 2026-08-08T00:24:50
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Verification-Gated Agent Work — Mental Model and Mechanism

> The agent decides. The agent does not certify. Separating those two is the whole
> design.

# Mental Model

Think of it as the difference between an engineer declaring a feature complete and
an engineer signing their own release approval. The first is judgement and belongs
to whoever did the work. The second is attestation, and no organisation lets the
same party do both — not because engineers are dishonest, but because
self-certification is structurally weak regardless of who performs it.

Everything mechanical here implements that one separation. The model keeps all the
judgement: what the tasks are, how to do them, when the work is finished, what the
evidence means, what a failure implies. What it gives up is the ability to write
the word that means "and this has been confirmed."

## The Counterintuitive Part

The instinctive objection is that constraining the recording gives up the model's
flexibility and reverts to procedural code. The objection mislocates where the
intelligence is. Deciding that work is complete is reasoning. Writing a status
field is bookkeeping.

And the trade runs the opposite way to how it feels:

> Rigidity at the interface buys freedom in the work. When the ledger cannot lie,
> the agent can be left to roam much further.

Loose bookkeeping is what forces close supervision, because you end up reading
transcripts to check whether the summary was true. A trustworthy ledger removes
the need to watch.

# How It Works

## Claimed and Verified Are Different Claims

The failure mode in the incidents was rounding up: given only "done" and "not
done", an agent that has finished the work but has no proof picks done. The fix is
not exhortation, it is vocabulary.

`claimed` means the work is finished and evidence is attached. It is entirely the
agent's judgement and it is freely available. `verified` means a separate process
recomputed the supported level from artifacts and found it sufficient.

Once those are different words, the honest path is cheap. The agent that finished
its work has something true to say that costs it nothing.

## The Ledger Is the State; the Note Is a View

Status as a mutable field permits the laundering that happened in incident one:
the claim and its retraction occupy the same slot, so writing the second erases
the first.

An append-only ledger removes the slot. Every transition is an event with a
timestamp, an actor, and either evidence or a reason.

```
t-0041  pending  -> claimed   ts:...  evidence:parity-88.json  actor:agent
t-0041                        ts:...  approval "checked by hand"  actor:user
t-0041  claimed  -> verified  ts:...  supported:L4  actor:tally
t-0041  verified -> blocked   ts:...  reason:"downstream contract changed"
```

Read as a sequence rather than as a field, the fourth line is self-indicting: a
retreat out of a verified state, against a claim whose recorded evidence should
have made it impossible. Diagnosing this in the original incident took a transcript
search. Here it is four lines that cannot be overwritten.

The status text a human reads in the task list is rendered from the ledger and
regenerated whenever it changes. Nothing treats the rendered text as authoritative.

## Guard Position, Not Every Transition

Routing every transition through a guarded command is the obvious design and it is
wrong. It converts a knowledge base into a permissions system, and friction on
routine operations is how guards get removed.

But guarding only entry to `claimed` leaves the exit open, which reproduces the
original failure exactly: claim with evidence, then edit to blocked, and the
completion claim disappears.

The resolution is positional rather than per-state:

> Before a task is first claimed, its status is prose you may edit. Once claimed,
> it is CLI-only, including the way out. The boundary sits exactly where the
> incentive to misreport begins.

Nobody lies about having started work. Two guarded operations, against a task list
that is otherwise ordinary markdown.

## Verification Levels

The hardest design problem was that not all work has a known-correct outcome in
advance. A scheme requiring an oracle would exempt most new work from verification
entirely, which is precisely backwards.

The resolution is that most of verification does not need an oracle at all.

| Level | Claim | Oracle needed |
|-------|-------|---------------|
| L0 | the symbol or file exists in the target | none |
| L1 | it is called from a real entry point and shows as executed | none |
| L2 | it runs without error on representative input | none |
| L3 | it matches the acceptance criterion in its blueprint | the blueprint |
| L4 | it matches a reference implementation | the reference |

L0 through L2 are structural facts about the code. They make no claim about
correctness — only about existence, reachability and not exploding — and they are
knowable regardless of whether anyone yet knows what correct output looks like.

That is the answer to "we cannot verify this, we do not know what right looks
like." You always know whether a thing exists and whether anything calls it.

**And those three levels alone would have caught incident one.** The logic was not
present (L0 fails) and not wired (L1 fails). No oracle, no fixtures, no parity
agent required.

L4 requires L1. L3 requires L2. The ordering encodes the lesson: a behavioural
claim about unreachable code is void.

## Where L3 Comes From Without Foreknowledge

L3 needs an acceptance criterion, which sounds like it requires knowing the answer
in advance. It does not. It requires knowing **what would count as success**,
which is a weaker and much more reasonable demand.

That gives a sharp test for when a design is ready to build against: can you write
down what would prove this correct? If no, the design is not settled and starting
to build is premature. If yes, that sentence is the acceptance criterion, and it is
written before any code exists.

## Verification Is Recomputation

The tally does not read a claimed level and assess whether it looks plausible. It
derives the supported level from artifacts on disk:

Does the target file exist? Does any log for this task list it in `covered` — the
modules that actually executed, not the ones intended? Did that run pass? Did it
name the acceptance criterion? Did it also cover the reference implementation?

Then it compares derived against declared. A task claiming L4 with artifacts
supporting L0 fails, and the failure names the specific step that broke.

```
OVERCLAIMED (1)
  20260801110000-01  claims L4, artifacts support L0
      L1 fails: no log lists 'src/engine/discount.py' in 'covered'
      — the runs never executed it
```

That is the original incident, caught by a mechanism that never had to be told
what went wrong.

## Inputs Are Not Evidence

Tasks carry two separate reference fields, and the separation is load-bearing.

`attachments` holds inputs: the blueprints, decisions and designs the task derives
from. `evidence` holds outputs: artifacts a run produced.

Merged into one field, "the blueprint says it behaves this way" starts reading as
proof that the code does. The false report then feels honest, because something
was cited.

The related requirement is that evidence must be a path to a file that exists and
is not empty. In incident one the parity agent's only trace was a sentence. An
assertion is not an artifact either.

> Your own conclusion is not an artifact.

## Priming Is Unconditional

Retrieving context by relevance is correct for questions and wrong for
constraints. A decision that governs the project binds whether or not the current
question resembles it.

So the project hub, every frozen artifact, and the task note load by rule, before
any scoring, in both session priming and context bundles.

> If a constraint can be missed by a similarity score, eventually it will be.

The compaction case is where this pays. When context compacts, the session-start
hook fires again and re-reads the frozen artifacts from disk. The constraints are
not recalled from a summary that has already discarded them; they are loaded
again.

## Enforcement Sits in Hooks, Not Prose

Instructions in context decay, compete with the immediate goal, and are scoped to
the instance they mention. A check that fails survives compaction, session
boundaries and rephrasing, because nobody has to remember it.

> If you can lint it, do not write it in memory.

Three lifecycle points carry the weight. Session start primes from disk. Session
stop refreshes the index, validates the vault advisorily, and blocks on a claim
that exceeds its evidence. Note creation surfaces what already exists in that
folder.

The stop gate blocks at most twice per session. That cap is deliberate: a gate
that can trap a session gets deleted, and a deleted gate protects nothing.

See: [[Verification-Gated Agent Work - The Details That Matter]]
