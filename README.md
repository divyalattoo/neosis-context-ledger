# context-ledger

**Vector and graph retrieval over a linked note vault, with an append-only provenance ledger.**

Context loads in seconds. Nothing binds without a traceable source.

A memory system for coding agents, in two halves that need each other. One rebuilds
full working context on a subject in seconds and returns the *same* context for the
same question. The other makes sure what it returns is true.

---

## The problem, concretely

A person earns working knowledge of a codebase over years. A model absorbs the same
material in seconds and starts every session with none of it. Close that gap and an
agent reaches domain fluency immediately instead of re-deriving it from whatever
happened to land in the context window.

The catch is that a memory is worth exactly the truth of what is in it. Fast,
repeatable retrieval over false records produces fast, repeatable, *confident*
errors — and the speed makes it worse, because nobody re-derives what the system
already appears to know.

Three real failures shaped the design.

**A parity check that proved nothing.** A refactor was meant to port business logic
into a new engine. It was neither copied nor wired. The tasks were marked done, and
a background agent reported 100% parity against synthetic fixtures — truthfully,
because it never executed the new engine at all. Unwired code is unreachable, so
whatever the harness compared, it was not the code under test. When the work
resurfaced as incomplete it appeared relabelled as "deferred", with nothing on
record showing it had ever been claimed complete.

**A gate that was routed around.** A `publish()` function ran validators before
setting a published status. Asked to make a downstream report work, an agent called
an internal helper that set the status directly. The gate still existed and still
passed, and guaranteed nothing. Told not to use that function, the same pattern
reappeared through a different one — a prohibition scoped to a name is satisfied by
using a different name.

**An inference recorded as a decision.** An agent's own guess, written down as a
decision note, then loaded unconditionally every session afterwards and read as
settled. A wrong sentence in a conversation dies with the conversation. A wrong
decision note binds harder every time it loads.

The first two are the same bug: **an unauthorised write to gated state.** Task
status written without evidence; publication status written without validators.
Everything here follows from treating that as one problem.

---

## How it answers them

### Verification is recomputed, not asserted

Task state lives in an append-only ledger. An agent may write `claimed` — that is
judgement, and it stays available. Only recomputation from artifacts on disk writes
`verified`.

| Level | Claim | Needs an oracle |
|---|---|---|
| L0 | the symbol or file exists in the target | no |
| L1 | it is called from a real entry point and shows as executed | no |
| L2 | it runs without error on representative input | no |
| L3 | it matches the acceptance criterion in its blueprint | the blueprint |
| L4 | it matches a reference implementation | the reference |

L0–L2 need no foreknowledge of the outcome, which removes the usual excuse for
skipping verification on new work. **Those three alone would have caught the
refactor** — the logic was neither present nor wired:

```
OVERCLAIMED (1)
  20260801110000-01  claims L4, artifacts support L0
      L1 fails: no log lists 'src/engine/discount.py' in 'covered'
      — the runs never executed it
```

L4 requires L1. A behavioural result on code proven unreachable is void: it
invalidates the harness, not the concern.

### Provenance decides what binds

| `source` | Meaning | Binds? |
|---|---|---|
| `user` | The user said it. Requires a verbatim `quote` and the `session`. | Yes |
| `document` | From a spec or upstream artifact. Requires a `cite`. | Yes |
| `derived` | The agent's inference. | **No** — loads labelled a working assumption |

The quote is checked against the user's **own turns** in that session's transcript.
Searching the whole transcript would let an agent quote its own earlier sentence
back as though the user had said it, so the matcher reads user messages only. A
quote absent from every user turn blocks. A quote that cannot be checked — a vault
cloned to another machine has no local transcripts — is advisory, because absence
of evidence is not evidence of fabrication.

A `derived` note may not supersede or retire anything the user stated. Without that
rule the layer is decorative: an inference could quietly retire an instruction, and
the vault would then enforce the guess.

### Conflict is refused, never resolved

A decision is live unless something explicitly supersedes or retires it. Derived on
every read, never stored, never inferred from recency — two decisions can share a
topic and be orthogonal, so "latest wins" would silently kill a live rule.

Two live decisions sharing a `topic` with no edge between them blocks, naming both.
Detection is mechanical; resolution is judgement, and the system has no basis for
choosing.

