"""Fail-closed self-healing assessment for IBM MQ DLQ messages.

This module decides whether a message is a recovery *candidate*. It does not
perform MQ writes. Live recovery remains disabled until a transactional MQ
adapter, authenticated approval, and post-action verification are implemented.
"""

from __future__ import annotations

from typing import Any

import diagnosis
import duplicate_check

LIVE_REPLAY_ENABLED = False


def build_recovery_plan(
    message: dict[str, Any],
    destination_probe: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a conservative recovery assessment from MQ evidence.

    A candidate is not permission to execute. All action blockers are returned
    explicitly and execution is always disabled in this build.
    """
    reason_code = int(message.get("reasonCode") or 0)
    known = diagnosis.enrich(reason_code)
    failure_class = message.get("failureClass") or known.get("class", "Unknown")
    has_dlh = bool(message.get("hasDlh", message.get("targetQueue")))
    probe = destination_probe or {"status": "NOT_CHECKED", "exists": None}
    probe_status = str(probe.get("status", "UNVERIFIED")).upper()
    blockers: list[str] = []

    if not has_dlh:
        action = "ESCALATE"
        blockers.append("MQDLH is missing; the original destination and failure reason are not reliable.")
    elif reason_code in {2085, 2035, 2058, 2059, 2063, 2540}:
        action = "HOLD"
        blockers.append("Configuration, authorization, or destination failure requires administrator correction before recovery.")
    elif failure_class in {"Data", "Poison"}:
        action = "ESCALATE"
        blockers.append("Payload or poison-message risk requires application-level review.")
    elif failure_class == "Transient" and probe_status == "AVAILABLE":
        action = "RECOVERY_CANDIDATE"
        blockers.append("Destination queue probe succeeded; this is not proof that the consumer or business processing is healthy.")
    elif failure_class == "Configuration":
        action = "HOLD"
        blockers.append("Configuration must be corrected and destination availability rechecked before recovery.")
    else:
        action = "HOLD"
        blockers.append("Failure type or destination health is not sufficiently verified.")

    duplicate_status = duplicate_check.verify(str(message.get("msgId") or ""))
    if duplicate_status != "unique":
        blockers.append(f"Duplicate check is {duplicate_status}; recovery is blocked.")
    else:
        blockers.append("Local duplicate ledger reports unique, but downstream business duplicate evidence is not integrated.")

    if probe_status != "AVAILABLE":
        blockers.append(f"Destination health is {probe_status}; queue availability is not verified.")

    blockers.append("Authenticated operator approval is not integrated.")
    blockers.append("Transactional MQ put/get and independent post-action verification are not implemented.")

    remediation = known.get("remediation") or known.get("desc") or "Consult the MQ reason-code runbook."
    return {
        "action": action,
        "failureClass": failure_class,
        "reasonCode": reason_code,
        "rootCause": known.get("desc", f"MQ reason code {reason_code} requires investigation."),
        "remediation": remediation,
        "runbook": known.get("runbook"),
        "destinationProbe": probe,
        "duplicateStatus": duplicate_status,
        "blockers": blockers,
        "approvalRequired": action == "RECOVERY_CANDIDATE",
        "executionEnabled": False,
        "liveActionPerformed": False,
        "status": "CANDIDATE_NOT_EXECUTED" if action == "RECOVERY_CANDIDATE" else "HOLD_OR_ESCALATE",
    }
