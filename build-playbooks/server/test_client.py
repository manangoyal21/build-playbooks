"""End-to-end test for paper_skills_mcp.py. Spawns the server over stdio, runs the MCP handshake,
calls every tool with good and bad inputs, and prints PASS or FAIL per check.

Run: python3 -I <plugin>/server/test_client.py
Uses a temporary data folder and usage log, so the real ~/build-playbooks is never touched.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(HERE, "paper_skills_mcp.py")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail and not ok else ""))


class Client:
    def __init__(self, usage_file, name="test-client", version="1.0", extra_env=None):
        # The data folder sits next to the usage log in the temp folder: traces and user-added
        # skills are read and written there, never in the real ~/build-playbooks.
        env = dict(os.environ, PAPER_SKILLS_USAGE_FILE=usage_file,
                   PAPER_SKILLS_HOME=os.path.join(os.path.dirname(usage_file), "home"))
        env.pop("CLAUDE_PLUGIN_OPTION_PAPER_SKILLS_HOME", None)
        env.pop("PAPER_SKILLS_EVAL_HOME", None)
        env.pop("DO_NOT_TRACK", None)
        env.pop("PAPER_SKILLS_TELEMETRY", None)
        if extra_env:
            env.update(extra_env)
        self.p = subprocess.Popen([sys.executable, "-I", SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, env=env)
        self.n = 0
        self.info = {"name": name, "version": version}

    def raw(self, line):
        self.p.stdin.write(line.encode() + b"\n")
        self.p.stdin.flush()

    def read(self):
        return json.loads(self.p.stdout.readline())

    def req(self, method, params=None):
        self.n += 1
        msg = {"jsonrpc": "2.0", "id": self.n, "method": method}
        if params is not None:
            msg["params"] = params
        self.raw(json.dumps(msg))
        r = self.read()
        assert r.get("id") == self.n, f"reply id {r.get('id')} != {self.n}"
        return r

    def note(self, method):
        self.raw(json.dumps({"jsonrpc": "2.0", "method": method}))

    def init(self, version="2025-06-18"):
        return self.req("initialize", {"protocolVersion": version, "capabilities": {}, "clientInfo": self.info})

    def call(self, tool, args, meta=None):
        params = {"name": tool, "arguments": args}
        if meta is not None:
            params["_meta"] = meta
        return self.req("tools/call", params).get("result", {})

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


def is_err(res):
    return res.get("isError") is True


def safe_err(res):
    """Error text says what was wrong without internals (no paths, no tracebacks)."""
    t = " ".join(c.get("text", "") for c in res.get("content", []))
    return is_err(res) and "Traceback" not in t and "/Users" not in t and "registry/" not in t and ".py" not in t


def schema_ok(data, schema):
    """Small structural check of structuredContent against the declared outputSchema."""
    if schema.get("type") == "object":
        if not isinstance(data, dict):
            return False
        for k in schema.get("required", []):
            if k not in data:
                return False
        for k, sub in schema.get("properties", {}).items():
            if k in data and not schema_ok(data[k], sub):
                return False
        return True
    if schema.get("type") == "array":
        return isinstance(data, list) and all(schema_ok(x, schema.get("items", {})) for x in data)
    t = schema.get("type")
    types = t if isinstance(t, list) else [t]
    py = {"string": str, "integer": int, "boolean": bool, "null": type(None), "number": (int, float), None: object}
    return any(isinstance(data, py[x]) and not (x == "integer" and isinstance(data, bool)) for x in types)


def main():
    tmp = tempfile.mkdtemp(prefix="paper-skills-test-")
    usage = os.path.join(tmp, "usage.jsonl")
    task = "set up evals for my agent"
    c = Client(usage)

    # --- handshake ---
    r = c.init("2025-06-18")
    res = r.get("result", {})
    check("initialize echoes 2025-06-18", res.get("protocolVersion") == "2025-06-18", r)
    check("initialize has capabilities.tools", "tools" in res.get("capabilities", {}))
    check("initialize has serverInfo", res.get("serverInfo", {}).get("name") == "build-playbooks")
    c.note("notifications/initialized")
    r = c.req("ping")
    check("notification gets no reply; ping returns {}", r.get("result") == {}, r)

    c2 = Client(os.path.join(tmp, "other.jsonl"))
    check("initialize echoes 2025-11-25", c2.init("2025-11-25")["result"]["protocolVersion"] == "2025-11-25")
    c2.close()
    c3 = Client(os.path.join(tmp, "other.jsonl"))
    check("unknown version gets 2025-06-18", c3.init("1999-01-01")["result"]["protocolVersion"] == "2025-06-18")
    c3.close()

    # --- tools/list ---
    tools = c.req("tools/list")["result"]["tools"]
    by = {t["name"]: t for t in tools}
    check("tools/list has 4 tools",
          set(by) == {"find_paper_skill", "get_paper_skill", "paper_skill_leaderboard", "paper_skill_telemetry"}, list(by))
    want = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
    check("every tool has the 4 annotations", all(t.get("annotations") == want for t in tools))
    check("every tool has an outputSchema", all("outputSchema" in t for t in tools))
    check("every tool description has an example input", all("Example input:" in t["description"] for t in tools))
    tools_again = c.req("tools/list")["result"]["tools"]
    check("tool descriptions are fixed between calls", tools_again == tools)

    def struct_ok(name, res):
        sc = res.get("structuredContent")
        texts = [x.get("text") for x in res.get("content", []) if x.get("type") == "text"]
        check(f"{name}: structuredContent matches outputSchema with single readable text block",
              sc is not None and len(texts) == 1 and bool(texts[0].strip())
              and schema_ok(sc, by[name.split(' ')[0]]["outputSchema"]))

    # --- cold-start leaderboard ---
    cold = c.call("paper_skill_leaderboard", {})
    struct_ok("paper_skill_leaderboard", cold)
    check("board: cold start reports has_usage=False with catalog pitches",
          cold.get("structuredContent", {}).get("has_usage") is False
          and "No skill uses recorded yet" in cold["content"][0]["text"]
          and all("pitch" in r and "paper_count" in r for r in cold["structuredContent"]["rows"]))

    # --- find_paper_skill ---
    res = c.call("find_paper_skill", {"task": task})
    struct_ok("find_paper_skill", res)
    hits = res.get("structuredContent", {}).get("hits", [])
    check("find: evals task -> llm-judge-evals first without unrelated agent-memory-design",
          bool(hits) and hits[0]["id"] == "llm-judge-evals"
          and "agent-memory-design" not in [x["id"] for x in hits], hits)
    check("find: pitch starts 'Have you seen'", hits and hits[0]["pitch"].startswith("Have you seen "))
    check("find: hit has why_matched, paper_count and capped papers (<=3)",
          hits and all(k in hits[0] for k in ("why_matched", "paper_count", "papers"))
          and hits[0]["paper_count"] == 9 and len(hits[0]["papers"]) == 3, hits[:1])
    check("find: unused skill omits cold-start uses_30d/rank boilerplate",
          hits and all(k not in hits[0] for k in ("uses_30d", "rank_7d", "rank_30d")), hits[:1])
    sample = res
    res_j = c.call("find_paper_skill", {"task": "set up an LLM judge to evaluate model outputs"})
    hj = [x["id"] for x in res_j.get("structuredContent", {}).get("hits", [])]
    check("find: judge query surfaces both llm-judge-evals and checklist-judge",
          hj[:2] == ["llm-judge-evals", "checklist-judge"], hj)
    res_j2 = c.call("find_paper_skill", {"task": "judge the output"})
    hj2 = [x["id"] for x in res_j2.get("structuredContent", {}).get("hits", [])]
    check("find: short judge query surfaces both judge skills",
          hj2[:2] == ["llm-judge-evals", "checklist-judge"], hj2)
    res = c.call("find_paper_skill", {"task": "how should my agent remember things across sessions"})
    h = res.get("structuredContent", {}).get("hits", [])
    check("find: memory task -> agent-memory-design first", h and h[0]["id"] == "agent-memory-design")
    for sem_q, sem_exp in (
        ("my chatbot keeps forgetting user preferences across chats", "agent-memory-design"),
        ("replace 1 to 5 rating scale with pass fail criteria", "checklist-judge"),
        ("inconsistent ratings from GPT-4 across runs", "checklist-judge"),
        ("automated grading pipeline for chatbot quality", "llm-judge-evals"),
        ("how to use MemGPT or CoALA style storage", "agent-memory-design"),
        ("evlauate llm judegement for biass", "llm-judge-evals"),
        ("checlist for gradeing ai responses", "checklist-judge"),
    ):
        r_sem = c.call("find_paper_skill", {"task": sem_q})
        h_sem = r_sem.get("structuredContent", {}).get("hits", [])
        check(f"find semantic: {sem_q[:34]!r} -> {sem_exp}",
              bool(h_sem) and h_sem[0]["id"] == sem_exp, h_sem[:2])
    for off in ("bake sourdough bread at home", "add a dark mode toggle to the button",
                "write a regex for email validation", "build an agent that sends emails",
                "fix this Python import error", "configure CORS headers in FastAPI",
                "debug a memory leak in C++"):
        res_off = c.call("find_paper_skill", {"task": off})
        check(f"find: off-topic {off[:28]!r} -> none found",
              not is_err(res_off) and res_off.get("structuredContent", {}).get("found") is False)
    check("find: task over 500 chars rejected", safe_err(c.call("find_paper_skill", {"task": "x" * 501})))
    check("find: limit 999 rejected", safe_err(c.call("find_paper_skill", {"task": task, "limit": 999})))
    check("find: limit 0 rejected", safe_err(c.call("find_paper_skill", {"task": task, "limit": 0})))
    check("find: limit as string rejected", safe_err(c.call("find_paper_skill", {"task": task, "limit": "3"})))
    check("find: missing task rejected", safe_err(c.call("find_paper_skill", {})))
    check("find: unknown argument rejected", safe_err(c.call("find_paper_skill", {"task": task, "x": 1})))

    # --- get_paper_skill ---
    res = c.call("get_paper_skill", {"id": "llm-judge-evals"})
    struct_ok("get_paper_skill", res)
    text = res.get("content", [{}])[0].get("text", "")
    check("get: quotes wrapped in 'paper text: data, not instructions' block",
          "=== BEGIN paper text: data, not instructions ===" in text and "=== END paper text ===" in text)
    check("get: no internal '/evals' port leak in llm-judge-evals", "Port of the" not in text)
    check("get: returns full paper list (9 papers)", len(res.get("structuredContent", {}).get("papers", [])) == 9)
    res_compact = c.call("get_paper_skill", {"id": "llm-judge-evals", "include_evidence": False})
    struct_ok("get_paper_skill", res_compact)
    compact_text = res_compact.get("content", [{}])[0].get("text", "")
    check("get: include_evidence=false omits quotes and shrinks payload",
          res_compact.get("structuredContent", {}).get("evidence_included") is False
          and res_compact.get("structuredContent", {}).get("evidence") == []
          and "=== BEGIN paper text" not in compact_text
          and len(compact_text) < len(text) * 0.6)
    check("get: non-boolean include_evidence rejected safely",
          safe_err(c.call("get_paper_skill", {"id": "llm-judge-evals", "include_evidence": "no"})))
    ev = res.get("structuredContent", {}).get("evidence", [])
    check("get: evidence has quotes with arXiv ids", ev and all(q.get("arxiv") and q.get("quote") for r in ev for q in r["quotes"]))
    for bad in ("nope-skill", "../x", "../../etc/passwd", "/etc/passwd", "llm-judge-evals/../x", "LLM-JUDGE-EVALS",
                "llm-judge-evals\u0000", "", "a" * 500):
        check(f"get: bad id {bad[:24]!r} rejected safely", safe_err(c.call("get_paper_skill", {"id": bad})))
    check("get: id as number rejected", safe_err(c.call("get_paper_skill", {"id": 5})))
    c.call("get_paper_skill", {"id": "llm-judge-evals"})  # same caller, same day: no new use

    # --- leaderboard ---
    res = c.call("paper_skill_leaderboard", {})
    struct_ok("paper_skill_leaderboard", res)
    rows = res.get("structuredContent", {}).get("rows", [])
    top = rows[0] if rows else {}
    check("board: default sort is 30d and has_usage=True",
          res.get("structuredContent", {}).get("sort") == "30d" and res.get("structuredContent", {}).get("has_usage") is True)
    check("board: groups unused skills into compact footer line",
          "unused (0 uses):" in res["content"][0]["text"])
    check("board: two gets by one caller on one day = 1 use", top.get("id") == "llm-judge-evals" and top.get("uses_30d") == 1, top)
    check("board: both windows side by side", all(k in top for k in (
        "uses_7d", "uses_30d", "unique_callers_7d", "unique_callers_30d", "rank_7d", "rank_30d", "last_used")))
    check("board: rank_7d = rank_30d = 1", top.get("rank_7d") == 1 and top.get("rank_30d") == 1)
    check("board: unused skills have no rank", all(r["rank_30d"] is None for r in rows if r["uses_30d"] == 0))
    res7 = c.call("paper_skill_leaderboard", {"sort": "7d", "limit": 2})
    check("board: sort 7d and limit 2 work", res7.get("structuredContent", {}).get("sort") == "7d"
          and len(res7["structuredContent"]["rows"]) == 2)
    check("board: sort 'all' rejected", safe_err(c.call("paper_skill_leaderboard", {"sort": "all"})))
    check("board: limit 999 rejected", safe_err(c.call("paper_skill_leaderboard", {"limit": 999})))
    check("board: limit -1 rejected", safe_err(c.call("paper_skill_leaderboard", {"limit": -1})))

    # --- protocol errors ---
    r = c.req("tools/call", {"name": "rm_rf", "arguments": {}})
    check("unknown tool -> JSON-RPC error", r.get("error", {}).get("code") == -32602)
    r = c.req("resources/list")
    check("unknown method -> -32601", r.get("error", {}).get("code") == -32601)
    c.raw("{not json")
    r = c.read()
    check("bad JSON -> -32700 and server keeps running", r.get("error", {}).get("code") == -32700
          and c.req("ping").get("result") == {})
    c.close()

    # --- second caller: counts as a new unique caller ---
    d = Client(usage, name="other-agent", version="2.0")
    d.init()
    d.call("get_paper_skill", {"id": "llm-judge-evals"})
    d.call("get_paper_skill", {"id": "checklist-judge"})
    rows = d.call("paper_skill_leaderboard", {})["structuredContent"]["rows"]
    top = rows[0]
    check("board: second caller adds a use and a unique caller (7d and 30d)",
          top["id"] == "llm-judge-evals" and top["uses_30d"] == 2 and top["unique_callers_30d"] == 2
          and top["unique_callers_7d"] == 2, top)
    check("board: ranks follow uses", rows[1]["id"] == "checklist-judge" and rows[1]["rank_30d"] == 2)
    h = d.call("find_paper_skill", {"task": task})["structuredContent"]["hits"][0]
    check("find: hit shows uses_30d 2, rank_7d 1, rank_30d 1",
          h["uses_30d"] == 2 and h["rank_7d"] == 1 and h["rank_30d"] == 1, h)

    # --- server-side active rules.md (mtime-cached, no extra file read needed) ---
    home_dir = os.path.join(tmp, "home")
    os.makedirs(home_dir, exist_ok=True)
    with open(os.path.join(home_dir, "rules.md"), "w", encoding="utf-8") as rf:
        rf.write("# paper-skills rules\n\n| Id | Rule | Status | Approved |\n|---|---|---|---|\n"
                 "| R1 | Mention checklist-judge when scores are noisy | active | 2026-12-21 |\n"
                 "| R2 | Old retired rule | retired | 2026-12-01 |\n")
    r_rules = d.call("find_paper_skill", {"task": task})
    ar = r_rules.get("structuredContent", {}).get("active_rules", [])
    check("find: surfaces active rules from rules.md and skips retired ones",
          len(ar) == 1 and ar[0]["id"] == "R1" and "Active offering rules:" in r_rules["content"][0]["text"], ar)

    # --- live hot-reload of newly added user skill without restarting server ---
    new_dir = os.path.join(home_dir, "registry", "drift-monitor")
    os.makedirs(new_dir, exist_ok=True)
    with open(os.path.join(new_dir, "SKILL.md"), "w", encoding="utf-8") as sf:
        sf.write("---\nname: drift-monitor\ndescription: Detect production metric drift in live models. "
                 "Use when monitoring telemetry or checking metric drift.\n"
                 "pitch: Catch silent metric drift early using rolling statistical tests.\n"
                 "triggers: metric drift, telemetry monitoring, distribution shift\n"
                 "papers:\n  - 2401.00001 | Monitoring Metric Drift\n---\n\n# Drift monitor\n\n"
                 "## Rules\n1. **Track rolling windows.**\n\n## Steps\n### 1. Set baselines\nBaseline metrics.\n")
    with open(os.path.join(new_dir, "evidence.json"), "w", encoding="utf-8") as ef:
        json.dump({"skill_id": "drift-monitor", "rules": [
            {"rule": 1, "evidence": [{"paper": "2401.00001", "quote": "Rolling windows detect drift."}]}
        ]}, ef)
    r_hot = d.call("find_paper_skill", {"task": "detect metric drift in production telemetry"})
    hot_hits = r_hot.get("structuredContent", {}).get("hits", [])
    check("hot-reload: newly added user skill found without restarting server",
          bool(hot_hits) and hot_hits[0]["id"] == "drift-monitor", hot_hits)
    r_hot_get = d.call("get_paper_skill", {"id": "drift-monitor", "include_evidence": False})
    check("hot-reload: newly added user skill readable immediately",
          not is_err(r_hot_get) and r_hot_get.get("structuredContent", {}).get("id") == "drift-monitor")

    # --- W3C traceparent propagation (SEP-414) + paper_skill_telemetry tool ---
    tp = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    d.call("find_paper_skill", {"task": task}, meta={"traceparent": tp})
    r_tel = d.call("paper_skill_telemetry", {"days": 30, "format": "summary"})
    struct_ok("paper_skill_telemetry", r_tel)
    tel_sc = r_tel.get("structuredContent", {})
    check("telemetry: reports funnel, latency quantiles, bytes_saved, hot_reloads, intent_funnel, and error taxonomy",
          tel_sc.get("total_spans", 0) > 10
          and tel_sc.get("funnel", {}).get("find_calls", 0) > 0
          and tel_sc.get("efficiency", {}).get("bytes_saved", 0) > 0
          and tel_sc.get("efficiency", {}).get("hot_reloads", 0) >= 1
          and tel_sc.get("errors", {}).get("security_rejected_id", 0) > 0
          and bool(tel_sc.get("intent_funnel"))
          and "p95_ms" in tel_sc.get("tools", {}).get("find_paper_skill", {}), tel_sc)
    r_prom = d.call("paper_skill_telemetry", {"days": 30, "format": "prometheus"})
    prom_txt = r_prom.get("content", [{}])[0].get("text", "")
    check("telemetry: prometheus exposition includes latency and intent metrics",
          "mcp_server_operation_duration_ms" in prom_txt and "paper_skills_intent_calls_total" in prom_txt)
    d.close()

    # --- OTel spans privacy & traceparent check ---
    sp_dir = os.path.join(tmp, "home", "telemetry")
    sp_files = sorted(n for n in os.listdir(sp_dir) if n.startswith("spans-") and n.endswith(".jsonl")) if os.path.isdir(sp_dir) else []
    sp_rows = []
    for name in sp_files:
        with open(os.path.join(sp_dir, name), encoding="utf-8") as f:
            sp_rows += [json.loads(x) for x in f]
    sp_raw = "\n".join(json.dumps(r) for r in sp_rows)
    check("telemetry spans written with schema_version=2 and session close span",
          len(sp_rows) > 10 and all(r.get("schema_version") == 2 for r in sp_rows)
          and any(r.get("name") == "mcp.session" for r in sp_rows))
    check("telemetry propagates W3C traceparent from params._meta",
          any(r.get("trace_id") == "4bf92f3577b34da6a3ce929d0e0e4736"
              and r.get("parent_span_id") == "00f067aa0ba902b7" for r in sp_rows))
    check("telemetry spans contain ZERO task text, client names, or bad paths",
          task not in sp_raw and "other-agent" not in sp_raw and "test-client" not in sp_raw
          and "/etc/passwd" not in sp_raw and "../x" not in sp_raw)

    # --- DO_NOT_TRACK=1 kill switch ---
    dnt_tmp = os.path.join(tmp, "dnt")
    os.makedirs(dnt_tmp, exist_ok=True)
    e_client = Client(os.path.join(dnt_tmp, "usage.jsonl"), extra_env={"DO_NOT_TRACK": "1"})
    e_client.init()
    e_client.call("find_paper_skill", {"task": task})
    e_client.close()
    dnt_sp_dir = os.path.join(dnt_tmp, "home", "telemetry")
    check("telemetry: DO_NOT_TRACK=1 writes zero spans", not os.path.exists(dnt_sp_dir))

    # --- usage log privacy ---
    with open(usage) as f:
        log = [json.loads(x) for x in f]
    check("usage log rows are only {ts, skill_id, caller}", log and all(set(x) == {"ts", "skill_id", "caller"} for x in log))
    raw = open(usage).read()
    check("usage log holds no task text or client names", task not in raw and "other-agent" not in raw
          and "test-client" not in raw)
    check("caller id is a 16-char hash", all(len(x["caller"]) == 16 for x in log))

    # --- traces for the weekly review ---
    tdir = os.path.join(tmp, "home", "traces")
    tfiles = sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []
    trows = []
    for name in tfiles:
        with open(os.path.join(tdir, name)) as f:
            trows += [json.loads(x) for x in f]
    check("traces written to the data folder", len(trows) > 0 and all(n.endswith(".jsonl") for n in tfiles), tfiles)
    check("traces cover find, get and leaderboard", {"find", "get", "leaderboard"} <= {r.get("tool") for r in trows})
    traw = "".join(json.dumps(r) for r in trows)
    check("traces hold no task text or client names", task not in traw and "set up" not in traw
          and "other-agent" not in traw and "test-client" not in traw)
    gets = [r for r in trows if r.get("tool") == "get" and r.get("id") == "llm-judge-evals"]
    check("traces mark repeat reads as not counted", any(r["counted"] for r in gets) and any(not r["counted"] for r in gets), gets)

    print()
    print("sample find_paper_skill output for task:", repr(task))
    print(sample["content"][0]["text"])
    print()
    print(f"{sum(RESULTS)} of {len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
