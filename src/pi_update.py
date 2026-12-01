"""One-click Raspberry Pi update from the laptop's admin page: runs scripts/deploy_to_pi.ps1 -UpdateOnly in the background.

Laptop only (Windows + the deploy script present). The Pi address comes from the laptop's own PI_URL setting, never
from the request, and only one update runs at a time. The admin page polls status() for the log.
"""

from __future__ import annotations

import os
import re
import subprocess
import threading
from datetime import datetime
from urllib.parse import urlparse

from src import config

SCRIPT = config.ROOT_DIR / "scripts" / "deploy_to_pi.ps1"
LOG = config.ROOT_DIR / "outputs" / "pi_update.log"
_lock = threading.Lock()
_state: dict = {"proc": None, "started_at": None, "finished_at": None, "host": None}


def pi_host() -> str | None:
    host = urlparse(config.PI_URL).hostname if config.PI_URL else None
    return host if host and re.fullmatch(r"[A-Za-z0-9.\-]+", host) else None


def available() -> tuple[bool, str]:
    if os.name != "nt" or not SCRIPT.exists():
        return (
            False,
            "Pi updates run from the Windows laptop that has scripts/deploy_to_pi.ps1.",
        )
    if not pi_host():
        return (
            False,
            "Set PI_URL (for example http://192.168.1.20:8000) in the laptop's .env first.",
        )
    return True, ""


def start() -> dict:
    ok, why = available()
    if not ok:
        return {"started": False, "error": why}
    with _lock:
        proc = _state["proc"]
        if proc is not None and proc.poll() is None:
            return {"started": False, "error": "An update is already running."}
        LOG.parent.mkdir(parents=True, exist_ok=True)
        log = open(LOG, "w", encoding="utf-8")  # noqa: SIM115 - handed to the child process, closed by the OS on exit
        _state.update(
            proc=subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(SCRIPT),
                    "-PiHost",
                    pi_host(),
                    "-UpdateOnly",
                ],
                cwd=str(config.ROOT_DIR),
                stdout=log,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ),
            started_at=datetime.now().astimezone().isoformat(timespec="seconds"),
            finished_at=None,
            host=pi_host(),
        )
    return {"started": True} | status()


def status() -> dict:
    proc = _state["proc"]
    running = proc is not None and proc.poll() is None
    if proc is not None and not running and _state["finished_at"] is None:
        _state["finished_at"] = (
            datetime.now().astimezone().isoformat(timespec="seconds")
        )
    try:
        lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    tail = [re.sub(r"\x1b\[[0-9;]*m", "", ln) for ln in lines if ln.strip()][-25:]
    code = None if proc is None or running else proc.returncode
    ok, why = available()
    return {
        "available": ok,
        "reason": why or None,
        "running": running,
        "host": _state["host"] or pi_host(),
        "started_at": _state["started_at"],
        "finished_at": _state["finished_at"],
        "exit_code": code,
        "passed": code == 0 and any("ALL CHECKS PASSED" in ln for ln in tail),
        "log": tail,
    }
