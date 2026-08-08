---
id: 20260808002448
type: documentation
project: context-ledger
created: 2026-08-08T00:24:48
updated: 2026-08-08T00:24:48
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Known Issues and Limitations

Honest and specific. Read this before trusting the system further than it has
earned.

## Guarantees that are real

| Property | Mechanism |
|----------|-----------|
| `verified` cannot be written by a model | No CLI path exposes it; `tally` is the only writer |
| A claim requires an artifact that exists and is non-empty | `claim` refuses otherwise |
| Retreating from a completion claim leaves a record | Reason required; ledger is append-only |
| Overclaiming beyond artifact support is caught at L0–L2 | `tally` recomputes from `covered` |
| The protocol survives compaction | Root `CLAUDE.md` re-injection plus `SessionStart` on `source: compact` |
| A frozen constraint cannot be dropped by a relevance score | Unconditional inclusion in priming and bundles |

| A decision cannot claim the user's authority with words they did not say | `quote` matched against user turns only; `not_found` blocks |
| An inference cannot retire a user instruction | Blocked when a `derived` note supersedes a `user` one |
| Superseded decisions stop binding | Live status derived from explicit edges on every read |
| Contradictory live decisions are surfaced, never resolved | Blocking conflict on a shared `topic` |

## Guarantees that are not

**L3 and L4 are not machine-verified.** The tally confirms a log exists, names the
criterion, and executed the module. Whether the assertion inside was meaningful is
not checked and cannot be. Those levels route to human approval, which is a
mitigation rather than a solution.

**Redundancy prevention is advisory.** The Write hook lists existing notes in the
folder; nothing requires Claude to read the list or act on it.

**Architectural precedent is advisory.** CLAUDE.md section 7 requires finding and
citing precedent before choosing an approach. There is no mechanical check that
this happened.

**Not editing a task description to match the outcome is advisory.** Nothing
detects retrofitting a spec to a result.

**Provenance establishes authorship, not interpretation.** A quote can be verified
as words you said while the note around it misrepresents what you meant.

**Topic assignment is manual.** A mis-assigned `topic` silently disables conflict
detection for that pair. An embedding-similarity backstop exists but is advisory
and never infers an edge.

**Quote verification degrades off-machine.** Transcripts are machine-local and not
versioned, so a cloned vault reports `unverifiable` rather than confirming.

**`CLAUDE.md` is context, not configuration.** Only hook behaviour and CLI
refusals are mechanical. Everything else shapes behaviour without guaranteeing it.

## Known holes

**The Stop hook's two-block cap.** After two blocks the third stop proceeds
regardless of state. This is a deliberate trade — a gate that can trap a session
gets deleted — but it is a hole, and a determined agent could reach it by stopping
twice.

**Second-granular ids.** Two notes created in the same second collide. The
installer and the note-writing path scan existing ids first, but any other code
creating notes must do the same. This bit twice during development.

**`updated` is not last-modified.** It means "last touched by a tool or by
Claude". Edits made directly in Obsidian do not move it, so recency scoring
under-weights notes you edit by hand.

**No concurrency control.** The ledger append is not locked. Two simultaneous
writers on a shared vault can interleave.

**Memory does not cross project boundaries** in standalone mode. Usually correct;
a genuine cross-cutting rule has to be duplicated or the vault linked.

## Unverified

**The `fastembed` encode path has never executed here.** The model download is
blocked by the development proxy. All surrounding plumbing was verified with a
stub encoder. In this system's own terms: L2 on the pipeline, L0 on the backend.

**Retrieval quality.** The weights remain starting values. A measuring tool now
exists — `brain.py eval` — but ships with no cases, by design (ADR-015), so
nothing is measured until real misses accumulate. This is stated rather than
hidden: an unmeasured ranker you know is unmeasured is safer than one validated
against cases someone invented to pass.

**Scale.** Everything was verified on vaults under ten notes. Behaviour at
hundreds of notes and thousands of ledger entries is unknown. Brute-force cosine
should hold to roughly 10,000 chunks by calculation, but that is a calculation,
not a measurement.

**Windows.** The protocol avoids shell-specific calls and the code uses `pathlib`
throughout, but nothing has been run on Windows.

## Technical debt

`cmd_check` is long and does several passes over the note set. It works and is
well covered by fixture testing, but adding a check means adding to a function
that is already doing too much.

`render_project` locates the status line by scanning forward a fixed number of
lines from the task item. A task item with unusually many fields could defeat it.

The bundle character budget truncates mid-note rather than dropping whole notes,
so a truncated bundle can present a partial note without the manifest saying which
one was cut.

There is no automated test suite. Verification was by execution against fixtures,
documented in [[Context Ledger - Verification Strategy]], and is not repeatable by
running a command.

## Things that look like bugs but are not

Priming refusing to guess the project. `claim` refusing an empty artifact. `tally`
refusing to promote a hand-edited `claimed` status. `check` failing closed on a
decision whose checker is missing. Each is a designed refusal, and each has a
decision record explaining why.
