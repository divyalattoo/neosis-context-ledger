---
id: YYYYMMDDHHMMSS
type: log
project: <project-key>
run: <run-name>
task: <task-id>
process: <who or what executed this>
started: YYYY-MM-DDTHH:MM:SS
ended: YYYY-MM-DDTHH:MM:SS
outcome: inconclusive     # pass | fail | error | inconclusive
artifact: .brain/runs/<run-name>.json
covered: []               # modules actually executed — not modules intended
asserts: null             # blueprint criterion this run tested, e.g. 20260806143300#acceptance
created: YYYY-MM-DDTHH:MM:SS
updated: YYYY-MM-DDTHH:MM:SS
aliases: []
tags: []
up: "[[<project-hub>]]"
---

# Run — <run-name>

## What was executed

## What was not exercised

Name what this run does not establish. A run that cannot fail proves nothing.

## Result
