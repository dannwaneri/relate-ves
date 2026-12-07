"""Ask a question about the Basiri survey. Claude answers only through Relate's read-only MCP tools.

Usage: python -m agent.ask "Can I trust the depth to basement at VES 24?"
Credentials: `ant auth login`, or set ANTHROPIC_API_KEY.
"""
import json, sys
import anthropic
from agent.relate_mcp import RelateMCP

MODEL = "claude-opus-5-5"
MAX_TOOL_CALLS = 8          # bounded: no loop-until-done

SYSTEM = """You answer questions about 30 vertical electrical soundings (VES) from Basiri, Ado-Ekiti, Nigeria.
The only source of facts is a Relate graph you query with read-only Cypher. In it:
- (:Station)-[:MEASURED]->(:Reading {ab2, rho_a, used_by_file_models})  field readings
- (:Station)-[:HAS_MODEL]->(:Model {source:'file'|'paper', label, layers, rms_percent, ...})-[:LAYER]->(:Layer {n, rho, thickness, bottom_depth})
  'file' = the authors' WinResist model file; 'paper' = the model as printed in the paper's Table 2
  (paper models also have printed_label and printed_depths, the depths exactly as printed).
- (paper Model)-[:PRINTED_FROM]->(file Model)
- rms_percent is the misfit of a model against the field readings (lower fits better).
Rules:
- Every number and label you state must come from a query result. Never estimate or recall one.
- When the paper and the file disagree, say so, give both values, and say which one fits the field readings.
- When two models fit about equally well, say the data cannot decide between them.
- Name the station, models and values that your answer rests on.
- Use get_schema first if you are unsure of property names.
End with one line of JSON: {"answer": <value or null>, "trust": "ok" | "problem" | "uncertain", "evidence": "<short>"}"""


def mcp_tools_for_claude(mcp):
    return [{"name": t["name"], "description": t.get("description", ""), "input_schema": t["inputSchema"]}
            for t in mcp.tools]


def ask(question, client=None, mcp=None, log=None):
    client = client or anthropic.Anthropic()
    own = mcp is None
    mcp = mcp or RelateMCP()
    messages = [{"role": "user", "content": question}]
    calls = 0
    try:
        while True:
            resp = client.beta.messages.create(
                model=MODEL, max_tokens=16000, system=SYSTEM, messages=messages,
                tools=mcp_tools_for_claude(mcp),
                betas=["server-side-fallback-2026-07-01"], extra_body={"fallbacks": "default"},
            )
            messages.append({"role": "assistant", "content": resp.content})
            if resp.stop_reason == "refusal":
                return {"text": "", "refused": True, "tool_calls": calls}
            uses = [b for b in resp.content if b.type == "tool_use"]
            if resp.stop_reason != "tool_use" or not uses:
                text = "".join(b.text for b in resp.content if b.type == "text")
                return {"text": text, "tool_calls": calls}
            results = []
            for u in uses:
                calls += 1
                if calls > MAX_TOOL_CALLS:
                    out, err = f"Tool call limit ({MAX_TOOL_CALLS}) reached. Answer now from what you have.", True
                else:
                    out, err = mcp.call_tool(u.name, u.input)
                if log is not None:
                    log.append({"tool": u.name, "input": u.input, "output": out[:2000], "error": err})
                results.append({"type": "tool_result", "tool_use_id": u.id, "content": out[:20000], "is_error": err})
            messages.append({"role": "user", "content": results})
            if calls > MAX_TOOL_CALLS + 1:
                return {"text": "", "tool_calls": calls, "stopped": "tool limit"}
    finally:
        if own:
            mcp.close()


if __name__ == "__main__":
    log = []
    r = ask(" ".join(sys.argv[1:]) or "Can I trust the curve type of VES 20?", log=log)
    for step in log:
        print(f"--- {step['tool']}: {json.dumps(step['input'])}\n{step['output'][:600]}")
    print("=== answer\n" + r["text"])
