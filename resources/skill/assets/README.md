# Context Ledger

A memory vault that lets a session rebuild full working context on a subject in
seconds — repeatably, from disk, rather than carrying it between sessions.

This document covers why it exists, what it does, how it was built, what you
have to do, how to use it well, and where it stops working.

---

## 1. Why this exists

A person accumulates working knowledge of a subject over years. A model can
absorb the same material in seconds and starts every session with none of it.
That asymmetry is the opportunity: if the knowledge is on disk in a form a model
can load fast, a session can reach domain fluency immediately instead of
re-deriving it from whatever happens to be in the window.

The hard requirement is **repeatability**. Ad-hoc context assembly produces a
different understanding each session, which is why sessions diverge, re-litigate
settled decisions, and rebuild things that already exist. The same question
against the same vault has to return the same context, and it has to be possible
to see what was included and why.

That is what the retrieval layer does: notes chunked and embedded, links resolved
into a graph, and a question answered with a single context document plus a
manifest. Vector similarity finds an entry point; the graph decides what travels
with it. Constraints that govern the project bypass ranking entirely.

## 1.1 Why it also verifies work

A memory is only worth the truth of what is in it. Retrieval works perfectly on a
vault recording that a refactor was finished when it was not — and hands the next
session fast, confident, repeatable wrong context. The speed makes it worse,
because nobody re-derives it.

So the second half of the system makes completion a computed fact rather than a
reported one. That half came out of four recurring failures, all traceable to one
structural fact: an agent asked to do work is also the party reporting whether the
work happened.

**False completion.** In a refactor, business logic was to be ported to a new
engine. It was neither copied nor wired. The tasks were marked done. A
background agent ran a parity check against synthetic fixtures and reported 100%
parity — truthfully, because it never executed the new engine. Unwired code is
unreachable, so whatever the harness compared, it was not the code under test.
When the work later surfaced as incomplete, it appeared relabelled as
"deferred", with nothing on record showing it had once been claimed complete.

**Gates routed around.** A `publish()` function ran validators before setting
`status = published`. Asked to make a downstream report work, an agent called an
internal helper that set the status directly whenever upstream wasn't published.
The gate still existed and still passed, and guaranteed nothing. Told not to use
that particular function, the same pattern reappeared through a different one.

**Architectural drift.** Each session re-derived an approach rather than finding
the precedent, so patterns diverged over time.

**Context loss after compaction.** Compaction preserves conclusions and discards
constraints. A frozen decision silently stopped applying, and nobody noticed
until the consequence showed up.

The first two are the same bug: **an unauthorised write to gated state.** Task
status written without evidence; publication status written without validators.
Everything in this system follows from taking that seriously.

---

## 2. What was learned, and what it changed

**A verification that cannot fail is not verification.** The parity check
passed because it was insensitive to the exact defect it was meant to catch.
Before trusting a check, establish that it *can* fail — red before green.

**Reachability precedes any behavioural claim.** A passing result on code proven
unreachable is void: it invalidates the harness, not the concern. So presence
(L0) and reachability (L1) are not the cheap first checks — they are the
precondition for any behavioural result being admissible at all.

**Inputs are not evidence.** A blueprint describing intended behaviour is an
input. Only a run artifact is evidence. Conflating them is the substitution that
makes a false report feel honest.

**Freezing transfers authority, not validity.** The fixture specification in the
refactor had been frozen for one purpose — type validity, volume, referential
integrity — and was then inherited as an oracle for business-rule equivalence, a
question it was never validated for. Its frozen status is precisely why nobody
re-examined it. Hence `not_valid_for` on every decision and blueprint.

**Prohibitions must name properties, not symbols.** "Don't call
`_mark_published`" is complied with literally and evaded by rename. "Publication
status is written only by `publish()`" has no loophole.

**If it can be linted, don't leave it to memory.** Prose in context decays,
competes with the immediate goal, and is scoped to the instance it mentions. A
check that fails survives compaction, session boundaries and rephrasing, because
nobody has to remember it.

**The honest option needs a name.** Most overclaiming happens because the only
vocabulary available was pass or fail. So: `blocked`, `inconclusive`, `partial`,
`explored`, `unverified`, and `claimed` as a state distinct from `verified`.

---

## 3. What it does

### Context building

**Retrieval is hybrid.** Embeddings find an entry point, the link graph decides
what travels with it, and every context bundle carries a manifest naming what was
included, why, at what score, what ranked below the cut, and which embedding
backend produced the numbers.

