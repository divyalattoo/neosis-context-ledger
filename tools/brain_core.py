"""
brain_core.py — shared vault model: notes, task items, config, ledger.

Kept separate so indexer, embedder, retriever and the CLI all read the vault
the same way. Divergent parsers would eventually disagree about what a note
says, and the ledger's authority depends on everything agreeing.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

try:
    import yaml
except ImportError:
    sys.exit("brain requires PyYAML.  pip install pyyaml")


LEVELS = ["none", "L0", "L1", "L2", "L3", "L4"]


def level_rank(lv: str | None) -> int:
    if not lv:
        return 0
    return LEVELS.index(lv) if lv in LEVELS else 0


def now_iso() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def now_id() -> str:
    return datetime.datetime.now().strftime("%Y%m%d%H%M%S")


def vault_root(start: Path | None = None) -> Path:
    """Find the vault.

    Standalone mode: walk up from the working directory for .brain/config.yaml.
    Linked mode: BRAIN_VAULT points at a central vault, so several code repos
    can share one ledger and one set of frozen artifacts. The env var wins,
    because a repo that opts into a shared vault should not silently fall back
    to a local one it happens to contain.
    """
    env = os.environ.get("BRAIN_VAULT")
    if env:
        p = Path(env).expanduser().resolve()
        if (p / ".brain" / "config.yaml").exists():
            return p
        sys.exit(f"BRAIN_VAULT is set to '{env}' but there is no .brain/config.yaml there.")
    p = (start or Path.cwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / ".brain" / "config.yaml").exists():
            return cand
    sys.exit("Not inside a vault: no .brain/config.yaml in this or any parent "
             "directory, and BRAIN_VAULT is not set.")


def load_config(root: Path) -> dict:
    with open(root / ".brain" / "config.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# ---------------------------------------------------------------- parsing

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.S)
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")
TASK_HEAD_RE = re.compile(r"^\s*-\s*\[[ xX]\]\s*(\S+)\s*::\s*(.*?)\s*$")
TASK_FIELD_RE = re.compile(r"^\s+([a-z_]+):\s*(.*?)\s*$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
ID_RE = re.compile(r"^\d{14}$")
TASKID_RE = re.compile(r"^(\d{14})-(\d+)$")


def _normalize(val: Any) -> Any:
    """YAML turns bare timestamps into datetime objects. Render them back to
    the ISO form the schema specifies, so validation sees what the file says
    rather than Python's repr of it."""
    if isinstance(val, datetime.datetime):
        return val.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(val, datetime.date):
        return val.strftime("%Y-%m-%d")
    if isinstance(val, dict):
        return {k: _normalize(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_normalize(v) for v in val]
    return val


def parse_note(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        return {"__parse_error__": str(exc)}, text[m.end():]
    if not isinstance(fm, dict):
        return {"__parse_error__": "frontmatter is not a mapping"}, text[m.end():]
    return _normalize(fm), text[m.end():]


SKIP_DIRS = {".git", ".brain", ".obsidian", "templates", "tools", "__pycache__", ".claude"}
SKIP_FILES = {"CLAUDE.md", "CLAUDE.local.md", "README.md"}


def iter_notes(root: Path, exclude_paths: Iterable[str] = ()) -> Iterable[Path]:
    """Walk the vault's notes.

    `exclude_paths` comes from config and covers markdown that lives in the vault
    without being a note — vendored documentation, a packaged skill, anything with
    its own frontmatter conventions. Validating those against the note schema
    produces noise, and noise is what teaches people to stop reading the checker.
    """
    prefixes = tuple(str(x).strip("/") for x in exclude_paths if str(x).strip())
    for p in root.rglob("*.md"):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.name in SKIP_FILES:
            continue
        if prefixes and rel.as_posix().startswith(prefixes):
            continue
        yield p


@dataclass
class Note:
    path: Path
    fm: dict
    body: str

    @property
    def id(self) -> str | None:
        v = self.fm.get("id")
        return str(v) if v is not None else None

    @property
    def type(self) -> str | None:
        return self.fm.get("type")

    @property
    def project(self) -> str | None:
        return self.fm.get("project")

    @property
    def stem(self) -> str:
        return self.path.stem


@dataclass
class TaskItem:
    tid: str
    description: str
    fields: dict
    line_no: int
    note: Path

    def get(self, key: str, default: Any = None) -> Any:
        v = self.fields.get(key, default)
        if v in ("", "null", "None"):
            return default
        return v

    def as_list(self, key: str) -> list[str]:
        v = self.get(key)
        if v is None:
            return []
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        s = str(v).strip()
        if s.startswith("[") and s.endswith("]"):
            s = s[1:-1]
        return [x.strip().strip("\"'") for x in s.split(",") if x.strip()]


def parse_task_items(path: Path, body: str) -> list[TaskItem]:
    items: list[TaskItem] = []
    current: TaskItem | None = None
    for i, line in enumerate(body.splitlines(), start=1):
        head = TASK_HEAD_RE.match(line)
        if head:
            current = TaskItem(head.group(1), head.group(2), {}, i, path)
            items.append(current)
            continue
        if current is not None:
            fld = TASK_FIELD_RE.match(line)
            if fld:
                current.fields[fld.group(1)] = fld.group(2)
                continue
            if line.strip():
                current = None
    return items


# ---------------------------------------------------------------- ledger

class Ledger:
    """Append-only. The authoritative record of task state.

    Status text inside a task note is a rendered view of this file and is never
    trusted over it — otherwise an edit could manufacture the state the ledger
    exists to protect.
    """

    def __init__(self, root: Path):
        self.path = root / ".brain" / "transitions.jsonl"
        self.entries: list[dict] = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line:
                    self.entries.append(json.loads(line))

    def append(self, entry: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.entries.append(entry)

    def for_task(self, tid: str) -> list[dict]:
        return [e for e in self.entries if e.get("task") == tid]

    def status(self, tid: str) -> str | None:
        hist = [e for e in self.for_task(tid) if e.get("kind") == "transition"]
        return hist[-1]["to"] if hist else None

    def approved(self, tid: str) -> dict | None:
        appr = [e for e in self.for_task(tid) if e.get("kind") == "approval"]
        return appr[-1] if appr else None


# ---------------------------------------------------------------- vault

@dataclass
class Vault:
    root: Path
    cfg: dict
    notes: list[Note] = field(default_factory=list)
    by_id: dict[str, Note] = field(default_factory=dict)
    by_stem: dict[str, Note] = field(default_factory=dict)

    @classmethod
    def load(cls, root: Path) -> "Vault":
        v = cls(root=root, cfg=load_config(root))
        excl = (v.cfg.get("check", {}) or {}).get("exclude_paths") or []
        for p in iter_notes(root, excl):
            fm, body = parse_note(p)
            n = Note(p, fm, body)
            v.notes.append(n)
            if n.id:
                v.by_id.setdefault(n.id, n)
            v.by_stem.setdefault(p.stem, n)
        return v

    def of_type(self, t: str) -> list[Note]:
        return [n for n in self.notes if n.type == t]

    def project_hub(self, key: str) -> Note | None:
        return next((n for n in self.of_type("project") if n.fm.get("key") == key), None)

    def task_note(self, project: str) -> Note | None:
        return next((n for n in self.of_type("task") if n.project == project), None)

    def frozen_for(self, project: str) -> list[Note]:
        """Blueprints, decisions and designs. Loaded unconditionally at priming,
        never retrieved by relevance — if it can be missed by a similarity
        score, it will be."""
        return [n for n in self.notes
                if n.project == project and n.type in ("blueprint", "decision", "design")]


def active_project(root: Path, cwd: Path | None = None) -> str | None:
    """Infer the active project from the working directory, falling back to
    .brain/active when the cwd is ambiguous."""
    cwd = (cwd or Path.cwd()).resolve()
    try:
        rel = cwd.relative_to(root)
        parts = rel.parts
        if len(parts) >= 2 and parts[0] == load_config(root)["folders"]["projects"]:
            v = Vault.load(root)
            hub = next((n for n in v.of_type("project")
                        if n.path.parent.name == parts[1]), None)
            if hub:
                return str(hub.fm.get("key"))
            return parts[1]
    except ValueError:
        pass
    marker = root / ".brain" / "active"
    if marker.exists():
        val = marker.read_text(encoding="utf-8").strip()
        return val or None
    return None
