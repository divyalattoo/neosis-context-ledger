---
description: Load the active project's hub, frozen artifacts, tasks and last handover
---

Run this before doing anything else in the session:

```
!python tools/brain.py prime $ARGUMENTS
```

Then state, before you begin any work:

- which project you loaded
- how many frozen artifacts you loaded, and their `not_valid_for` scopes
- which tasks are live, and their target verification levels
- what the last handover says is claimed-but-unverified

If priming failed because no project could be identified, ask which project.
Do not infer it from the conversation.

Frozen artifacts are loaded unconditionally. They are not suggestions ranked by
relevance — if a blueprint or decision exists for this project, it applies.
