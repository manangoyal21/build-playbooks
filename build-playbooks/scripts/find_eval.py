"""Score find_paper_skill on test cases, offline. No model call, no network, nothing written.

Each case file is JSON lines: {"task": "...", "expected": "<skill id>", ["<id>", "<id>"] or null, "note": "..."}.
A case passes when the top hit is the expected id or one of them, or when expected is null and nothing is found.

  python3 -I scripts/find_eval.py ~/build-playbooks/cases/dev.jsonl ~/build-playbooks/cases/heldout.jsonl
  python3 -I scripts/find_eval.py --strict FILE...     # exit 1 if any case fails (used by tests)
"""
import argparse
import json
import os
import sys
import time

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PLUGIN, "server"))
import paper_skills_mcp as srv  # noqa: E402


def load_cases(path):
    rows = []
    with open(os.path.expanduser(path), encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                print(f"skip {os.path.basename(path)} line {n}: not JSON")
                continue
            if not isinstance(r, dict) or not isinstance(r.get("task"), str) or not r["task"].strip():
                print(f"skip {os.path.basename(path)} line {n}: needs a task")
                continue
            rows.append(r)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="show scores and matched signals per case")
    a = ap.parse_args(argv)
    t0 = time.perf_counter()
    server = srv.Server()
    init_ms = (time.perf_counter() - t0) * 1000
    total = passed = 0
    q_start = time.perf_counter()
    for path in a.files:
        cases = load_cases(path)
        ok_here = 0
        for r in cases:
            hits = server.index.search(r["task"][:srv.MAX_TASK])
            top = hits[0][1] if hits else None
            want = r.get("expected")
            ok = top in want if isinstance(want, list) else top == want
            ok_here += ok
            detail = ""
            if a.verbose or not ok:
                top2 = [(round(sc, 2), sid, why[:4]) for sc, sid, why in hits[:2]]
                detail = f"  {top2}"
            print(f"{'PASS' if ok else 'FAIL'} expected {(' or '.join(want) if isinstance(want, list) else want) or 'none'}, got {top or 'none'}: {r['task'][:70]}{detail}")
        print(f"{os.path.basename(path)}: {ok_here} of {len(cases)} passed")
        total += len(cases)
        passed += ok_here
    elapsed_ms = (time.perf_counter() - q_start) * 1000
    avg_ms = elapsed_ms / total if total else 0.0
    print(f"total: {passed} of {total} passed (init {init_ms:.2f} ms, avg {avg_ms:.2f} ms/query)")
    return 1 if a.strict and passed != total else 0


if __name__ == "__main__":
    sys.exit(main())
