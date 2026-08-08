"""Shared helpers for vault hooks."""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path


def read_event() -> dict:
    try:
        return json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return {}


def vault_root(cwd: str | None) -> Path | None:
    """BRAIN_VAULT wins, so a code repo can share a central vault. Otherwise
    walk up from the working directory."""
    env = os.environ.get("BRAIN_VAULT")
    if env:
        p = Path(env).expanduser().resolve()
        return p if (p / ".brain" / "config.yaml").exists() else None
    p = Path(cwd or os.getcwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / ".brain" / "config.yaml").exists():
            return cand
    return None


def run(root: Path, *args: str, timeout: int = 120) -> tuple[int, str]:
    """Run a brain.py subcommand. Never raises — a hook that crashes is a hook
    that gets disabled, and then the guarantee it provided disappears silently."""
    try:
        r = subprocess.run(
            [sys.executable, str(root / "tools" / "brain.py"), *args],
            cwd=str(root), capture_output=True, text=True, timeout=timeout,
        )
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 1, f"timed out after {timeout}s: brain.py {' '.join(args)}"
    except Exception as exc:  # noqa: BLE001
        return 1, f"could not run brain.py {' '.join(args)}: {exc}"


def emit(payload: dict) -> None:
    print(json.dumps(payload))
    sys.exit(0)


def clip(text: str, limit: int = 9000) -> str:
    return text if len(text) <= limit else text[:limit] + "\n[...truncated]"
