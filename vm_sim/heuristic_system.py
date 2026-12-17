"""Writes inert, reviewable command artifacts inside the container volume."""

from __future__ import annotations

import json
import os
from pathlib import Path


def write_artifacts(request: dict) -> dict:
    if os.environ.get("VM_SIM_CONTAINER") != "1":
        raise RuntimeError("Refusing to write artifacts outside the VM-SIM container.")
    output = Path(request["artifact_dir"]).resolve()
    allowed = Path("/var/lib/vm-sim/artifacts").resolve()
    if output != allowed:
        raise RuntimeError("Artifact destination must be /var/lib/vm-sim/artifacts inside Docker.")
    output.mkdir(parents=True, exist_ok=True)
    prediction = request["prediction"]
    action = prediction.get("action", "hold")
    summary = f"{action}: {prediction.get('source_vm', 'none')} -> {prediction.get('target_vm', 'none')}"
    # These files only print a simulation summary; they do not connect to or alter host VMs.
    bat = output / "vm_sim_plan.bat"
    bat.write_text("@echo off\r\necho VM-SIM simulation plan\r\necho " + summary + "\r\n", encoding="utf-8")
    command = output / "vm_sim_plan.command"
    command.write_text("#!/bin/sh\necho 'VM-SIM simulation plan'\necho " + repr(summary) + "\n", encoding="utf-8")
    command.chmod(0o755)
    report = output / "latest_plan.json"
    report.write_text(json.dumps({"summary": summary, "prediction": prediction}, indent=2) + "\n", encoding="utf-8")
    return {"status": "written", "summary": summary, "artifacts": [str(bat), str(command), str(report)]}
