#!/usr/bin/env python3
"""
install.py — install the Context Ledger into a folder.

Idempotent: existing files are never overwritten unless --force is given, so
running this against a folder that already has a CLAUDE.md will not destroy it.
That matters because the most likely second use of this script is on a repo the
user has already customised.

Usage:
    python install.py --target DIR --project KEY --name "Project name"
                      [--mode standalone|linked] [--vault PATH]
                      [--hooks/--no-hooks] [--para] [--force]
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PARA = ["00-Inbox", "10-Projects", "20-Areas", "30-Resources", "40-Archive"]


ID_LINE = re.compile(r"^id:\s*(\d{14})\s*$", re.M)
_taken: set[str] = set()


def load_taken(vault: Path) -> None:
    """Ids already present in the vault. Monotonicity within one process is not
    enough — two installer runs in the same second collide too, and ids are
    second-granular by design."""
    for p in vault.rglob("*.md"):
        try:
            m = ID_LINE.search(p.read_text(encoding="utf-8")[:600])
        except OSError:
            continue
        if m:
            _taken.add(m.group(1))


def stamp() -> tuple[str, str]:
    now = datetime.datetime.now().replace(microsecond=0)
    while now.strftime("%Y%m%d%H%M%S") in _taken:
        now += datetime.timedelta(seconds=1)
    sid = now.strftime("%Y%m%d%H%M%S")
    _taken.add(sid)
    return sid, now.strftime("%Y-%m-%dT%H:%M:%S")


def put(src: Path, dst: Path, force: bool, log: list[str]) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and not force:
        log.append(f"  kept (already exists)  {dst}")
        return
    shutil.copy2(src, dst)
    log.append(f"  wrote                  {dst}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--project", required=True, help="short key, e.g. gujarat-dsvt")
    ap.add_argument("--name", default=None, help="human-readable project name")
    ap.add_argument("--mode", choices=["standalone", "linked"], default="standalone")
    ap.add_argument("--vault", default=None, help="central vault path, for --mode linked")
    ap.add_argument("--hooks", dest="hooks", action="store_true", default=True)
    ap.add_argument("--no-hooks", dest="hooks", action="store_false")
    ap.add_argument("--para", action="store_true", help="create the PARA folders")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    target = Path(args.target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    key = args.project
    name = args.name or key

    if args.mode == "linked":
        if not args.vault:
            print("--mode linked requires --vault PATH")
            return 1
        vault = Path(args.vault).expanduser().resolve()
        if not (vault / ".brain" / "config.yaml").exists():
            print(f"no vault at {vault} — install it standalone there first")
            return 1
    else:
        vault = target

    # --- machinery -------------------------------------------------------
    if args.mode == "standalone":
        for f in sorted((ASSETS / "tools").glob("*.py")):
            put(f, target / "tools" / f.name, args.force, log)
        for f in sorted((ASSETS / "templates").glob("*.md")):
            put(f, target / "templates" / f.name, args.force, log)
        put(ASSETS / "config.yaml", target / ".brain" / "config.yaml", args.force, log)
        put(ASSETS / "gitignore", target / ".gitignore", args.force, log)
        put(ASSETS / "requirements.txt", target / "requirements.txt", args.force, log)
        put(ASSETS / "README.md", target / "README.md", args.force, log)
        (target / ".brain" / "runs").mkdir(parents=True, exist_ok=True)
        if args.para:
            for d in PARA:
                (target / d).mkdir(exist_ok=True)
                log.append(f"  folder                 {target / d}")

    put(ASSETS / "CLAUDE.md", target / "CLAUDE.md", args.force, log)
    for f in sorted((ASSETS / "claude" / "commands").glob("*.md")):
        put(f, target / ".claude" / "commands" / f.name, args.force, log)

    if args.hooks:
        for f in sorted((ASSETS / "claude" / "hooks").glob("*.py")):
            dst = target / ".claude" / "hooks" / f.name
            put(f, dst, args.force, log)
            try:
                os.chmod(dst, 0o755)
            except OSError:
                pass
        settings_path = target / ".claude" / "settings.json"
        new_settings = json.loads((ASSETS / "claude" / "settings.json").read_text())
        if settings_path.exists() and not args.force:
            try:
                existing = json.loads(settings_path.read_text())
            except json.JSONDecodeError:
                existing = {}
            existing.setdefault("hooks", {})
            for event, entries in new_settings["hooks"].items():
                existing["hooks"].setdefault(event, [])
                have = json.dumps(existing["hooks"][event])
                for entry in entries:
                    if "brain" not in have and "hooks/" not in have:
                        existing["hooks"][event].append(entry)
            settings_path.write_text(json.dumps(existing, indent=2))
            log.append(f"  merged hooks into      {settings_path}")
        else:
            settings_path.parent.mkdir(parents=True, exist_ok=True)
            settings_path.write_text(json.dumps(new_settings, indent=2))
            log.append(f"  wrote                  {settings_path}")

    if args.mode == "linked":
        # Goes in settings.json rather than a dotenv file, because Claude Code
        # loads settings automatically and a file nothing sources would leave
        # the hooks silently pointing at the wrong vault.
        settings_path = target / ".claude" / "settings.json"
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
        except json.JSONDecodeError:
            settings = {}
        settings.setdefault("env", {})["BRAIN_VAULT"] = str(vault)
        settings_path.write_text(json.dumps(settings, indent=2))
        log.append(f"  BRAIN_VAULT in         {settings_path}")

    # --- project notes ---------------------------------------------------
    load_taken(vault)
    proj_dir = vault / "10-Projects" / key
    proj_dir.mkdir(parents=True, exist_ok=True)

    hub = proj_dir / f"hub-{key}.md"
    hid, hiso = stamp()
    if not hub.exists() or args.force:
        hub.write_text(
            f"---\nid: {hid}\ntype: project\nkey: {key}\nproject: {key}\nstate: active\n"
            f"created: {hiso}\nupdated: {hiso}\naliases: []\ntags: []\nup: null\n---\n\n"
            f"# {name}\n\n## What this is\n\nOne paragraph. What this project is for, and what "
            f"\"finished\" would mean.\n\n## Task note\n\n[[tasks-{key}]]\n\n"
            f"## Frozen artifacts\n\nLoaded unconditionally at every session start.\n\n"
            f"### Blueprints\n\n### Decisions\n\n### Designs\n\n"
            f"## Index notes\n\nCheck these before creating anything new.\n\n## Open questions\n",
            encoding="utf-8")
        log.append(f"  wrote                  {hub}")
    else:
        log.append(f"  kept (already exists)  {hub}")

    tasks = proj_dir / f"tasks-{key}.md"
    tid, tiso = stamp()
    if not tasks.exists() or args.force:
        tasks.write_text(
            f"---\nid: {tid}\ntype: task\nproject: {key}\ncreated: {tiso}\nupdated: {tiso}\n"
            f"aliases: []\ntags: []\nup: \"[[hub-{key}]]\"\n---\n\n"
            f"# Tasks — {key}\n\nOne task note per project. Never create a second one.\n"
            f"Status of claimed and verified tasks is written by tools/brain.py, not by hand.\n\n"
            f"## Working state\n\nAppended at task boundaries: what was assumed, what was "
            f"skipped, what is unverified.\n\n## Archive\n\nVerified and dropped tasks move here. "
            f"Moved, never deleted — ledger entries reference these ids forever.\n",
            encoding="utf-8")
        log.append(f"  wrote                  {tasks}")
    else:
        log.append(f"  kept (already exists)  {tasks}")

    practice_src = ASSETS / "practice.md"
    practice_dst = vault / "30-Resources" / "Context Ledger in Practice - Setup, Habits and Pitfalls.md"
    if practice_src.exists() and (not practice_dst.exists() or args.force):
        pid, piso = stamp()
        text = practice_src.read_text(encoding="utf-8")
        body = text.split("---\n\n", 1)[1] if "---\n\n" in text else text
        # The conceptual write-ups are not shipped with the installer, so their
        # wikilinks would dangle in every fresh vault. Plain text instead —
        # a broken link on day one teaches you to ignore the link checker.
        body = (body.replace("[[Context Retrieval for Agents - Index]]",
                             "the Context Retrieval write-up")
                    .replace("[[Verification-Gated Agent Work - Index]]",
                             "the Verification-Gated Agent Work write-up"))
        practice_dst.parent.mkdir(parents=True, exist_ok=True)
        practice_dst.write_text(
            f"---\nid: {pid}\ntype: documentation\nproject: {key}\n"
            f"created: {piso}\nupdated: {piso}\naliases: []\ntags: [practice]\n"
            f'up: "[[hub-{key}]]"\n---\n\n' + body, encoding="utf-8")
        log.append(f"  wrote                  {practice_dst}")

    (vault / ".brain").mkdir(parents=True, exist_ok=True)
    (vault / ".brain" / "active").write_text(key + "\n", encoding="utf-8")
    log.append(f"  active project         {key}")

    print(f"Installed into {target}  (mode: {args.mode}, vault: {vault})\n")
    print("\n".join(log))
    print("\nNext:")
    print(f"  cd {target}")
    if args.mode == "standalone":
        print("  pip install -r requirements.txt      # add --break-system-packages on macOS system python")
        print("  python tools/brain.py doctor         # confirms deps and vault state")
        print("  python tools/brain.py check")
        print("  python tools/brain.py index && python tools/brain.py embed")
    else:
        print(f"  python {vault}/tools/brain.py doctor   # BRAIN_VAULT is set in .claude/settings.json")
        print(f"  python {vault}/tools/brain.py check")
    print("\nThe first `embed` downloads a ~50MB model. If that fails, everything")
    print("except embed/query/bundle still works — the truth layer needs only pyyaml.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
