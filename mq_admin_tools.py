"""Guarded local IBM MQ queue administration helpers.

Queue creation is disabled by default and restricted to an explicit allow-list.
This adapter uses runmqsc and therefore only supports queue managers accessible
locally to the installed IBM MQ server runtime (not arbitrary remote clients).
"""
from __future__ import annotations
import json
import re
import subprocess
from typing import Any

QUEUE_NAME_RE = re.compile(r"^[A-Za-z0-9_.%/]+$")

def create_local_queue(qmgr: str, queue_name: str, *, enabled: bool = False, allowed_queues: list[str] | None = None, max_depth: int = 5000) -> dict[str, Any]:
    if not enabled:
        return {"success": False, "status": "DISABLED", "error": "Queue creation is disabled in configuration."}
    if not qmgr or not queue_name or not QUEUE_NAME_RE.fullmatch(qmgr) or not QUEUE_NAME_RE.fullmatch(queue_name):
        return {"success": False, "status": "BLOCKED", "error": "Invalid queue manager or queue name."}
    if queue_name not in (allowed_queues or []):
        return {"success": False, "status": "BLOCKED", "error": "Queue is not in self-healing allow-list."}
    if max_depth < 1 or max_depth > 100000:
        return {"success": False, "status": "BLOCKED", "error": "Queue max depth is outside configured safe bounds."}
    # DEFINE QLOCAL is idempotent only when queue already exists; check first via DISPLAY.
    commands = f"DISPLAY QLOCAL('{queue_name}')\nDEFINE QLOCAL('{queue_name}') DEFPSIST(YES) MAXDEPTH({max_depth})\nEND\n"
    try:
        p = subprocess.run(["runmqsc", qmgr], input=commands, capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return {"success": False, "status": "UNAVAILABLE", "error": "runmqsc was not found. Install/use the IBM MQ server tools on this machine."}
    except Exception as exc:
        return {"success": False, "status": "ERROR", "error": str(exc)}
    output = (p.stdout or "") + (p.stderr or "")
    # Existing queue: do not try to redefine. Newly created queue must be proven by command output.
    if "AMQ8146" in output or "already exists" in output.lower():
        return {"success": True, "status": "EXISTS", "qmgr": qmgr, "queue": queue_name, "output": output[-2000:]}
    if p.returncode == 0 and "AMQ8006" in output:
        return {"success": True, "status": "CREATED", "qmgr": qmgr, "queue": queue_name, "output": output[-2000:]}
    return {"success": False, "status": "FAILED", "returnCode": p.returncode, "output": output[-2000:]}
