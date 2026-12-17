"""Tiny MCP stdio server exposing only the container-local heuristic writer."""

from __future__ import annotations

import json
import sys

from .heuristic_system import write_artifacts


def respond(message: dict) -> dict | None:
    method = message.get("method")
    request_id = message.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {
            "protocolVersion": message.get("params", {}).get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}}, "serverInfo": {"name": "vm-sim-resource-bridge", "version": "1.0.0"},
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": [{
            "name": "apply_recommendation", "description": "Write inert VM-SIM plan files inside the container artifact volume.",
            "inputSchema": {"type": "object", "required": ["telemetry", "prediction", "policy", "artifact_dir"],
                "properties": {"telemetry": {"type": "object"}, "prediction": {"type": "object"},
                    "policy": {"type": "object"}, "artifact_dir": {"type": "string"}}},
        }]}}
    if method == "tools/call":
        params = message.get("params", {})
        try:
            if params.get("name") != "apply_recommendation":
                raise ValueError("Unknown VM-SIM tool.")
            result = write_artifacts(params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": json.dumps(result)}], "isError": False}}
        except Exception as exc:  # Return tool errors through the MCP response.
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True}}
    if request_id is not None:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}
    return None


def main() -> None:
    for line in sys.stdin:
        try:
            reply = respond(json.loads(line))
            if reply is not None:
                sys.stdout.write(json.dumps(reply) + "\n")
                sys.stdout.flush()
        except (json.JSONDecodeError, TypeError):
            continue


if __name__ == "__main__":
    main()