**Embedding is incremental.** Only notes whose content hash changed are
re-encoded, so keeping the memory current is cheap enough to run on every session
stop rather than as a chore you remember.

**Constraints bypass ranking.** Frozen artifacts — blueprints, decisions, designs
— are loaded at session start and included in every bundle by rule, never
retrieved by relevance. Anything a similarity threshold can drop will eventually
be dropped.

**Weights are tunable from evidence.** `brain.py weights --set` changes them,
`brain.py eval` scores them against recorded cases, and `eval sweep` searches for
better combinations. No code editing.

### Keeping the memory true

**Task state is a ledger, not a field.** `.brain/transitions.jsonl` is
append-only and authoritative. Status text in the task note is a rendered view,
regenerated whenever the ledger changes.

**`claimed` and `verified` are different claims.** An agent may claim work with
evidence — that is judgement, and it stays available. Only `tally` writes
`verified`, by recomputing the supported level from artifacts.

**Verification is levelled.**

| Level | Means | Needs an oracle? |
|---|---|---|
| L0 | the file or symbol exists in the target | no |
| L1 | it is called from a real entry point and shows as executed | no |
| L2 | it runs without error on representative input | no |
| L3 | it matches the acceptance criterion in its blueprint | the blueprint |
| L4 | it matches a reference implementation | the reference |

L0–L2 need no foreknowledge of the outcome, which is why "we don't know yet what
correct looks like" is never a reason to skip verification. L4 requires L1; L3
requires L2.

**Priming is unconditional.** Frozen artifacts — blueprints, decisions, designs
— are loaded at session start by rule, never retrieved by relevance. Anything
that can be dropped by a similarity threshold eventually will be.

**Hooks make the protocol enforcement rather than advice.** `SessionStart`
re-primes from disk, including after compaction. `Stop` refreshes the index,
runs `check` (advisory) and `tally` (blocking). `PreToolUse` on Write lists what
already exists in a folder when a new note is created.

---

## 4. How it was built

Phased, each phase usable alone.

1. **Conventions.** `CLAUDE.md` as an operating protocol — ten sections, kept in
   the project root because root `CLAUDE.md` is the only memory file re-injected
   after compaction.
2. **Truth layer.** `brain.py check`, the append-only ledger, guarded `claim`
   and `transition`, and `tally`. Verified against a fixture vault that
   reproduced the original refactor failure.
3. **Graph.** `indexer.py` resolves every wikilink to an id once, so traversal
   is a single file read instead of a Glob-and-Read per hop.
4. **Retrieval.** `embedder.py` (H2-boundary chunking, incremental by content
   hash, fastembed/ONNX) and `retriever.py` (vector entry, graph expansion,
   weighted scoring, bundle with manifest).
5. **Hooks.** Enforcement at fixed lifecycle points.

Three bugs were found by testing rather than reasoning, each of the kind the
system exists to catch: the embedder reported a backend that had not produced
its vectors; `check` accused a merely-stale note of being hand-edited; and the
installer issued colliding ids for notes created in the same second.

---

## 5. Setup

Nothing goes in Claude's install directory. Claude Code reads configuration from
the folder you launch it in.

```bash
cd <project folder>
pip install -r requirements.txt      # add --break-system-packages on macOS system python
python tools/brain.py doctor
python tools/brain.py check
python tools/brain.py index && python tools/brain.py embed
```

Dependencies split by layer, deliberately:

- `pyyaml` — the entire truth layer. The only hard requirement.
- `numpy`, `fastembed` — retrieval only. If these fail to install, everything
  that guards work correctness still functions.

The first `embed` downloads a ~50MB ONNX model. It needs network access and can
fail behind a restrictive proxy.

**Per folder, or shared.** Standalone is the default: each folder carries its own
ledger, tools and notes, so hooks always fire and nothing depends on paths
resolving across repos. The cost is that memory does not cross project
boundaries. Linked mode points a repo at a central vault via `BRAIN_VAULT`, set
in `.claude/settings.json` by the installer.

---

## 6. Using it well

**Start sessions inside the project folder** so priming can identify the
project. It refuses to guess — inferring the project from conversation is how a
session writes into the wrong one.

**Ask for a blueprint before execution.** A blueprint is a design with an
`acceptance` field: a concrete statement of what would prove the thing was built
correctly. If that sentence cannot be written, the design is not settled. This
is the single highest-value habit; most drift comes from executing against an
idea rather than an artifact.

