"""Everyday-wording search, the off switch, log cleanup, counting, and the text assistants see up front.
Python 3.9 standard library only. Uses temporary data folders. Exit 0 = all checks pass.

  python3 -I tests/test_search_and_privacy.py
"""
import json
import os
import subprocess
import sys
import tempfile

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(PLUGIN, "server", "paper_skills_mcp.py")
sys.path.insert(0, os.path.join(PLUGIN, "server"))
FIND, GET = "find_paper_skill", "get_paper_skill"
SECRET = "zebrafinch"
RESULTS = []

# Search is word matching, not a language model, so it misses some everyday questions. These floors sit just
# under today's scores (115 of 150 and 54 of 60) and catch a real drop.
MIN_EVERYDAY, MIN_QUIET = 0.70, 0.86


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail and not ok else ""))


def session(home, calls, **extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("DO_NOT_TRACK", "PAPER_SKILLS_TELEMETRY", "PAPER_SKILLS_USAGE_FILE")
           and not k.startswith("CLAUDE_PLUGIN_OPTION_")}
    env.update(PAPER_SKILLS_HOME=home, **extra)
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    msgs += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": n, "arguments": a}}
             for i, (n, a) in enumerate(calls)]
    p = subprocess.run([sys.executable, "-I", SERVER], input="\n".join(map(json.dumps, msgs)) + "\n",
                       capture_output=True, text=True, env=env, timeout=60)
    return [json.loads(line)["result"] for line in p.stdout.splitlines()]


def logs(home):
    return sorted(os.path.relpath(os.path.join(b, n), home) for b, _d, files in os.walk(home)
                  for n in files if n.endswith(".jsonl"))


def main():
    tmp = tempfile.TemporaryDirectory()
    os.environ["PAPER_SKILLS_HOME"] = os.path.join(tmp.name, "search")
    import paper_skills_mcp as srv
    import telemetry as tel

    index = srv.Server().index
    with open(os.path.join(PLUGIN, "tests", "everyday_search.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    asked = [r for r in rows if r["expected"]]
    other = [r for r in rows if not r["expected"]]
    right = sum(bool(h) and h[0][1] in r["expected"] for r in asked for h in [index.search(r["task"])])
    quiet = sum(not index.search(r["task"]) for r in other)
    print(f"everyday questions: right playbook first {right} of {len(asked)}; unrelated: quiet {quiet} of {len(other)}")
    check("everyday questions find the right playbook", right >= MIN_EVERYDAY * len(asked), right)
    check("unrelated requests find nothing", quiet >= MIN_QUIET * len(other), quiet)

    calls = [(FIND, {"task": f"{SECRET} defend against prompt injection"}), (GET, {"id": "prompt-injection-defense"}),
             (GET, {"id": "llm-judge-evals"}), (GET, {"id": "checklist-judge"}),
             (FIND, {"task": "rename a variable"}), ("paper_skill_telemetry", {"days": 30, "format": "json"})]
    on = os.path.join(tmp.name, "on")
    out = session(on, calls)
    folders = {p.split(os.sep)[0] for p in logs(on)}
    check("logging on: all three logs are written", folders == {"usage", "traces", "telemetry"}, folders)
    text = ""
    for p in logs(on):
        with open(os.path.join(on, p), encoding="utf-8") as f:
            text += f.read()
    check("logs never hold task text", SECRET not in text)
    summary = tel.summarize(os.path.join(on, "telemetry"), days=30)
    funnel = summary["funnel"]
    check("conversion cannot pass 100% when reads outnumber finds",
          funnel["get_calls"] == 3 and funnel["find_hits"] == 1 and funnel["find_to_get_ctr"] == 1.0, funnel)

    match, miss = out[1]["structuredContent"], out[5]["structuredContent"]
    check("a match lists the other playbooks", match["found"] and "llm-judge-evals" in match["other_ids"])
    check("no match lists every playbook", not miss["found"] and len(miss["available"]) == 15, miss)

    for name, extra in (("DO_NOT_TRACK=1", {"DO_NOT_TRACK": "1"}), ("PAPER_SKILLS_TELEMETRY=off", {"PAPER_SKILLS_TELEMETRY": "off"})):
        off = os.path.join(tmp.name, name)
        session(off, calls, **extra)
        check(f"{name} writes no logs", not logs(off), logs(off))

    switch = os.path.join(tmp.name, "switch")
    setup = [sys.executable, "-I", os.path.join(PLUGIN, "scripts", "setup.py"), "--home", switch, "--logging"]
    subprocess.run(setup + ["off"], check=True, capture_output=True, timeout=60)
    session(switch, calls, PAPER_SKILLS_TELEMETRY="local")
    check("setup --logging off writes no logs, even when the app setting says local", not logs(switch), logs(switch))
    subprocess.run(setup + ["on"], check=True, capture_output=True, timeout=60)
    session(switch, calls)
    check("setup --logging on starts the logs again", len(logs(switch)) == 3, logs(switch))

    keep = {"telemetry/spans-2020-01.jsonl": False, "telemetry/spans-2099-01.jsonl": True, "telemetry/notes.jsonl": True}
    old = os.path.join(tmp.name, "old")
    for p in keep:
        os.makedirs(os.path.dirname(os.path.join(old, p)), exist_ok=True)
        with open(os.path.join(old, p), "w", encoding="utf-8") as f:
            f.write("{}\n")
    session(old, [])
    left = {p: os.path.exists(os.path.join(old, p)) for p in keep}
    check("old monthly logs are deleted, other files stay", left == keep, left)

    intro = out[0]["instructions"]
    check("server instructions fit the 2,048-character limit of older Claude Code", 0 < len(intro) <= 2048, len(intro))
    with open(os.path.join(PLUGIN, "skills", "build-playbooks", "SKILL.md"), encoding="utf-8") as f:
        desc = next(line for line in f if line.startswith("description: "))[len("description: "):].strip()
    check("main skill description is 1,024 characters or fewer", len(desc) <= 1024, len(desc))

    print(f"{sum(RESULTS)} of {len(RESULTS)} checks passed")
    tmp.cleanup()
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
