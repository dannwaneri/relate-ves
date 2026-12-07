"""Minimal stdio client for Relate's read-only MCP server (relate serve --mcp stdio --read-only)."""
import json, os, subprocess

GRAPH = os.path.join(os.path.dirname(__file__), "..", "graph", "basiri.rl")


KEEP = ("columns", "rows", "error", "notifications")


def _trim(text):
    """Keep only columns, rows, error and notifications from a read_cypher result.
    Timings, query plans and write stats are dropped: the model does not need them,
    and they are re-read on every turn. Non-JSON text (errors, schema) passes through."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text
    if not isinstance(data, dict) or "rows" not in data:
        return text
    data["notifications"] = [  # keep warnings (e.g. unknown label), drop performance tips
        {k: n.get(k) for k in ("severity", "title", "description")}
        for n in data.get("notifications") or [] if n.get("severity") != "INFORMATION"]
    out = {k: data[k] for k in KEEP if data.get(k) not in (None, [], {})}
    out.setdefault("rows", [])
    return json.dumps(out, separators=(",", ":"))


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
        return _trim(text), bool(r.get("isError"))

    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=10)
