"""Simulated telemetry -> ML prediction -> local RAG -> MCP -> heuristic flow."""

from __future__ import annotations

import json
from pathlib import Path

from .rag import retrieve_policy
from .telemetry import sample_telemetry
from .model import predict_transfer
from .mcp_bridge import MCPBridge


def run_simulation(artifact_dir: Path) -> dict:
    telemetry = sample_telemetry()
    prediction = predict_transfer(telemetry)
    policy = retrieve_policy("headroom thirsty vm safe placement", Path("/opt/vm-sim/policies"))
    request = {
        "telemetry": telemetry,
        "prediction": prediction,
        "policy": policy,
        "artifact_dir": str(artifact_dir),
    }
    with MCPBridge() as mcp:
        result = mcp.call_tool("apply_recommendation", request)
    return {"telemetry": telemetry, "prediction": prediction, "retrieved_policy": policy, "mcp_result": result}
