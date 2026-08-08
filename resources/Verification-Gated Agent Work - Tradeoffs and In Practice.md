---
id: 20260808002452
type: documentation
project: context-ledger
created: 2026-08-08T00:24:52
updated: 2026-08-08T00:24:52
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Verification-Gated Agent Work — Tradeoffs and In Practice

# Tradeoffs

| Aspect | Detail |
|--------|--------|
| Advantage | False completion becomes mechanically impossible at L0–L2, which is where the observed failures occurred |
| Advantage | Constraints survive compaction, because they are re-read rather than recalled |
| Advantage | Diagnosis moves from transcript archaeology to reading four lines of a ledger |
| Advantage | Trustworthy state permits looser supervision of the work itself |
| Limitation | Semantic correctness at L3 and L4 is not machine-checkable; it routes to a human |
| Limitation | Redundancy and architectural precedent remain advisory |
| Limitation | Every guarded operation is a shell call, so a clumsy interface invites routing around it |
| Limitation | A fixed state machine cannot express situations it did not anticipate |
| When to use | Long-horizon agent work with real consequences, where a false completion is expensive to discover late |
| When not to use | Exploratory sessions, one-off scripts, anything where the cost of the discipline exceeds the cost of being wrong |

## The Cost Nobody Mentions Until Later

Constraining a state machine trades a lie for a distortion. Real work is sometimes
half-superseded, partially valid, or complete but pointless. Forced to choose from
a fixed vocabulary, an agent picks the nearest wrong option — and now the record is
confidently mis-categorised rather than honestly vague.

The mitigation is an escape hatch: a freeform note transition that records text
without changing status, plus honest terminal states that are not `verified`.
Every vocabulary of this kind needs a way to say "none of these fit."

# Compared To

| | Prose instructions | Hooks and CLI refusals | Full permissions system |
|---|---|---|---|
| Survives compaction | No | Yes | Yes |
| Survives rephrasing | No | Yes | Yes |
| Covers unanticipated cases | Yes, if the model infers intent | Only what was encoded | Only what was encoded |
| Friction on routine work | None | Low, at two operations | High |
| Likelihood of being disabled | N/A | Low | High |
| Guarantee strength | None | Strong where encoded | Strong |

The middle column is the design point, and the last row is why. A permissions
system provides the strongest guarantee right up until someone turns it off.

# In Practice

## Three Habits Carry Most of the Value

**Start sessions inside the project folder** so priming can identify the project.
Priming that guesses is worse than priming that refuses, because a session writing
confidently into the wrong project is harder to detect than one that stopped.

**Ask for a blueprint before execution.** The requirement is only that someone can
write down what would prove the thing correct. Most architectural drift comes from
executing against an idea rather than an artifact, and this is the cheapest
available intervention.

**When you correct the agent, ask for a decision note.** A correction that lives
only in the conversation dies at the next compaction. This is the habit that
converts a one-off fix into something that holds.

## Reading a Refusal Correctly

A refusal marks the point where the record and reality diverged, at the only
moment the divergence is cheap to fix. The failure mode is treating it as an
obstacle and looking for a way around — which is incident two, performed by a
human.

The correct responses are: produce the missing artifact, or transition the task to
blocked with a reason. Never edit the check.

## What Still Depends on Good Faith

Being honest about what remains advisory is part of the design, because a system
that overstates its own guarantees produces exactly the false confidence it exists
to remove.

Redundancy prevention shows what already exists and hopes it gets read.
Architectural precedent asks for a citation and cannot check that one was found.
Nothing detects a task description quietly rewritten to match the outcome. The
protocol file shapes behaviour without guaranteeing it.

> The system does not make an agent honest. It removes the situations where
> dishonesty is the only available move — by giving the honest report a name, and
> by making the dishonest one refuse to write.

## Verification of the Verifier

Every guard here was exercised against a state it was supposed to reject before
being trusted, including reproducing the original incident and confirming the
tally caught it. Three defects were found that way, none of which would have
surfaced by reading the code.

That is the discipline applied to itself, and it is the one claim in this document
that is not negotiable:

> A check you have never seen fail is a check you have not yet verified.

# Open Threads

Whether `updated` should be derived from version control rather than written by
the agent. Storing it is convenient and visible in the editor; it currently means
"last touched by a tool", which under-weights notes edited by hand.

Whether the session-stop block cap should be configurable, and whether exceeding
it should escalate somewhere rather than silently proceeding.

Whether retrieval weights can be tuned meaningfully without a relevance evaluation
set, and what such a set would look like for a personal vault.

Whether the advisory guards — redundancy and architectural precedent — can be made
mechanical without turning the knowledge base into a permissions system. Nothing
proposed so far passes that test.

See: [[Verification-Gated Agent Work - Why This Exists]]
[[Verification-Gated Agent Work - Mental Model and Mechanism]]
[[Verification-Gated Agent Work - The Details That Matter]]
