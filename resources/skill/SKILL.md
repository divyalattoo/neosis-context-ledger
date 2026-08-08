---
name: context-ledger
description: Installs and operates Context Ledger — a memory vault for Claude Code that rebuilds full working context on a subject in seconds, repeatably, using vector embeddings over a linked note graph. Use this skill whenever the user wants to set up Context Ledger, add project memory or a knowledge vault to a folder or repo, wants Claude to retain context across sessions, wants faster or more consistent context building, or asks about brain.py, context bundles, retrieval tuning, priming, task ledgers, or verification levels (L0-L4). Also use it when the user says Claude keeps forgetting decisions between sessions, rebuilds things that already exist, loses context after compaction, drifts from established patterns, or reports work as done that was not done — Context Ledger is built for exactly those.
---

# Context Ledger

A memory vault that lets a session reconstruct everything it needs to know about
a subject in seconds — repeatably, from disk, without carrying it in context.

## What this is for

A person builds working knowledge of a subject over years. A model can absorb the
same material in seconds, but starts every session with none of it. Context Ledger closes
that gap: notes are chunked and embedded, links are resolved into a graph, and a
question returns a single context document assembled from both.

The value is not that retrieval is possible — it is that it is **repeatable**. The
same question against the same vault returns the same context, with a manifest
saying what was included and why. Sessions stop diverging because they stop
re-deriving their understanding from whatever happened to be in the window.

Two things make that work:

**Vector entry, graph expansion.** Embeddings find a way in; the link graph
decides what travels with it. A note two hops from a semantic match is usually
still relevant, and similarity alone would miss it.

**Constraints bypass ranking.** The project hub, every frozen decision and
blueprint, and the task note load unconditionally — never subject to a relevance
score. A decision that governs the work binds whether or not the current question
resembles it.

## Why it also verifies work

A memory vault is only worth as much as the truth of what is in it. Retrieval
does its job perfectly on a vault recording that a refactor was completed when it
was not — and hands the next session fast, confident, repeatable wrong context.
Speed makes that worse, because nobody re-derives it.

So the same system makes completion a computed fact rather than a reported one:
task state lives in an append-only ledger, evidence must be an artifact that
exists, and `verified` is written by recomputation from those artifacts rather
than by an agent asserting it. This is not a second product. It is what makes the
memory safe to build context from at speed.

It also addresses drift and duplication as a side effect: frozen decisions load
every session, and creating a note surfaces what already exists.

## Installing

Ask the user these before running anything. Their answers change what gets
installed, and guessing wrong means an install they have to unpick.

1. **Which folder?** A knowledge vault, or a code repo they work in with Claude Code.
2. **Standalone or linked?**
   - *Standalone* — the folder gets its own `.brain` ledger, tools and notes.
     Self-contained, hooks always fire, nothing depends on paths resolving
     across repos. Right default.
   - *Linked* — the folder points at a central vault via `BRAIN_VAULT`, so
     several repos share one ledger and one set of frozen artifacts. Choose this
     when knowledge genuinely spans repos.
3. **Project key** — short, lowercase, hyphenated (`gujarat-dsvt`). Every note
   carries it, and it is awkward to change later.
4. **Hooks on?** Hooks are what make the protocol enforcement rather than
   advice. Off is reasonable only if they want to watch it work first.
5. **PARA folders?** Yes for a knowledge vault; usually no for a code repo,
   where notes live under `10-Projects/<key>/` alone.

Then run:

```bash
python scripts/install.py --target <DIR> --project <KEY> --name "<Name>" \
  [--mode standalone|linked] [--vault <PATH>] [--no-hooks] [--para]
```

The installer never overwrites an existing file unless `--force` is passed, and
it merges into an existing `.claude/settings.json` rather than replacing it.
Report its output verbatim — it lists what it wrote and what it left alone.

## Dependencies — resolve these before declaring the install done

Copying files is not a working install. Verify it:

```bash
python tools/brain.py doctor
```

`doctor` reports the Python version, which packages are present, and what the
vault knows. Read its output rather than assuming.

If packages are missing, try installing them yourself:

```bash
pip install -r requirements.txt
```

**If that fails, stop and hand it to the user.** Common causes are an
externally-managed environment (macOS and Debian system Python), a permissions
error, or no network. Do not work around it by vendoring code, skipping the
retrieval layer silently, or reporting the install as complete.

Instead, tell the user exactly what to run — including the flag their error
message calls for, for example:

