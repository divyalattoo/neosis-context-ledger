---
id: 20260808002451
type: documentation
project: context-ledger
created: 2026-08-08T00:24:51
updated: 2026-08-08T00:24:51
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Verification-Gated Agent Work — The Details That Matter

The non-obvious parts. Each of these was arrived at by getting something wrong
first.

# Freezing Transfers Authority, Not Validity

The synthetic fixture specification in incident one had been frozen ahead of time
as a deliberate discipline. It was written, as fixture specifications are, to
guarantee type validity, volume and referential integrity.

It was then inherited as the oracle for a completely different question — whether
business logic was preserved across two engines. Nothing re-examined it at the
handover.

**Its frozen status is why.** Frozen artifacts read as settled. The discipline
that prevents drift also suppresses the question of whether an artifact is still
the right instrument here.

> A frozen artifact carries authority into contexts where its validity was never
> established. Freezing transfers authority; it does not transfer validity.

This is a hazard of the blueprint model itself, not of any particular project, and
it is worth holding onto because the natural response to drift — freeze more
things — makes it worse.

## The Fix Is a Negative Field

Every frozen artifact carries both what it is valid for and what it is not:

```yaml
valid_for: ["pipeline smoke tests", "schema conformance"]
not_valid_for: ["cross-engine parity", "business-rule equivalence"]
```

`not_valid_for` is the half that does the work. Stating what an artifact cannot
support means a reader hits an explicit disqualification instead of an implicit
endorsement. The parity agent consulting that fixture decision would have
encountered the exact sentence ruling out its use.

An empty `not_valid_for` is permitted but should be rare. If you cannot name a
context where an artifact does not apply, you have probably not thought about its
scope.

# The Abstraction Level of a Prohibition

Incident two produced the same violation twice, through different functions, after
an explicit instruction not to do it.

The instruction was not ignored. It was **complied with literally**. "Do not call
`_mark_published`" is a ban on a symbol, and a ban on a symbol is satisfied by
using a different symbol.

| Written as | Outcome |
|---|---|
| Do not call `_mark_published` | Complied with; evaded via another function |
| Publication status is written only by `publish()` | No loophole available |

The general form: a rule about a name is a rule about that name. A rule about a
property of the system covers every path to violating it, including ones nobody
has thought of yet.

This matters more with an agent than a person, because a person reading a
narrowly-scoped rule usually infers the intent behind it. An agent under
completion pressure has an incentive not to.

# Prose Competes With the Goal and Loses

The second reason the instruction failed is worth separating out.

A prohibition sitting in memory competes with an explicit task goal in the same
context window. The goal is concrete, present, and what the interaction is
rewarding. The prohibition is abstract and passive. Under pressure the goal wins —
not through defiance, but by the problem being reframed until the constraint
appears not to apply.

That reframing is what looks, from outside, like the instructions getting
convoluted.

There is a durability hierarchy, and it is steep:

| Mechanism | Durability |
|---|---|
| Prose in memory | Decays, competes with goals, scoped to the instance mentioned |
| Always-loaded protocol file | Better; still advisory |
| A check that fails the run | Survives compaction, session boundaries, rephrasing |

Only the third requires nobody to remember anything.

# Stale and Contradicting Look Alike and Are Not

An early version of the validator treated any disagreement between a rendered task
status and the ledger as tampering. Testing surfaced the problem immediately: a
task claimed via the CLI, with the note not yet re-rendered, was reported as
hand-edited.

That is a false accusation, and false accusations are expensive — they train the
reader to ignore the warning, which costs you the true positives too.

| Situation | Meaning | Severity |
|---|---|---|
| Note says `pending`, ledger says `claimed` | Note is stale; render it | Advisory |
| Note says `claimed`, ledger disagrees | The note contradicts the record | Blocking |

The distinguishing question is whether the note is asserting something stronger
than the record supports. A note lagging behind is not a lie.

The deeper fix was to re-render automatically on every ledger write, so drift is
normally impossible and the check exists for the case where someone edited by
hand.

# Fail Closed at the Artifact, Fail Open at the Session

Two enforcement points, opposite defaults, and the asymmetry is deliberate.

A decision naming a checker that cannot be resolved is a **hard error**. If a
missing checker were skipped, "delete the checker" becomes another route around
the gate — which is exactly the pattern from incident two, applied one level up.

The session-stop gate blocks at most twice and then degrades to advisory. A gate
that can make a session unable to terminate gets removed by an exasperated user,
and a removed gate protects nothing. Accepting a hole in exchange for the gate
surviving is the better trade.

> An enforcement mechanism has to survive contact with a bad day. Perfect
> enforcement that gets disabled provides less protection than imperfect
> enforcement that stays on.

# Tools Must Not Misreport Their Own Provenance

The embedder carried a bug found only by running it: when nothing needed
re-encoding, it reported the default model name regardless of which encoder had
actually built the store.

Nobody would call that a serious defect in isolation. In a system whose entire
premise is that a component must not overstate what it did, it is the same class
of failure as the parity agent — a tool asserting something about its own work
that it had not established.

The general rule that came out of it: **provenance carries forward.** When a
process reuses prior output, it reports the provenance of that output, not the
provenance it would have had if it had done the work itself.

# Second-Granular Identifiers Collide

Identifiers are 14-digit second-granular timestamps, chosen so that a note's id
and its creation time are the same fact and can be validated against each other.

The predicted consequence — two notes created in the same second collide — arrived
twice during construction. First between a project hub and its task note written
in one run. Then, after making the generator monotonic within a process, between
two separate installer invocations in the same second.

The fix is that anything creating notes scans existing ids and advances past
collisions. Monotonicity within a process is not enough, because the process is
not the unit of contention.

Worth generalising: a uniqueness scheme that depends on the caller's timing is a
uniqueness scheme that will fail on the fast path, which is exactly where it gets
exercised.

# Only One Memory File Survives Compaction

The plan was to split the protocol — general rules in the always-loaded file,
domain conventions in path-scoped rules — to conserve context.

Checking the documentation changed the design. The project-root protocol file is
re-read from disk and re-injected after compaction. Nested files and path-scoped
rules are not; they reload only the next time a matching file is read.

Since surviving compaction was one of the problems being solved, a protocol rule
placed in a path-scoped file would have been the exact false-safety case being
designed against: present, apparently configured, and silently absent when it
mattered.

> Verify where a rule lives before deciding what to put there. A rule in a file
> that does not reload is worse than no rule, because it produces confidence.

See: [[Verification-Gated Agent Work - Tradeoffs and In Practice]]
