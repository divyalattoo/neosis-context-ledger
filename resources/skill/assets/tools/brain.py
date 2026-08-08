#!/usr/bin/env python3
"""
brain.py — vault integrity, task ledger, verification tally, and retrieval.

Integrity and truth
    check                       Validate the vault. Read-only. Exit 1 on blocking errors.
    claim <task> --evidence P   Claim a task. Refused without existing, non-empty evidence.
    transition <task> <status>  Move a guarded task. Reason required when leaving claimed.
    approve <task> --note TEXT  Record user approval for an L3+ task.
    tally <project>             Recompute supported level from artifacts. Writes a log note.
    render <project>            Rewrite task-note statuses from the ledger.

Context
    index                       Rebuild .brain/graph.json from links.
    embed [--force]             Chunk and embed changed notes.
    query "<q>" [--project P]   Ranked notes with score breakdown.
    bundle "<q>" [--project P]  Full context document with manifest.
    prime [project]             Everything a session must load before starting.
    use <project>               Set the active project marker.

The ledger (.brain/transitions.jsonl) is authoritative. Status text inside a
task note is a rendered view and is never trusted over it. Timestamps come from
the system clock here, never from a caller argument. `verified` is written only
by tally.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brain_core import (  # noqa: E402
    ID_RE, ISO_RE, LEVELS, TASKID_RE, TASK_FIELD_RE, WIKILINK_RE,
    Ledger, Note, TaskItem, Vault, active_project, level_rank,
    now_id, now_iso, parse_task_items, vault_root,
)

REQUIRED_FIELDS = ["id", "type", "created", "updated", "up"]


# ---------------------------------------------------------------- reporting

class Report:
    def __init__(self) -> None:
        self.blocking: list[str] = []
        self.advisory: list[str] = []

    def block(self, where: str, msg: str) -> None:
        self.blocking.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.advisory.append(f"{where}: {msg}")

    def emit(self) -> int:
        if self.blocking:
            print(f"BLOCKING ({len(self.blocking)})")
            for m in self.blocking:
                print(f"  x {m}")
        if self.advisory:
            print(f"\nADVISORY ({len(self.advisory)})")
            for m in self.advisory:
                print(f"  ! {m}")
        if not self.blocking and not self.advisory:
            print("check: clean")
        elif not self.blocking:
            print("\ncheck: no blocking errors")
        return 1 if self.blocking else 0


# ---------------------------------------------------------------- check

def cmd_check(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    cfg = v.cfg
    rep = Report()
    ledger = Ledger(root)

    seen_ids: dict[str, Path] = {}
    snapshot_path = root / ".brain" / "ids.json"
    snapshot = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    new_snapshot: dict[str, str] = {}

    for n in v.notes:
        where = str(n.path.relative_to(root))

        if "__parse_error__" in n.fm:
            rep.block(where, f"frontmatter will not parse — {n.fm['__parse_error__']}")
            continue
        if not n.fm:
            rep.block(where, "no frontmatter")
            continue

        for fld in REQUIRED_FIELDS:
            if fld not in n.fm:
                rep.block(where, f"missing required field '{fld}'")

        nid = n.id
        if nid:
            if not ID_RE.match(nid):
                rep.block(where, f"id '{nid}' is not 14 digits")
            if nid in seen_ids:
                rep.block(where, f"id '{nid}' also used by {seen_ids[nid].relative_to(root)}")
            else:
                seen_ids[nid] = n.path
                new_snapshot[nid] = where
            prev = snapshot.get(nid)
            if prev and prev != where and (root / prev).exists():
                rep.warn(where, f"id '{nid}' previously at {prev} — moved, or reused")

        if n.type not in cfg["types"]:
            rep.block(where, f"unknown type '{n.type}'")

        for tf in ("created", "updated"):
            val = n.fm.get(tf)
            if val is not None and not ISO_RE.match(str(val)):
                rep.block(where, f"{tf} '{val}' is not ISO 8601 (YYYY-MM-DDTHH:MM:SS)")

        created = str(n.fm.get("created", ""))
        if nid and ISO_RE.match(created):
            if created.replace("-", "").replace("T", "").replace(":", "") != nid:
                rep.block(where, f"created '{created}' disagrees with id '{nid}'")

        up = n.fm.get("up")
        if n.type == "project":
            if up not in (None, "", "null"):
                rep.warn(where, "project hub has a non-null 'up'")
        elif up in (None, "", "null"):
            rep.block(where, "'up' is null — every non-project note needs exactly one parent")

        proj = n.project
        if proj and n.type != "project":
            if not any(p.fm.get("key") == proj for p in v.of_type("project")):
                rep.block(where, f"project '{proj}' has no matching type: project note")

        links = set(WIKILINK_RE.findall(n.body)) | set(WIKILINK_RE.findall(str(n.fm.get("up") or "")))
        for target in links:
            t = target.strip()
            if t and t not in v.by_stem and t not in v.by_id:
                rep.warn(where, f"unresolved link [[{t}]]")

        if n.type == "blueprint" and not str(n.fm.get("acceptance") or "").strip():
            rep.block(where, "blueprint has no 'acceptance' — it is a design, not a blueprint")

        if n.type == "decision":
            enf = n.fm.get("enforced_by")
            if enf:
                if not n.fm.get("severity"):
                    rep.block(where, "enforced_by is set but severity is missing")
                target = str(enf).split("::")[0]
                if not (root / target).exists():
                    rep.block(where, f"enforced_by points at missing checker '{target}' (fail closed)")

        if n.type == "log":
            art = n.fm.get("artifact")
            if not art:
                rep.block(where, "log has no 'artifact'")
            elif not (root / str(art)).exists():
                rep.block(where, f"log artifact '{art}' does not exist")
            if n.fm.get("outcome") not in cfg["log_outcomes"]:
                rep.block(where, f"log outcome '{n.fm.get('outcome')}' not in {cfg['log_outcomes']}")
            if n.fm.get("outcome") == "pass" and not n.fm.get("covered"):
                rep.block(where, "outcome is 'pass' but 'covered' is empty — a run that covered nothing proves nothing")

    # --- provenance, lifecycle and anchors -------------------------------
    from provenance import (SOURCES, FROZEN_TYPES, check_anchors, conflicts,
                            lifecycle, verify_quote, _ids)

    lc = lifecycle(v)
    for n in v.notes:
        if n.type not in FROZEN_TYPES or not n.id:
            continue
        where = str(n.path.relative_to(root))
        source = n.fm.get("source")

        if source is None:
            # Advisory rather than blocking, because the effect is already
            # stronger than a warning: a note with no stated origin never loads
            # as binding. Blocking would only stop it being written down.
            rep.warn(where, "no 'source' — will load as a working assumption, not as binding")
        elif str(source) not in SOURCES:
            rep.block(where, f"source '{source}' not one of {list(SOURCES)}")
        elif str(source) == "user":
            quote = str(n.fm.get("quote") or "").strip()
            if not quote:
                rep.block(where, "source is 'user' but there is no verbatim 'quote' — "
                                 "a claim on the user's authority needs their words")
            else:
                status, detail = verify_quote(root, quote, n.fm.get("session"))
                if status == "not_found":
                    rep.block(where, f"quote does not appear in any user turn of session "
                                     f"'{n.fm.get('session')}' — {detail}")
                elif status == "unverifiable":
                    rep.warn(where, f"quote not checkable ({detail})")
        elif str(source) == "document":
            if not str(n.fm.get("cite") or "").strip():
                rep.block(where, "source is 'document' but there is no 'cite'")

        if n.type == "decision" and not str(n.fm.get("topic") or "").strip():
            rep.warn(where, "no 'topic' — conflict detection cannot see this decision")

        for a in check_anchors(root, n):
            if a["status"] == "missing":
                rep.warn(where, f"anchor missing: {a['detail']} — what this rests on is gone")
            elif a["status"] == "drifted":
                rep.warn(where, f"anchor drifted: {a['detail']} — verify before relying on it")

    # An inference must not be able to retire something the user actually said.
    # Without this, the whole provenance layer is decorative: a derived note
    # supersedes a user decision, the user's rule drops out of the binding set,
    # and the vault now enforces the agent's guess over the user's instruction.
    for src, target, kind in lc["edges"]:
        s_note = lc["notes"].get(src)
        t_note = lc["notes"].get(target)
        if not s_note or not t_note:
            continue
        s_src = str(s_note.fm.get("source") or "").strip()
        t_src = str(t_note.fm.get("source") or "").strip()
        if t_src in ("user", "document") and s_src not in ("user", "document"):
            rep.block(str(s_note.path.relative_to(root)),
                      f"a '{s_src or 'unsourced'}' note cannot {kind} '{t_note.stem}', "
                      f"which is sourced from the {t_src}. Get the change stated by the "
                      f"user and record the quote, or report blocked.")

    for src, target, kind in lc["dangling"]:
        node = lc["notes"].get(src)
        rep.block(str(node.path.relative_to(root)) if node else src,
                  f"{kind} points at '{target}', which is not a frozen artifact in this vault")

    for nid in lc["cycles"]:
        node = lc["notes"].get(nid)
        rep.block(str(node.path.relative_to(root)) if node else nid,
                  "supersession cycle — this note is part of a loop with no live head")

    for c in conflicts(v, lc):
        rep.block(f"topic {c['topic']}",
                  "two live decisions, neither supersedes the other: "
                  + ", ".join(c["titles"])
                  + " — resolve by writing an explicit supersedes edge. "
                    "The system will not choose.")

    per_project: dict[str, list[Path]] = {}
    for n in v.of_type("task"):
        per_project.setdefault(str(n.project), []).append(n.path)
    for proj, paths in per_project.items():
        if len(paths) > 1:
            rep.block(f"project {proj}",
                      "more than one task note: " + ", ".join(p.name for p in paths))

    seen_tasks: dict[str, Path] = {}
    for n in v.of_type("task"):
        for item in parse_task_items(n.path, n.body):
            where = f"{n.path.name}:{item.line_no} [{item.tid}]"
            m = TASKID_RE.match(item.tid)
            if not m:
                rep.block(where, "task id must be <14-digit source doc id>-<suffix>")
            elif m.group(1) not in v.by_id:
                rep.warn(where, f"source document '{m.group(1)}' not found in vault")
            if item.tid in seen_tasks:
                rep.block(where, f"duplicate task id, also in {seen_tasks[item.tid].name}")
            seen_tasks[item.tid] = n.path

            if not item.description.strip():
                rep.block(where, "empty description")

            target = item.get("target")
            if not target:
                rep.block(where, "no 'target' level declared — task is underspecified")
            elif target not in LEVELS:
                rep.block(where, f"target '{target}' not one of {LEVELS}")
            elif level_rank(target) >= level_rank("L3") and not item.get("criterion"):
                rep.block(where, f"target {target} requires a 'criterion'")
            if target == "L4" and not item.get("reference"):
                rep.block(where, "target L4 requires a 'reference' implementation")

            written = item.get("status")
            if written and written not in cfg["task_statuses"]:
                rep.block(where, f"status '{written}' not in {cfg['task_statuses']}")

            # Two very different situations look alike here. A note showing a
            # freeform status while the ledger has moved on is simply stale.
            # A note asserting claimed/verified against a disagreeing ledger is
            # an edit contradicting the record, which is the thing worth
            # blocking on. Conflating them would cry wolf until nobody looks.
            ledger_status = ledger.status(item.tid)
            freeform = set(cfg.get("freeform_statuses") or ["pending", "in_progress"])
            if ledger_status and written and ledger_status != written:
                if written in freeform and ledger_status not in freeform:
                    rep.warn(where, f"note says '{written}', ledger says '{ledger_status}' "
                                    f"— note is stale, run: brain.py render")
                else:
                    rep.block(where, f"note says '{written}' but ledger says '{ledger_status}' "
                                     f"— the note contradicts the record")
            if written in ("claimed", "verified") and not ledger_status:
                rep.block(where, f"status '{written}' written by hand with no ledger entry")

            for ev in item.as_list("evidence"):
                p = root / ev
                if not p.exists():
                    rep.block(where, f"evidence '{ev}' does not exist")
                elif p.stat().st_size == 0:
                    rep.block(where, f"evidence '{ev}' is empty")

    for n in v.of_type("task"):
        items = parse_task_items(n.path, n.body)
        for item in items:
            kids = [i for i in items if i.get("parent") == item.tid]
            if kids and ledger.status(item.tid) == "verified":
                unverified = [k.tid for k in kids if ledger.status(k.tid) != "verified"]
                if unverified:
                    rep.block(f"{n.path.name} [{item.tid}]",
                              "verified while children are not: " + ", ".join(unverified))

    snapshot_path.write_text(json.dumps(new_snapshot, indent=2), encoding="utf-8")
    return rep.emit()


# ---------------------------------------------------------------- ledger commands

def find_task(v: Vault, tid: str) -> tuple[Note, TaskItem] | None:
    for n in v.of_type("task"):
        for item in parse_task_items(n.path, n.body):
            if item.tid == tid:
                return n, item
    return None


def cmd_claim(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    ledger = Ledger(root)

    found = find_task(v, args.task)
    if not found:
        print(f"refused: task '{args.task}' not found in any task note")
        return 1
    _, item = found

    current = ledger.status(args.task) or item.get("status") or "pending"
    if current in ("claimed", "verified"):
        print(f"refused: task is already '{current}'")
        return 1
    if not args.evidence:
        print("refused: claim requires at least one --evidence path")
        return 1

    bad = []
    for ev in args.evidence:
        p = root / ev
        if not p.exists():
            bad.append(f"{ev} (does not exist)")
        elif p.stat().st_size == 0:
            bad.append(f"{ev} (empty)")
    if bad:
        print("refused: evidence is not usable:")
        for b in bad:
            print(f"  - {b}")
        return 1

    ledger.append({"kind": "transition", "ts": now_iso(), "task": args.task,
                   "from": current, "to": "claimed",
                   "evidence": args.evidence, "actor": args.actor})
    render_project(root, v, ledger, found[0].project)
    print(f"{args.task}: {current} -> claimed")
    print("  evidence: " + ", ".join(args.evidence))
    print("  not verified. run: brain.py tally <project>")
    return 0


def cmd_transition(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    cfg = v.cfg
    ledger = Ledger(root)

    if args.status not in cfg["task_statuses"]:
        print(f"refused: '{args.status}' not in {cfg['task_statuses']}")
        return 1
    if args.status == "verified":
        print("refused: 'verified' is written only by tally")
        return 1
    if args.status == "claimed":
        print("refused: use `claim` — it enforces evidence")
        return 1

    found = find_task(v, args.task)
    if not found:
        print(f"refused: task '{args.task}' not found")
        return 1
    tnote, item = found

    current = ledger.status(args.task) or item.get("status") or "pending"
    if current in cfg["guarded_from"] and not args.reason:
        print(f"refused: leaving '{current}' requires --reason")
        return 1
    if args.status in ("blocked", "dropped") and not args.reason:
        print(f"refused: '{args.status}' requires --reason")
        return 1

    ledger.append({"kind": "transition", "ts": now_iso(), "task": args.task,
                   "from": current, "to": args.status,
                   "reason": args.reason, "actor": args.actor})
    render_project(root, v, ledger, tnote.project)
    print(f"{args.task}: {current} -> {args.status}")
    if args.reason:
        print(f"  reason: {args.reason}")
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    ledger = Ledger(root)
    if not find_task(v, args.task):
        print(f"refused: task '{args.task}' not found")
        return 1
    ledger.append({"kind": "approval", "ts": now_iso(), "task": args.task,
                   "note": args.note, "actor": args.actor})
    print(f"{args.task}: user approval recorded")
    return 0


# ---------------------------------------------------------------- tally

def supported_level(root: Path, v: Vault, item: TaskItem) -> tuple[str, list[str]]:
    reasons: list[str] = []
    touches = item.get("touches")
    if not touches:
        return "none", ["no 'touches' declared — nothing can be checked"]
    if not (root / str(touches)).exists():
        return "none", [f"L0 fails: '{touches}' does not exist"]
    achieved = "L0"

    logs = [n for n in v.of_type("log") if str(n.fm.get("task")) == item.tid]
    if not logs:
        return achieved, ["no log notes reference this task — stops at L0"]

    def covered_by(log: Note) -> list[str]:
        return [str(x) for x in (log.fm.get("covered") or [])]

    reaching = [lg for lg in logs if str(touches) in covered_by(lg)]
    if not reaching:
        return achieved, [f"L1 fails: no log lists '{touches}' in 'covered' — the runs never executed it"]
    achieved = "L1"

    passing = [lg for lg in reaching if lg.fm.get("outcome") == "pass"]
    if not passing:
        return achieved, ["L2 fails: no passing run covers this module"]
    achieved = "L2"

    criterion = item.get("criterion")
    if criterion:
        if any(str(lg.fm.get("asserts") or "") == str(criterion) for lg in passing):
            achieved = "L3"
        else:
            return achieved, [f"L3 fails: no passing run asserts criterion '{criterion}'"]

    reference = item.get("reference")
    if reference:
        if any(str(reference) in covered_by(lg) for lg in passing):
            achieved = "L4"
        else:
            reasons.append(f"L4 fails: no passing run covers reference '{reference}' alongside the target")
    return achieved, reasons


def cmd_tally(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    cfg = v.cfg
    ledger = Ledger(root)

    project = args.project or active_project(root)
    if not project:
        print("no project given and none inferable from the working directory")
        return 1

    note = v.task_note(project)
    if not note:
        print(f"no task note for project '{project}'")
        return 1

    items = parse_task_items(note.path, note.body)
    approval_floor = cfg.get("needs_approval_at_or_above", "L3")
    supported, overclaimed, needs_approval, skipped = [], [], [], []

    for item in items:
        # Ledger only. A status hand-written into the note is not a claim.
        status = ledger.status(item.tid)
        if status not in ("claimed", "verified"):
            skipped.append((item, status or item.get("status") or "pending"))
            continue

        target = item.get("target") or "none"
        got, reasons = supported_level(root, v, item)

        if level_rank(got) < level_rank(target):
            overclaimed.append((item, target, got, reasons))
        elif level_rank(target) >= level_rank(approval_floor) and not ledger.approved(item.tid):
            needs_approval.append((item, target, got))
        else:
            supported.append((item, target, got))
            if status != "verified":
                ledger.append({"kind": "transition", "ts": now_iso(), "task": item.tid,
                               "from": status, "to": "verified",
                               "supported": got, "actor": "tally"})

    lines = [f"tally — {project} — {now_iso()}", ""]
    lines.append(f"SUPPORTED ({len(supported)})")
    for item, target, got in supported:
        lines.append(f"  + {item.tid}  target {target}, supported {got}  {item.description}")
    lines += ["", f"OVERCLAIMED ({len(overclaimed)})"]
    for item, target, got, reasons in overclaimed:
        lines.append(f"  x {item.tid}  claims {target}, artifacts support {got}  {item.description}")
        for r in reasons:
            lines.append(f"      {r}")
    lines += ["", f"NEEDS USER APPROVAL ({len(needs_approval)})"]
    for item, target, got in needs_approval:
        lines.append(f"  ? {item.tid}  target {target}, automation reached {got}  {item.description}")
        lines.append(f"      approve with: brain.py approve {item.tid} --note \"...\"")
    if args.verbose and skipped:
        lines += ["", f"NOT YET CLAIMED ({len(skipped)})"]
        for item, status in skipped:
            lines.append(f"  . {item.tid}  {status}  {item.description}")

    render_project(root, v, ledger, project)

    report = "\n".join(lines)
    print(report)

    rid = now_id()
    runs = root / ".brain" / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    artifact = runs / f"tally-{rid}.txt"
    artifact.write_text(report + "\n", encoding="utf-8")

    hub = v.project_hub(project)
    iso = datetime.datetime.strptime(rid, "%Y%m%d%H%M%S").strftime("%Y-%m-%dT%H:%M:%S")
    log_path = note.path.parent / f"log-tally-{rid}.md"
    log_path.write_text(
        f"---\nid: {rid}\ntype: log\nproject: {project}\nrun: tally-{rid}\ntask: null\n"
        f"process: brain.py tally\nstarted: {iso}\nended: {iso}\n"
        f"outcome: {'fail' if overclaimed else 'pass'}\n"
        f"artifact: {artifact.relative_to(root).as_posix()}\ncovered: [tools/brain.py]\n"
        f"created: {iso}\nupdated: {iso}\naliases: []\ntags: [tally]\n"
        f"up: \"[[{hub.stem if hub else project}]]\"\n---\n\n"
        f"# Tally — {project}\n\n## Result\n\n```\n{report}\n```\n",
        encoding="utf-8")
    print(f"\nwritten: {log_path.relative_to(root)}")

    if overclaimed:
        print("\ntally: FAILED — claims exceed what artifacts support")
        return 1
    if needs_approval:
        print("\ntally: incomplete — items await your approval")
        return 1
    print("\ntally: clean")
    return 0


def render_project(root: Path, v: Vault, ledger: Ledger, project: str | None) -> int:
    """Rewrite task-note status lines from the ledger. The note is a view;
    this keeps it honest at the moment state changes rather than letting it
    drift until someone remembers to run render."""
    note = v.task_note(project) if project else None
    if not note:
        return 0

    text = note.path.read_text(encoding="utf-8")
    lines = text.splitlines()
    items = parse_task_items(note.path, note.body)
    offset = len(text.splitlines()) - len(note.body.splitlines())

    changed = 0
    for item in items:
        status = ledger.status(item.tid)
        if not status:
            continue
        for j in range(item.line_no + offset, min(item.line_no + offset + 12, len(lines))):
            m = TASK_FIELD_RE.match(lines[j])
            if m and m.group(1) == "status":
                if m.group(2) != status:
                    lines[j] = re.sub(r"status:\s*.*", f"status: {status}", lines[j])
                    changed += 1
                break
    if changed:
        note.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def cmd_render(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    project = args.project or active_project(root)
    if not project or not v.task_note(project):
        print(f"no task note for project '{project}'")
        return 1
    changed = render_project(root, v, Ledger(root), project)
    print(f"render: {changed} status line(s) updated from the ledger")
    return 0


# ---------------------------------------------------------------- context

def cmd_index(args: argparse.Namespace) -> int:
    from indexer import build_graph, write_graph
    root = vault_root()
    g = build_graph(Vault.load(root))
    out = write_graph(root, g)
    c = g["counts"]
    print(f"index: {c['nodes']} notes, {c['edges']} edges -> {out.relative_to(root)}")
    if c["unresolved"]:
        print(f"  unresolved links: {c['unresolved']}")
        for u in g["unresolved"][:10]:
            print(f"    {u['from']} --{u['kind']}--> [[{u['target']}]]")
    if c["orphans"]:
        print(f"  orphans (no links in or out): {c['orphans']}")
        for o in g["orphans"][:10]:
            print(f"    {g['nodes'][o]['title']}")
    return 0


def cmd_embed(args: argparse.Namespace) -> int:
    from embedder import build
    root = vault_root()
    st = build(root, force=args.force)
    print(f"embed: {st['notes']} notes, {st['chunks']} chunks "
          f"({st['reembedded']} re-embedded, {st['reused']} reused)")
    print(f"  backend: {st['backend']}")
    print(f"  excluded types: {', '.join(st['excluded_types']) or 'none'}")
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    from retriever import search
    root = vault_root()
    project = args.project or active_project(root)
    res = search(root, args.query, k=args.k, hops=args.hops, project=project)
    print(f"query: {args.query}   backend {res['backend']}"
          + (f"   project {project}" if project else ""))
    print()
    for c in res["candidates"][: args.limit]:
        w = c["why"]
        print(f"{c['score']:>7.3f}  {c['title']}  ({c['type']})")
        print(f"         cosine {w['cosine']}, {w['hop']} hop"
              + (", same project" if w["same_project"] else "")
              + (", hub" if w["hub"] else ""))
    return 0


def cmd_bundle(args: argparse.Namespace) -> int:
    from retriever import bundle
    root = vault_root()
    project = args.project or active_project(root)
    doc = bundle(root, args.query, project=project, k=args.k,
                 hops=args.hops, limit=args.limit)
    if args.out:
        p = Path(args.out)
        p.write_text(doc, encoding="utf-8")
        print(f"bundle written: {p}")
    else:
        print(doc)
    return 0


def cmd_prime(args: argparse.Namespace) -> int:
    """Everything a session must load before starting. Frozen artifacts are
    included unconditionally — they are not retrieved by relevance."""
    root = vault_root()
    v = Vault.load(root)
    project = args.project or active_project(root)
    if not project:
        print("PRIMING FAILED: no active project.")
        print("Run `brain.py use <project>` or start inside 10-Projects/<project>/.")
        print("Do not infer the project from conversation. Ask.")
        return 1

    hub = v.project_hub(project)
    if not hub:
        print(f"PRIMING FAILED: no project hub with key '{project}'.")
        return 1

    ledger = Ledger(root)
    print(f"# Priming — {project}\n")
    print(f"## Project hub\n\n{hub.path.relative_to(root)}\n")
    print(hub.body.strip()[:1500])
    print()

    from provenance import lifecycle, note_status
    lc = lifecycle(v, project)
    frozen = v.frozen_for(project)
    statuses = {f.id: note_status(root, v, f, lc) for f in frozen if f.id}

    binding = [f for f in frozen if f.id and statuses[f.id]["binding"]]
    assumptions = [f for f in frozen if f.id and not statuses[f.id]["binding"]
                   and statuses[f.id]["live"]]
    retired = [f for f in frozen if f.id and not statuses[f.id]["live"]]

    def show(f):
        st = statuses[f.id]
        print(f"- `{f.type}` [[{f.stem}]] — {f.path.relative_to(root)}")
        if f.fm.get("topic"):
            print(f"    topic: {f.fm.get('topic')}")
        nv = f.fm.get("not_valid_for")
        if nv:
            print(f"    not_valid_for: {nv}")
        for b in st["banners"]:
            print(f"    ** {b}")

    print(f"## Binding ({len(binding)}) — these apply, unconditionally\n")
    for f in sorted(binding, key=lambda n: (str(n.type), str(n.fm.get("created")))):
        show(f)
    if not binding:
        print("(none — nothing in this project has stated provenance yet)")
    print()

    if assumptions:
        print(f"## Working assumptions ({len(assumptions)}) — NOT binding\n")
        print("Inferred or unsourced. Do not treat these as settled, and do not")
        print("cite them as a basis. Re-verify, or get them confirmed and promoted.\n")
        for f in sorted(assumptions, key=lambda n: str(n.fm.get("created"))):
            show(f)
        print()

    if retired:
        print(f"## No longer in force ({len(retired)}) — for history only\n")
        for f in sorted(retired, key=lambda n: str(n.fm.get("created"))):
            st = statuses[f.id]
            by = ", ".join(f"{k} by {r}" for r, k in st["replaced_by"])
            print(f"- [[{f.stem}]] — {by}")
        print()

    tn = v.task_note(project)
    if tn:
        items = parse_task_items(tn.path, tn.body)
        open_items = [(i, ledger.status(i.tid) or i.get("status") or "pending") for i in items]
        live = [(i, s) for i, s in open_items if s not in ("verified", "dropped")]
        print(f"## Tasks — {len(live)} live of {len(items)} ({tn.path.relative_to(root)})\n")
        for i, s in live:
            print(f"- [{s}] {i.tid} (target {i.get('target') or '—'}) {i.description}")
        print()

    plans = [n for n in v.of_type("plan") if n.project == project]
    if plans:
        latest = sorted(plans, key=lambda n: str(n.fm.get("updated")))[-1]
        tail = "\n".join(latest.body.strip().splitlines()[-25:])
        print(f"## Last handover — {latest.stem}\n\n{tail}\n")

    print("## Loaded")
    print(f"hub, {len(binding)} binding artifact(s), {len(assumptions)} working "
          f"assumption(s), {len(retired)} retired, task note, {len(plans)} plan note(s).")
    print("State this before beginning, and say which are binding.")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    """Walk a supersession chain in both directions."""
    from provenance import lifecycle, note_status, _ids
    root = vault_root()
    v = Vault.load(root)
    lc = lifecycle(v)

    target = args.note
    note = v.by_id.get(target) or v.by_stem.get(target)
    if not note or not note.id:
        print(f"no frozen artifact '{target}'")
        return 1

    seen: set[str] = set()

    def walk_back(nid: str, depth: int) -> None:
        if nid in seen:
            return
        seen.add(nid)
        n = lc["notes"].get(nid)
        if not n:
            print("  " * depth + f"{nid} (not in vault)")
            return
        st = note_status(root, v, n, lc)
        flag = "LIVE" if st["live"] else "retired"
        src = st["source"] or "no source"
        print("  " * depth + f"{n.stem}  [{flag}, {src}]  {nid}")
        for b in st["banners"]:
            print("  " * (depth + 1) + f"** {b}")
        for kind in ("supersedes", "retires", "reinstates"):
            for t in _ids(n.fm.get(kind)):
                print("  " * (depth + 1) + f"{kind} ->")
                walk_back(t, depth + 2)

    print(f"# Chain for {note.stem}\n")
    walk_back(note.id, 0)

    replacers = lc["replaced"].get(note.id, [])
    if replacers:
        print("\nReplaced by:")
        for rid, kind in replacers:
            rn = lc["notes"].get(rid)
            print(f"  {kind} by {rn.stem if rn else rid} ({rid})")
    return 0


def cmd_provenance(args: argparse.Namespace) -> int:
    """Audit every frozen artifact: origin, whether it binds, anchor state."""
    from provenance import FROZEN_TYPES, lifecycle, note_status, verify_quote
    root = vault_root()
    v = Vault.load(root)
    project = args.project or active_project(root)
    lc = lifecycle(v, project)

    notes = [n for n in v.notes if n.type in FROZEN_TYPES and n.id
             and (project is None or n.project == project)]
    if not notes:
        print(f"no frozen artifacts for project '{project}'")
        return 0

    binding = notproven = 0
    print(f"provenance — {project or 'all projects'}\n")
    for n in sorted(notes, key=lambda x: (str(x.type), str(x.fm.get("created")))):
        st = note_status(root, v, n, lc)
        mark = "BINDING " if st["binding"] else "advisory"
        src = st["source"] or "no source"
        print(f"{mark}  {n.stem}")
        print(f"          type={n.type}  source={src}"
              + (f"  topic={n.fm.get('topic')}" if n.fm.get("topic") else ""))
        if str(src) == "user":
            status, detail = verify_quote(root, str(n.fm.get("quote") or ""),
                                          n.fm.get("session"))
            print(f"          quote: {status} — {detail}")
        for a in st["anchors"]:
            print(f"          anchor {a['status']}: {a['detail']}")
        for b in st["banners"]:
            print(f"          ** {b}")
        binding += 1 if st["binding"] else 0
        notproven += 0 if st["binding"] else 1
    print(f"\n{binding} binding, {notproven} advisory or not in force")
    return 0


def cmd_anchor(args: argparse.Namespace) -> int:
    """Compute or refresh anchor hashes on a note.

    Refreshing is deliberately a separate, explicit act. If drift silently
    re-hashed itself the signal would erase itself the moment it fired.
    """
    from provenance import anchor_hash
    import yaml as _yaml
    root = vault_root()
    v = Vault.load(root)
    note = v.by_id.get(args.note) or v.by_stem.get(args.note)
    if not note:
        print(f"no note '{args.note}'")
        return 1

    specs = note.fm.get("anchor") or []
    if isinstance(specs, dict):
        specs = [specs]
    if not specs:
        print("no anchors on this note")
        return 1

    text = note.path.read_text(encoding="utf-8")
    changed = 0
    for spec in specs:
        got, what = anchor_hash(root, spec)
        if got is None:
            print(f"  cannot hash {what}")
            continue
        old = str(spec.get("sha") or "")
        if old == got:
            print(f"  unchanged  {what}  {got}")
            continue
        if not args.update:
            print(f"  DRIFTED    {what}  recorded={old or '(none)'}  actual={got}")
            continue
        if old:
            text = text.replace(f"sha: {old}", f"sha: {got}", 1)
        else:
            text = re.sub(r"(\n(\s+)path: " + re.escape(str(spec.get("path"))) + r"[^\n]*)",
                          r"\1\n\2sha: " + got, text, count=1)
        changed += 1
        print(f"  updated    {what}  {old or '(none)'} -> {got}")

    if changed and args.update:
        note.path.write_text(text, encoding="utf-8")
        print(f"\n{changed} anchor(s) refreshed. Say in the note why the change was "
              f"accepted — a silently re-hashed anchor records nothing.")
    return 0


def _parse_weights(spec: str | None) -> dict[str, float] | None:
    if not spec:
        return None
    out: dict[str, float] = {}
    for part in spec.split(","):
        if "=" not in part:
            raise SystemExit(f"bad weight spec '{part}' — expected key=value")
        k, v = part.split("=", 1)
        out[k.strip()] = float(v)
    return out


def cmd_weights(args: argparse.Namespace) -> int:
    from evaluator import get_weights, set_weights
    root = vault_root()
    if args.set:
        updates = _parse_weights(args.set) or {}
        new = set_weights(root, updates)
        print("updated .brain/config.yaml")
    else:
        new = get_weights(root)
    for k, v in new.items():
        print(f"  {k:10} {v}")
    if not args.set:
        print("\nchange with: brain.py weights --set hop=0.7,project=0.6")
        print("find good values with: brain.py eval sweep")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    from evaluator import add_case, load_cases, run_cases, sweep, set_weights, embed_queries
    root = vault_root()

    if args.eval_cmd == "add":
        case = add_case(root, args.query, args.expect,
                        args.project or active_project(root), args.note)
        print(f"recorded case: {case['query']}")
        print(f"  expects {len(case['expect'])} note(s)")
        print(f"  {len(load_cases(root))} case(s) total")
        return 0

    cases = load_cases(root)
    if not cases:
        print("no evaluation cases yet.")
        print("Record one when a bundle misses something you expected:")
        print('  brain.py eval add "<the question>" --expect <note-stem> [--expect ...]')
        print("\nCases should come from real misses. A set written in advance")
        print("measures whether the ranker matches whoever wrote the set.")
        return 1

    if args.eval_cmd == "list":
        for i, c in enumerate(cases, 1):
            print(f"{i}. {c['query']}")
            print(f"   expects: {', '.join(c['expect'])}")
            if c.get("note"):
                print(f"   note: {c['note']}")
        return 0

    if args.eval_cmd == "run":
        r = run_cases(root, cases, k=args.k, weight_override=_parse_weights(args.weights))
        print(f"eval — {r['cases']} case(s), k={r['k']}")
        if r["weights"]:
            print(f"  weights (override): {r['weights']}")
        print(f"  recall@{r['k']}: {r['recall_at_k']:.3f}")
        print(f"  MRR:       {r['mrr']:.3f}")
        print()
        for c in r["per_case"]:
            flag = " " if c["recall"] == 1.0 else "!"
            print(f" {flag} {c['hits']}/{c['expected']}  rr={c['rr']:.3f}  {c['query'][:70]}")
            for nid, rank in c["ranks"].items():
                if rank is None:
                    print(f"       MISSED  {nid}")
        return 0 if r["recall_at_k"] == 1.0 else 1

    if args.eval_cmd == "sweep":
        print(f"sweeping over {len(cases)} case(s) — this re-scores, it does not re-embed")
        results = sweep(root, cases, k=args.k)
        current = run_cases(root, cases, k=args.k, qvecs=embed_queries(cases))
        print(f"\ncurrent: recall@{args.k}={current['recall_at_k']:.3f}  MRR={current['mrr']:.3f}\n")
        print(f"{'MRR':>6}  {'recall':>6}   weights")
        for r in results:
            w = r["weights"]
            print(f"{r['mrr']:>6.3f}  {r['recall_at_k']:>6.3f}   "
                  + " ".join(f"{k}={v}" for k, v in w.items() if k != "cosine"))
        best = results[0]
        if args.apply:
            set_weights(root, {k: v for k, v in best["weights"].items() if k != "cosine"})
            print(f"\napplied best to .brain/config.yaml")
            print("Record why in a decision note — a weight with no rationale is a magic number.")
        else:
            print("\napply the top row with: brain.py eval sweep --apply")
        if best["mrr"] <= current["mrr"]:
            print("Note: no combination beat the current weights. They may already be fine,")
            print("or the case set may be too small to discriminate.")
        return 0

    return 1


def cmd_doctor(args: argparse.Namespace) -> int:
    """Report what is installed and what is not, and say plainly which commands
    are unavailable as a result. A missing dependency should name itself rather
    than surface later as a confusing traceback."""
    ok = True
    print(f"python           {sys.version.split()[0]}  ({sys.executable})")
    if sys.version_info < (3, 9):
        print("  ! Python 3.9 or newer is required")
        ok = False

    for mod, layer, needed_by in (
        ("yaml", "truth layer", "check, claim, transition, tally, prime, index"),
        ("numpy", "retrieval layer", "embed, query, bundle"),
        ("fastembed", "retrieval layer", "embed, query, bundle"),
    ):
        try:
            __import__(mod)
            print(f"{mod:16} installed        ({layer})")
        except ImportError:
            print(f"{mod:16} MISSING          {needed_by} will not run")
            if mod == "yaml":
                ok = False

    try:
        root = vault_root()
        print(f"vault            {root}")
        proj = active_project(root)
        print(f"active project   {proj or '(none — run: brain.py use <key>)'}")
        for name, path in (("graph", root / ".brain" / "graph.json"),
                           ("vectors", root / ".brain" / "vectors.npz"),
                           ("ledger", root / ".brain" / "transitions.jsonl")):
            print(f"{name:16} {'present' if path.exists() else 'not built yet'}")
        hp = root / ".brain" / "hashes.json"
        if hp.exists():
            try:
                print(f"embed backend    {json.loads(hp.read_text()).get('__backend__')}")
            except (json.JSONDecodeError, OSError):
                pass
    except SystemExit as exc:
        print(f"vault            {exc}")
        ok = False

    print("\ndoctor: ready" if ok else "\ndoctor: not ready — install missing requirements")
    return 0 if ok else 1


def cmd_use(args: argparse.Namespace) -> int:
    root = vault_root()
    v = Vault.load(root)
    if not v.project_hub(args.project):
        print(f"refused: no project hub with key '{args.project}'")
        return 1
    (root / ".brain" / "active").write_text(args.project + "\n", encoding="utf-8")
    print(f"active project: {args.project}")
    return 0


# ---------------------------------------------------------------- cli

def main() -> int:
    ap = argparse.ArgumentParser(prog="brain.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="validate the vault (read-only)").set_defaults(fn=cmd_check)

    p = sub.add_parser("claim", help="claim a task; refused without usable evidence")
    p.add_argument("task"); p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--actor", default="agent"); p.set_defaults(fn=cmd_claim)

    p = sub.add_parser("transition", help="move a task; reason required when leaving claimed")
    p.add_argument("task"); p.add_argument("status"); p.add_argument("--reason")
    p.add_argument("--actor", default="agent"); p.set_defaults(fn=cmd_transition)

    p = sub.add_parser("approve", help="record user approval for an L3+ task")
    p.add_argument("task"); p.add_argument("--note", required=True)
    p.add_argument("--actor", default="user"); p.set_defaults(fn=cmd_approve)

    p = sub.add_parser("tally", help="recompute supported level from artifacts")
    p.add_argument("project", nargs="?"); p.add_argument("--verbose", action="store_true")
    p.set_defaults(fn=cmd_tally)

    p = sub.add_parser("render", help="rewrite task-note statuses from the ledger")
    p.add_argument("project", nargs="?"); p.set_defaults(fn=cmd_render)

    sub.add_parser("index", help="rebuild the link graph").set_defaults(fn=cmd_index)

    p = sub.add_parser("embed", help="chunk and embed changed notes")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_embed)

    p = sub.add_parser("query", help="ranked notes with score breakdown")
    p.add_argument("query"); p.add_argument("--project"); p.add_argument("--k", type=int, default=8)
    p.add_argument("--hops", type=int, default=2); p.add_argument("--limit", type=int, default=12)
    p.set_defaults(fn=cmd_query)

    p = sub.add_parser("bundle", help="context document with manifest")
    p.add_argument("query"); p.add_argument("--project"); p.add_argument("--k", type=int, default=8)
    p.add_argument("--hops", type=int, default=2); p.add_argument("--limit", type=int, default=12)
    p.add_argument("--out"); p.set_defaults(fn=cmd_bundle)

    p = sub.add_parser("prime", help="load everything a session must start from")
    p.add_argument("project", nargs="?"); p.set_defaults(fn=cmd_prime)

    p = sub.add_parser("history", help="walk a supersession chain")
    p.add_argument("note", help="note id or filename stem")
    p.set_defaults(fn=cmd_history)

    p = sub.add_parser("provenance", help="audit origin and binding status of frozen artifacts")
    p.add_argument("--project")
    p.set_defaults(fn=cmd_provenance)

    p = sub.add_parser("anchor", help="check or refresh anchor hashes on a note")
    p.add_argument("note")
    p.add_argument("--update", action="store_true", help="write current hashes back")
    p.set_defaults(fn=cmd_anchor)

    p = sub.add_parser("weights", help="view or change retrieval weights")
    p.add_argument("--set", help="e.g. hop=0.7,project=0.6")
    p.set_defaults(fn=cmd_weights)

    p = sub.add_parser("eval", help="measure retrieval quality and tune weights")
    esub = p.add_subparsers(dest="eval_cmd", required=True)
    e = esub.add_parser("add", help="record a case from a real miss")
    e.add_argument("query")
    e.add_argument("--expect", action="append", required=True,
                   help="note id or filename stem that should have surfaced")
    e.add_argument("--project")
    e.add_argument("--note", help="why this case matters")
    esub.add_parser("list", help="show recorded cases")
    e = esub.add_parser("run", help="score the current weights")
    e.add_argument("--k", type=int, default=10)
    e.add_argument("--weights", help="try an override without saving, e.g. hop=0.7")
    e = esub.add_parser("sweep", help="search weight combinations for the best score")
    e.add_argument("--k", type=int, default=10)
    e.add_argument("--apply", action="store_true", help="write the best row to config")
    p.set_defaults(fn=cmd_eval)

    sub.add_parser("doctor", help="report dependencies and vault state").set_defaults(fn=cmd_doctor)

    p = sub.add_parser("use", help="set the active project")
    p.add_argument("project"); p.set_defaults(fn=cmd_use)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
