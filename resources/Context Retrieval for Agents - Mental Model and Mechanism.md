---
id: 20260808002457
type: documentation
project: context-ledger
created: 2026-08-08T00:24:57
updated: 2026-08-08T00:24:57
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Retrieval for Agents — Mental Model and Mechanism

> Embeddings find a way in. The graph decides what comes with it.

# Mental Model

Think of the vault as a city and the question as an address. Similarity search
drops you at the nearest intersection to that address — approximately right, and
useless on its own if what you needed was the building around the corner. The link
graph is the street layout: once you know where you landed, it tells you what is
adjacent.

Neither half works alone. Similarity with no structure returns notes that *sound*
like the question, missing the blueprint the matched task derives from because the
blueprint uses different vocabulary. Structure with no similarity has no way to
choose a starting point.

The second idea layered on top: some buildings are landmarks you are shown
regardless of where you were going. Frozen decisions and blueprints load whether
or not the question went near them, because their relevance is a property of the
project rather than of the question.

# How It Works

## Chunking

Each note produces one whole-note chunk plus one chunk per H2 section, split
further at a character limit.

The two levels answer different failure modes. Section chunks make a specific
passage findable inside a long document without the surrounding text diluting its
signal. The whole-note chunk exists because a short note with no headings would
otherwise produce nothing at all.

Every chunk is prefixed with the note title, and section chunks also carry their
heading. This matters more than it looks. Without the prefix, a section titled
"The cap" embeds identically whether it came from a document about rate limiting
or one about hook behaviour — the chunk has lost the thing that made it meaningful.

```
chunk_text = f"{note_title} — {heading}\n\n{section_body}"
```

1. `note_title` restores the document context the section was lifted out of.
2. `heading` distinguishes sections within the same note.
3. `section_body` carries the actual content.

The result is that a chunk embeds as *this passage, from this document*, which is
what you want retrieved.

## Incremental Re-Embedding

A hash of each note's body is stored alongside the vectors. On each run, rows
belonging to unchanged notes are carried forward and only changed notes are
re-encoded.

The reason to care is not compute cost — at personal scale, re-encoding everything
takes seconds. It is that a cheap update can run automatically. An expensive one
becomes a chore you are supposed to remember, and a memory that updates only when
someone remembers to update it is stale exactly when it matters most: right after
the session that changed things.

> Making the update cheap is what lets it be automatic. Automatic is what keeps
> the memory true.

## The Scoring Function

Candidates are the notes reached by semantic match, plus everything within one or
two graph hops of them. Each is scored:

```
score = w_cosine  * cosine_similarity
      + w_hop     * 1 / (1 + hop_distance)
      + w_recency * 0.5 ** (age_days / half_life)
      + w_project * (1 if same project as the session else 0)
      + w_hub     * (1 if type is project or index else 0)
```

1. **cosine** — how closely the note's best-matching chunk resembles the question.
   The entry point. Notes reached only by graph expansion score zero here.
2. **hop** — inverse distance in the link graph. A direct match scores 1.0, one
   hop 0.5, two hops 0.33. This is what pulls in the blueprint a matched task
   derives from, which similarity alone would miss.
3. **recency** — exponential decay on last-updated. Mild by design; old decisions
   are frequently the binding ones, so this should never dominate.
4. **project** — notes belonging to the active project outrank equally similar
   notes from elsewhere. Cheap, effective, and the main defence against a vault
   with several projects bleeding into each other.
5. **hub** — project hubs and index notes surface more readily, because they
   orient. Also the term most likely to be over-weighted; a hub that outranks the
   actual answer is a worse result, not a friendlier one.

The weights are the tuning surface. They live in configuration rather than code,
which is what makes ranking behaviour adjustable without a code change — and,
more importantly, what makes a change to ranking behaviour *visible* as a
configuration diff.

## The Unconditional Set

Before any scoring, the bundle includes the project hub, every frozen artifact for
the project, and the task note.

This is the part most likely to look like a hack and is the most defensible thing
in the design. The argument is not about recall. It is that relevance is the wrong
question to ask about a constraint:

> A decision that governs the work binds whether or not the current question
> resembles it. If a constraint can be missed by a similarity score, eventually
> one will be — and the session that missed it will look entirely normal.

Ranked retrieval sits on top of that floor. The manifest labels which notes came
from which mechanism, so the distinction stays visible rather than becoming folk
knowledge.

## The Manifest

Every assembled context carries a table stating what was included, why, at what
similarity, how many candidates ranked below the cut and what the top few of those
were, the weights in force, and which embedding backend produced the numbers.

```
| note              | type       | why                                   | score  |
|-------------------|------------|---------------------------------------|--------|
| hub-engine        | project    | project hub — loaded unconditionally   | —      |
| dec-fixtures      | decision   | frozen decision — loaded unconditionally| —     |
| plan-q3           | plan       | retrieved (score 1.2486, 0 hop)        | 0.1543 |

Excluded by type: log. Ranked but not included: 4.
Next below the cut: ref-tax (0.67), tasks-engine (0.55).
Weights: cosine=1.0, hop=0.5, recency=0.2, project=0.4, hub=0.3.
```

1. The **why** column separates rule-based inclusion from ranked inclusion.
2. **Ranked but not included** is the part people forget to build. It is how you
   distinguish "the vault does not contain this" from "the vault contains it and
   the ranker buried it" — two problems with completely different fixes.
3. **Backend** travels with the scores because a similarity number is meaningless
   without knowing what produced it.

Without a manifest, an assembled context is an assertion about what the model saw.
With one, it is a record. Given that the entire point is repeatability, being able
to compare two retrievals for the same question is not a nicety.

See: [[Context Retrieval for Agents - The Details That Matter]]