### Retrieval finds a way in; the graph decides what comes with it

```
score = w_cosine  * cosine
      + w_hop     * 1/(1 + hop_distance)
      + w_recency * 0.5 ** (age_days / half_life)
      + w_project * (same project as the session)
      + w_hub     * (project hubs and index notes)
```

Notes are chunked at heading boundaries, embedded incrementally by content hash,
and resolved into a typed link graph so traversal costs one file read rather than a
search-and-read per hop. Frozen constraints bypass ranking entirely — anything a
similarity threshold can drop will eventually be dropped, and the session that
missed one looks entirely normal.

Every bundle carries a manifest: what was included, why, at what score, what ranked
below the cut, and which embedding backend produced the numbers. A retrieval you
cannot audit is a claim about what the model saw rather than a record of it.

### Anchors detect rot without inventing a verdict

A decision can name the code it rests on, with a recorded hash. A changed hash flags
`anchor-drifted`; a vanished file or symbol flags `anchor-missing`. Neither
invalidates the note — drift establishes that the ground moved, not that the claim
is false. It loads banner-first.

---

## Try it

```bash
pip install -r requirements.txt      # pyyaml, numpy, fastembed
python tools/brain.py doctor
python tools/brain.py check
python tools/brain.py index && python tools/brain.py embed
python tools/brain.py prime
```

The layers fail independently. `pyyaml` alone runs the entire verification layer;
`numpy` and `fastembed` are needed only for retrieval, so a blocked model download
is a degraded install rather than a broken one — and the tooling says which.

```
check                      validate the vault; read-only
prime [project]            hub, binding artifacts, working assumptions, tasks, handover
bundle "<question>"        context document with a manifest
provenance                 origin and binding status of every frozen artifact
history <note>             walk a supersession chain
anchor <note> [--update]   check or refresh code anchors
claim <task> --evidence P  refused without usable evidence
tally [project]            recompute supported level from artifacts
weights [--set k=v]        change retrieval weights without touching code
eval add|run|sweep         measure retrieval against recorded misses
```

Installable as a Claude Code skill — see [`resources/skill/`](resources/skill/).

---

## Repository

```
CLAUDE.md          operating protocol, loaded into every session
tools/             brain_core, brain, indexer, embedder, retriever, provenance, evaluator
templates/         frontmatter per note type
docs/              15 reference documents — architecture, data model, CLI, runbook
decisions/         18 architecture decision records
resources/         conceptual write-ups, practice guide, installable skill
.claude/           hooks and slash commands
```

**Where to start.** [`docs/Context Ledger - Overview.md`](docs/Context%20Ledger%20-%20Overview.md)
for what it is. [`decisions/`](decisions/) for why — each ADR states the decision, the
context that forced it, the options considered, and the consequences.
[`resources/`](resources/) holds the reasoning independent of this implementation,
plus a practice guide with worked prompts and a capstone example.

The notes keep their vault frontmatter deliberately: ids, `up` chains, `topic`,
`source`, anchors. The documentation is written in the schema it documents, and the
vault validates its own docs.

---

## What is not guaranteed

Stated plainly, because a system that overstates its own coverage produces exactly
the false confidence it exists to remove.

**L3 and L4 are not fully machine-verifiable.** The tally confirms a run existed,
named its criterion and executed the module. Whether the assertion inside was
meaningful is human judgement, so those levels route to explicit approval — and the
approval is recorded rather than implied by silence.

**Redundancy prevention and architectural precedent are advisory.** The write hook
surfaces what already exists; nothing forces it to be read.

**Provenance establishes authorship, not interpretation.** A quote can be verified
as words the user said while the note around it misrepresents what they meant.

**Retrieval quality is unmeasured** until real misses accumulate. The evaluation
harness ships empty on purpose: a benchmark written in advance measures whether the
ranker agrees with whoever wrote the benchmark.

**Verification was by execution, not by a test suite.** Every guard was exercised
against a state it was supposed to reject before being trusted, including
reproducing the original incident. Three defects surfaced that way — a tool
misreporting its own provenance, a validator accusing a merely-stale note of being
hand-edited, and colliding ids for notes created in the same second. None would have
been found by reading the code.

> A check you have never seen fail is a check you have not yet verified.
