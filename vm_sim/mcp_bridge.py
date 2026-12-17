"""Minimal stdio MCP client for the local resource-bridge server."""

import json
import subprocess
import sys


class MCPBridge:
    def __enter__(self):
        self.process = subprocess.Popen(
            [sys.executable, "-m", "vm_sim.mcp_server"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1,
        )
        self.next_id = 1
        self._request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "vm-sim", "version": "1.0.0"}})
        self._notify("notifications/initialized", {})
        return self

    def _request(self, method, params):
        request_id = self.next_id
        self.next_id += 1
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        response = json.loads(self.process.stdout.readline())
        if response.get("id") != request_id or "error" in response:
            raise RuntimeError(f"MCP request failed: {response}")
        return response["result"]

    def _notify(self, method, params):
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params}) + "\n")
        self.process.stdin.flush()

    def call_tool(self, name, arguments):
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(result["content"][0]["text"])
        return json.loads(result["content"][0]["text"])

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(timeout=3)
