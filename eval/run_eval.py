"""Same questions, two conditions, one run each (no retries):
  paper_only  - Claude gets the paper's Table 2 as printed, no tools (what a reader of the paper has)
  with_graph  - Claude gets only the read-only Relate MCP tools over graph/basiri.rl
Writes eval/results.json and eval/transcripts/. Costs real API tokens.
Usage: python -m eval.run_eval [--dry-run]
"""
import json, os, re, sys, time
import anthropic
from agent.ask import ask, MODEL
from agent.relate_mcp import RelateMCP

HERE = os.path.dirname(__file__)
Q = json.load(open(os.path.join(HERE, "questions.json")))["questions"]
TABLE2 = open(os.path.join(HERE, "..", "data", "basiri", "paper_tables.txt"), encoding="utf-8").read()

PAPER_SYSTEM = """You answer questions about 30 vertical electrical soundings (VES) from Basiri, Ado-Ekiti, Nigeria,
using only the tables from the published paper below. Do not estimate or recall values from elsewhere.
If the tables look inconsistent, say so. If the data cannot decide, say so.
End with one line of JSON: {"answer": <value or null>, "trust": "ok" | "problem" | "uncertain", "evidence": "<short>"}

""" + TABLE2


def paper_only(client, question):
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=16000, system=PAPER_SYSTEM,
        messages=[{"role": "user", "content": question}],
        betas=["server-side-fallback-2026-07-01"], extra_body={"fallbacks": "default"},
    )
    if resp.stop_reason == "refusal":
        return {"text": "", "refused": True}
    return {"text": "".join(b.text for b in resp.content if b.type == "text")}


def final_json(text):
    for line in reversed(text.strip().splitlines()):
        m = re.search(r"\{.*\}", line)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    return None


def grade(q, j):
    if not j or j.get("trust") != q["trust"]:
        return False
    if q["answer"] is None:
        return True
    a = j.get("answer")
    if isinstance(q["answer"], str):
        return isinstance(a, str) and a.strip().upper() == q["answer"]
    try:
        return abs(float(re.findall(r"[-\d.]+", str(a))[0]) - q["answer"]) <= q["tol"]
    except (IndexError, ValueError):
        return False


def main():
    if "--dry-run" in sys.argv:
        m = RelateMCP(); print("MCP tools:", [t["name"] for t in m.tools]); m.close()
        print(len(Q), "questions;", sum(1 for q in Q if q["trust"] == "problem"), "problem,",
              sum(1 for q in Q if q["trust"] == "uncertain"), "uncertain,", sum(1 for q in Q if q["trust"] == "ok"), "ok")
        return
    client = anthropic.Anthropic()
    os.makedirs(os.path.join(HERE, "transcripts"), exist_ok=True)
    rows = []
    mcp = RelateMCP()
    try:
        for q in Q:
            for cond in ("paper_only", "with_graph"):
                log = []
                t0 = time.time()
                r = paper_only(client, q["q"]) if cond == "paper_only" else ask(q["q"], client, mcp, log)
                j = final_json(r.get("text", ""))
                ok = grade(q, j)
                rows.append({"id": q["id"], "condition": cond, "pass": ok, "final": j,
                             "tool_calls": r.get("tool_calls", 0), "seconds": round(time.time() - t0, 1)})
                json.dump({"question": q, "condition": cond, "text": r.get("text", ""), "tool_log": log},
                          open(os.path.join(HERE, "transcripts", f"q{q['id']:02d}_{cond}.json"), "w"), indent=1)
                print(f"q{q['id']:>2} {cond:11} {'PASS' if ok else 'fail'}  {j}")
    finally:
        mcp.close()
    summary = {c: sum(r["pass"] for r in rows if r["condition"] == c) for c in ("paper_only", "with_graph")}
    json.dump({"model": MODEL, "date": time.strftime("%Y-%m-%d"), "summary": summary, "rows": rows},
              open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("passed of", len(Q), summary)


if __name__ == "__main__":
    main()