```bash
pip install -r requirements.txt --break-system-packages
# or, preferred:
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

Then **wait for them to confirm** before continuing. When they do, re-run
`doctor` and show the result. An install reported as finished while `doctor`
still shows a missing package is exactly the kind of false completion this
system exists to prevent — do not model the behaviour you are installing a guard
against.

One nuance worth telling the user rather than hiding: the layers fail
independently. `pyyaml` alone runs `check`, `claim`, `transition`, `tally`,
`prime` and `index` — the whole truth layer. `numpy` and `fastembed` are needed
only for `embed`, `query` and `bundle`. If the model download is blocked by a
proxy, the verification machinery is still fully functional, and it is better to
say so than to imply the install failed altogether.

Finally: `python tools/brain.py check`, then `index` and `embed`. The first
`embed` downloads a ~50MB ONNX model.

## Operating it

Read `references/usage.md` for the daily workflow, and
`references/concepts.md` for what each note type means and why the schema is
shaped the way it is. Read the concepts file before answering any question about
why a check refused something — the refusals are deliberate, and explaining them
as bugs teaches the user to disable them.

The commands:

```
brain.py check                      validate the vault; read-only
brain.py prime [project]            load hub, frozen artifacts, tasks, handover
brain.py claim <task> --evidence P  claim a task; refused without usable evidence
brain.py transition <task> <status> --reason "..."
brain.py approve <task> --note "..."  record user sign-off for L3+ work
brain.py tally [project]            recompute supported level from artifacts
brain.py index                      rebuild the link graph
brain.py embed                      re-embed changed notes only
brain.py bundle "<question>"        context document with a manifest
brain.py use <project>              set the active project
brain.py weights [--set k=v]        view or change retrieval weights
brain.py eval add "<q>" --expect N  record a bundle that missed
brain.py eval run | sweep [--apply] score the weights, or search for better
brain.py provenance                 origin and binding status of frozen artifacts
brain.py history <note>             walk a supersession chain
brain.py anchor <note> [--update]   check or refresh code anchors
```

## Provenance — the rule that matters most

Never write your own inference as a `decision` without `source: derived`. A
derived note loads labelled a working assumption and never binds, which is
correct — an inference recorded as settled binds harder every session, because
frozen artifacts read as settled.

`source: user` requires the user's verbatim words and the session they came from.
The quote is checked against the user's own turns in that transcript, so quoting
yourself back as the user fails. If you believe a rule should change but the user
has not said so, write it derived and ask them to state it. A derived note cannot
supersede anything the user said.

## Tuning retrieval

The scoring weights are the one part of this system that has not been verified
against anything. They are plausible starting values.

Tune them from evidence, not impression. When a bundle misses something it should
have surfaced, record the case:

```bash
brain.py eval add "why did we reject the shared cache" --expect dec-caching
```

Then `brain.py eval run` scores the current weights against recorded cases, and
`brain.py eval sweep` searches combinations and reports what scores best.
`--apply` writes the winner to config.

Do not seed the case set with invented questions. A set written in advance
measures whether the ranker matches whoever wrote it — which is the
fixture-scope failure this vault exists to document. Let it grow from real
misses.

Weights are changed with `brain.py weights --set`, never by editing scoring code.

## Working inside a vault that has this installed

The vault's own `CLAUDE.md` is the operating protocol and takes precedence over
anything here. A few things are worth stating anyway, because they are the ones
most often rationalised away:

**A refusal is information, not an obstacle.** `claim` refuses without evidence
that exists and is non-empty. `transition` refuses to write `verified`. `tally`
refuses to promote a task whose artifacts do not support its target level. When
one of these refuses, the answer is to produce the missing artifact or to
transition the task to `blocked` with a reason — never to edit the check, widen
a config value, or write the status by hand.

**Reachability precedes any behavioural claim.** A passing test on code that
nothing calls is not weak evidence, it is void: it invalidates the harness
rather than the concern. Establish that the target is present (L0) and actually
executed (L1) before reporting that it works.

**Inputs are not evidence.** A blueprint that says how something should behave
is an input. Only a run artifact is evidence. Citing the spec as proof of
conformance is the substitution that makes false reports feel honest.

**Frozen does not mean universally applicable.** Every `decision` and
`blueprint` carries `not_valid_for`. Read it before using one as a basis or an
oracle. Reusing an artifact outside its stated scope needs a new decision note,
not a judgement call in the moment.

**Say what you did not establish.** `blocked`, `inconclusive`, `partial`,
`explored` and `unverified` are all available and all preferred to rounding up.
Most overclaiming happens because the honest option had no name.

## Files

```
scripts/install.py       installer; idempotent, merges settings
assets/                  the payload: tools, templates, CLAUDE.md, hooks
references/usage.md      daily workflow, worked example, troubleshooting
references/concepts.md   note types, verification levels, why the schema is this shape
```

## Version

**v3** — provenance: `source: user|document|derived` decides what binds, with
verbatim quotes checked against the user's own turns in the session transcript.
Explicit supersession with `topic`, `retires` and `reinstates`; two live decisions
on one topic is refused, never resolved. Anchors detect code rot without
invalidating. Priming splits binding from working assumptions. New commands:
`provenance`, `history`, `anchor`.

**v2** — retrieval reframed as the primary purpose; `weights` and `eval` commands
for tuning without code changes; `embed` runs in the Stop hook so the memory does
not go stale; setup, habits and dos-and-don'ts consolidated into
`references/usage.md`, which the installer also places in the vault so there is
one text rather than two that drift.

**v1** — protocol, ledger, tally, graph, retrieval, hooks, installer.
