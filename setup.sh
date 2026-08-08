#!/usr/bin/env bash
# One-time git setup. After this: git push
set -e
cd "$(dirname "$0")"

if [ -d .git ]; then
  echo "Already a git repo. Nothing to do."
else
  git init -q
  git branch -M main
  git add .
  git commit -q -m "Context Ledger: vector and graph retrieval with an append-only provenance ledger"
  git remote add origin https://github.com/divyalattoo/context-ledger.git
  echo "Initialised, committed, remote set."
fi

git -c push.default=current push -u origin main
