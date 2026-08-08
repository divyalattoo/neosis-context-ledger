"""
evaluator.py — measure retrieval quality, and tune the weights against evidence.

Follows the module-per-concern precedent set by indexer, embedder and retriever.

The scoring weights are the one part of this system that was never verified. They
are plausible starting values, which is exactly the posture the rest of the vault
refuses to accept. This module makes them checkable.

Ground truth comes from real questions with known-correct answers, not from
invented cases. A case set written in advance measures whether the ranker matches
whoever wrote the set — which is the fixture-scope failure this vault documents.
Record a case when a bundle actually misses something you expected.

Metrics are recall and MRR rather than a single score, because they fail
differently: recall asks whether the note was found at all, MRR asks whether it
was found near the top. A weight change that improves one and destroys the other
is not an improvement, and a single number would hide that.
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

from brain_core import Vault, load_config

EVAL_PATH = "eval.json"
WEIGHT_KEYS = ["cosine", "hop", "recency", "project", "hub"]


# ---------------------------------------------------------------- case storage

def eval_path(root: Path) -> Path:
    return root / ".brain" / EVAL_PATH


def load_cases(root: Path) -> list[dict]:
    p = eval_path(root)
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8")).get("cases", [])


def save_cases(root: Path, cases: list[dict]) -> None:
    p = eval_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"cases": cases}, indent=2, ensure_ascii=False),
                 encoding="utf-8")


def resolve_expected(v: Vault, refs: list[str]) -> tuple[list[str], list[str]]:
    """Accept ids or filename stems. Returns (resolved ids, unresolved refs)."""
    ids, missing = [], []
    for r in refs:
        r = r.strip().strip("[]")
        if r in v.by_id:
            ids.append(r)
        elif r in v.by_stem and v.by_stem[r].id:
            ids.append(str(v.by_stem[r].id))
        else:
            missing.append(r)
    return ids, missing


def add_case(root: Path, query: str, expect: list[str],
             project: str | None, note: str | None) -> dict:
    v = Vault.load(root)
    ids, missing = resolve_expected(v, expect)
    if missing:
        raise SystemExit("refused: could not resolve " + ", ".join(missing)
                         + "\nUse a note id or an exact filename stem.")
    cases = load_cases(root)
    if any(c["query"] == query for c in cases):
        raise SystemExit(f"refused: a case with this query already exists")
    case = {"query": query, "expect": ids, "project": project, "note": note}
    cases.append(case)
    save_cases(root, cases)
    return case


# ---------------------------------------------------------------- metrics

def score_case(ranked_ids: list[str], expected: list[str], k: int) -> dict:
    top = ranked_ids[:k]
    hits = [e for e in expected if e in top]
    recall = len(hits) / len(expected) if expected else 0.0

    rr = 0.0
    for pos, nid in enumerate(ranked_ids, start=1):
        if nid in expected:
            rr = 1.0 / pos
            break

    ranks = {}
    for e in expected:
        ranks[e] = ranked_ids.index(e) + 1 if e in ranked_ids else None

    return {"recall": recall, "rr": rr, "hits": len(hits),
            "expected": len(expected), "ranks": ranks}


def run_cases(root: Path, cases: list[dict], k: int = 10,
              weight_override: dict[str, float] | None = None,
              qvecs: dict[str, Any] | None = None) -> dict:
    from retriever import search

    per_case, recalls, rrs = [], [], []
    for c in cases:
        qv = qvecs.get(c["query"]) if qvecs else None
        res = search(root, c["query"], project=c.get("project"),
                     qv=qv, weight_override=weight_override)
        ranked = [x["id"] for x in res["candidates"]]
        m = score_case(ranked, c["expect"], k)
        per_case.append({**m, "query": c["query"]})
        recalls.append(m["recall"])
        rrs.append(m["rr"])

    n = len(cases) or 1
    return {
        "k": k,
        "cases": len(cases),
        "recall_at_k": sum(recalls) / n,
        "mrr": sum(rrs) / n,
        "per_case": per_case,
        "weights": weight_override,
    }


def embed_queries(cases: list[dict]) -> dict[str, Any]:
    """Encode every query once. A sweep re-scores the same queries hundreds of
    times; encoding inside the loop would dominate runtime and change nothing."""
    from embedder import Embedder
    queries = [c["query"] for c in cases]
    if not queries:
        return {}
    vecs = Embedder().encode(queries)
    return dict(zip(queries, vecs))


# ---------------------------------------------------------------- sweep

def sweep(root: Path, cases: list[dict], k: int = 10,
          grid: dict[str, list[float]] | None = None,
          top: int = 10) -> list[dict]:
    """Grid search over weight combinations.

    Cosine is pinned at 1.0 and the others are expressed relative to it. Scaling
    every weight by the same factor produces an identical ranking, so sweeping
    all five would spend most of its time re-testing equivalent configurations.
    """
    grid = grid or {
        "hop": [0.0, 0.25, 0.5, 0.75, 1.0],
        "recency": [0.0, 0.1, 0.2, 0.4],
        "project": [0.0, 0.2, 0.4, 0.6],
        "hub": [0.0, 0.15, 0.3, 0.5],
    }
    keys = list(grid)
    qvecs = embed_queries(cases)

    results = []
    for combo in itertools.product(*(grid[key] for key in keys)):
        w = {"cosine": 1.0, **dict(zip(keys, combo))}
        r = run_cases(root, cases, k=k, weight_override=w, qvecs=qvecs)
        results.append({"weights": w, "recall_at_k": r["recall_at_k"], "mrr": r["mrr"]})

    # Rank by MRR then recall. Finding the note is necessary; finding it near the
    # top is what makes a bundle usable within a character budget.
    results.sort(key=lambda r: (-r["mrr"], -r["recall_at_k"]))
    return results[:top]


# ---------------------------------------------------------------- weights

def get_weights(root: Path) -> dict[str, float]:
    from retriever import DEFAULT_WEIGHTS
    cfg = load_config(root)
    return {**DEFAULT_WEIGHTS, **(cfg.get("retrieval", {}).get("weights") or {})}


def set_weights(root: Path, updates: dict[str, float]) -> dict[str, float]:
    """Rewrite only the weight lines in config.yaml, in place.

    A YAML round-trip through the parser would strip every comment in the file,
    and those comments are what explain each key. Editing the specific lines
    keeps the file's documentation intact.
    """
    path = root / ".brain" / "config.yaml"
    lines = path.read_text(encoding="utf-8").splitlines()

    in_retrieval = in_weights = False
    changed: dict[str, float] = {}
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not line.startswith((" ", "\t")) and stripped.endswith(":"):
            in_retrieval = stripped == "retrieval:"
            in_weights = False
            continue
        if in_retrieval and stripped.startswith("weights:"):
            in_weights = True
            continue
        if in_weights:
            if stripped and not line.startswith("    "):
                in_weights = False
                continue
            for key, val in updates.items():
                if stripped.startswith(f"{key}:"):
                    comment = ""
                    if "#" in line:
                        comment = "  #" + line.split("#", 1)[1]
                    lines[i] = f"    {key}: {val}{comment}"
                    changed[key] = val

    unknown = set(updates) - set(changed)
    if unknown:
        raise SystemExit(f"refused: no such weight(s) in config: {', '.join(sorted(unknown))}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return get_weights(root)
