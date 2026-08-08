---
id: YYYYMMDDHHMMSS
type: task
project: <project-key>
created: YYYY-MM-DDTHH:MM:SS
updated: YYYY-MM-DDTHH:MM:SS
aliases: []
tags: []
up: "[[<project-hub>]]"
---

# Tasks — <project-key>

One task note per project. Never create a second one.
Status of claimed and verified tasks is written by `tools/brain.py`, not by hand.

## From [[<source-doc>]] (SOURCEDOCID)

- [ ] SOURCEDOCID-01 :: <observable outcome, not an activity>
      status: pending
      target: L2
      criterion:
      touches:
      reference:
      attachments: []
      evidence: []
      parent:
      depends_on: []

## Working state

Appended at task boundaries. What was assumed, what was skipped, what is unverified.

## Archive

Verified and dropped tasks move here. Moved, never deleted — transition entries
reference these ids forever.