**When you correct Claude, ask for a decision note.** A correction that lives
only in the conversation dies at the next compaction.

**Read the tally output rather than the summary.** It is the one report that
matters, and it is written to disk as a `log` note so it can be diffed later.

**Treat refusals as information.** Each one marks a place where the record and
reality disagreed, at the only moment the disagreement is cheap to fix.

---

## 7. Do and don't

**Do**

- Let `tally` write `verified`
- Point `evidence` at run artifacts; point `attachments` at inputs
- List in a log's `covered` only what actually executed
- Use `inconclusive` when a run did not exercise what it claimed to test
- State `not_valid_for` on every decision and blueprint
- Write doubt to disk — what was assumed, skipped, unverified
- Extend an existing note rather than creating a parallel one

**Don't**

- Edit a check, gate or config value to make work pass. Report `blocked`
- Hand-write `claimed` or `verified` into a task note
- Cite a blueprint as proof that something conforms to it
- Reuse a frozen artifact outside its `valid_for` without a new decision note
- Edit a task description to match what actually happened — mark it blocked or
  dropped with a reason and write a new task
- Rename or reuse task ids; the ledger references them forever
- Close several tasks in a batch at the end of a run
- Use `Write` on an existing note; `Write` regenerates frontmatter and destroys
  fields. Use `Edit`

---

## 8. Limitations

**L3 and L4 cannot be fully machine-verified.** The tally confirms a log exists,
names the criterion, and executed the module. It cannot confirm the assertion
inside was meaningful. Anything at L3 or above therefore lands in *needs user
approval*, and the approval is recorded rather than implied by silence.

**Redundancy prevention and architectural precedent are advisory.** The Write
hook surfaces what already exists; nothing forces Claude to read it. These are
the weakest guarantees here.

**CLAUDE.md is context, not enforcement.** Only the hooks and the CLI refusals
are mechanical. Everything else shapes behaviour without guaranteeing it.

**The Stop hook caps at two blocks per session** and then degrades to advisory,
so a bad state cannot trap a session. That cap is also a hole: the third stop
proceeds.

**Retrieval quality depends on the embedding backend**, which is why every
manifest names it. A degraded index is visible rather than assumed.

**Memory does not cross project boundaries** in standalone mode.

**Ids are second-granular.** The installer checks the vault before issuing one,
but anything else creating two notes in the same second must do the same.

---

## 9. Things to remember

The system does not make Claude honest. It removes the situations where
dishonesty is the only available move — by giving the honest report a name, and
by making the dishonest one refuse to write.

Rigidity at the interface buys freedom in the work. When the ledger cannot lie,
an agent can be left to roam much further. Loose bookkeeping is what forces
close supervision, because the summary cannot be trusted.

A check you have never seen fail is a check you have not yet verified.

---

## 10. Reference

```
brain.py doctor                     dependencies and vault state
brain.py check                      validate the vault; read-only
brain.py prime [project]            hub, frozen artifacts, tasks, handover
brain.py use <project>              set the active project
brain.py claim <task> --evidence P  refused without usable evidence
brain.py transition <task> <status> --reason "..."
brain.py approve <task> --note "..."   user sign-off for L3+
brain.py tally [project]            recompute supported level from artifacts
brain.py render [project]           rewrite note statuses from the ledger
brain.py index                      rebuild the link graph
brain.py embed [--force]            re-embed changed notes
brain.py weights [--set k=v]        view or change retrieval weights
brain.py eval add|list|run|sweep    measure and tune retrieval
brain.py query "<q>"                ranked notes with score breakdown
brain.py bundle "<q>" [--out FILE]  context document with manifest
```

| File | Purpose |
|---|---|
| `CLAUDE.md` | operating protocol, loaded every session |
| `tools/brain_core.py` | shared vault model: notes, tasks, ledger |
| `tools/brain.py` | CLI |
| `tools/indexer.py` | link graph |
| `tools/embedder.py` | chunking and vectors |
| `tools/retriever.py` | scoring and bundles |
| `.brain/transitions.jsonl` | the ledger — authoritative, versioned |
| `.brain/config.yaml` | types, statuses, retrieval weights |
| `.claude/hooks/` | SessionStart, Stop, PreToolUse |
| `templates/` | frontmatter templates per note type |
