---
description: Retrieve a context bundle from the vault for a question
---

```
!python tools/brain.py bundle "$ARGUMENTS"
```

The bundle is a single document containing the notes selected for this question,
their link relationships, and a manifest of what was included and why.

Read the manifest first. It tells you:

- which notes were loaded unconditionally (project hub, frozen artifacts, tasks)
- which were retrieved, at what similarity and how many graph hops away
- what ranked below the cut, so you know what you are *not* seeing
- which embedding backend produced the scores

If the answer you need is not in the bundle, say so and widen the query rather
than filling the gap from memory. A bundle that does not contain the answer is
a retrieval result, not permission to improvise.
