"""Minimal stdio client for Relate's read-only MCP server (relate serve --mcp stdio --read-only)."""
import json, os, subprocess

GRAPH = os.path.join(os.path.dirname(__file__), "..", "graph", "basiri.rl")


class RelateMCP:
    def __init__(self, database=GRAPH):
        self.p = subprocess.Popen(
            ["relate", "serve", "--mcp", "stdio", "--database", database, "--read-only"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self._id = 0
        self._call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                  "clientInfo": {"name": "relate-ves", "version": "0.1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.tools = self._call("tools/list", {})["tools"]

    def _send(self, msg):
        self.p.stdin.write(json.dumps(msg) + "\n"); self.p.stdin.flush()

    def _call(self, method, params):
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("relate MCP server closed")
            msg = json.loads(line)
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg["result"]

    def call_tool(self, name, arguments):
        """Returns (text, is_error)."""
        r = self._call("tools/call", {"name": name, "arguments": arguments})
        text = "\n".join(c.get("text", "") for c in r.get("content", []))
        return text, bool(r.get("isError"))

    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=10)
