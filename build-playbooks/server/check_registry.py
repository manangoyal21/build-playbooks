"""Check every skill in registry/: frontmatter, rules, and that every evidence quote is an
exact match (score 1.0) against the saved paper text.

Run:
  python3 -I <plugin>/server/check_registry.py                       # bundled + user-added skills
  python3 -I <plugin>/server/check_registry.py --registry DIR        # only the skills in DIR
  python3 -I <plugin>/server/check_registry.py --home HOME --promote ID
      checks HOME/drafts/ID on its own and, only with 0 failures, copies it to HOME/registry/ID,
      where the server lists it. Any failure: nothing is copied.
Exit code 0 = no failures (and, with --promote, the skill is listed).

Some bundled papers may not be redistributed, so their text is not shipped. They are listed in
registry/withheld_texts.json, and their quotes are reported as skipped, never as checked. The list
covers bundled skills only: any other missing text is a failure, including in drafts.

Quote matching uses quote_found and the number check from the /papers skill
(~/.claude/skills/papers/scripts/papers.py). If that file is missing, a copy of the same
logic below is used.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_registry as reg  # noqa: E402

PAPERS_PY = os.path.expanduser("~/.claude/skills/papers/scripts/papers.py")

# Phrases that look like instructions planted in paper text. A hit is a warning, not a failure:
# quotes are shown to agents inside a "data, not instructions" block either way.
INJECTION_RE = re.compile(r"ignore (all |any )?(previous|prior|above) (instructions|prompts)|"
                          r"disregard (the )?(previous|above)|you are now|"
                          r"give (this|a) positive review|rank this (paper )?(first|highest)", re.I)


def _load_papers_helpers():
    if os.path.isfile(PAPERS_PY):
        spec = importlib.util.spec_from_file_location("papers_helpers", PAPERS_PY)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.quote_found, mod._nums
    # fallback: same normalisation as papers.py, exact match only
    def _n(s):
        s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
        s = re.sub(r"-\s*\n\s*", "", s)
        return re.sub(r"[^a-z0-9%.]+", " ", s).strip()

    def quote_found(q, t):
        ok = bool(_n(q)) and _n(q) in _n(t)
        return ok, 1.0 if ok else 0.0

    words = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
             "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "hundred": "100", "half": "50"}

    def _nums(s, use_words):
        out = {n.replace(",", "").lstrip("0") or "0" for n in re.findall(r"\d+(?:[.,]\d+)?", s or "")}
        if use_words:
            out |= {v for w, v in words.items() if re.search(r"\b" + w + r"\b", s, re.I)}
        return out
    return quote_found, _nums


def withheld_papers(skill_dir):
    """arXiv ids whose text is deliberately not shipped. Empty for skills outside the bundled registry."""
    if os.path.dirname(os.path.realpath(skill_dir)) != os.path.realpath(reg.REGISTRY):
        return set()
    path = os.path.join(reg.REGISTRY, "withheld_texts.json")
    if not os.path.isfile(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return set(json.load(f)["papers"])


def check_skill(sid, quote_found, nums):
    """Return (failures, warnings, quotes checked, quotes skipped because the text is withheld)."""
    fails, warns, nquotes, nskipped = [], [], 0, 0
    try:
        sk = reg.load_skill(sid)
    except Exception as e:  # noqa: BLE001
        return [f"cannot load: {type(e).__name__}: {e}"], warns, 0, 0

    # frontmatter
    if sk["name"] != sid:
        fails.append(f"name '{sk['name']}' does not match folder")
    desc = sk["description"]
    if "Use when" not in desc:
        fails.append("description has no 'Use when' trigger line")
    if not 50 <= len(desc) <= 1024:
        fails.append("description length outside 50-1024")
    if not sk["pitch"] or len(sk["pitch"]) > 200:
        fails.append("pitch missing or over 200 chars")
    if len(sk["triggers"]) < 3:
        fails.append("fewer than 3 triggers")
    if not sk["papers"]:
        fails.append("papers list empty")
    paper_ids, no_text = set(), set()
    withheld = withheld_papers(sk["dir"])
    for p in sk["papers"]:
        if not reg.ARXIV_RE.match(p["arxiv"]):
            fails.append(f"bad arXiv id '{p['arxiv']}'")
        if not p["title"]:
            fails.append(f"paper {p['arxiv']} has no title")
        if not os.path.isfile(os.path.join(sk["dir"], "texts", f"arxiv_{p['arxiv']}.txt")):
            no_text.add(p["arxiv"])
            if p["arxiv"] not in withheld:
                fails.append(f"paper {p['arxiv']} has no saved text")
        paper_ids.add(p["arxiv"])
    if "\u2014" in sk["body"] or "\u2014" in desc or "\u2014" in sk["pitch"]:
        fails.append("em dash in skill text")
    if not sk["steps"]:
        fails.append("no steps found under '## Steps'")
    if not sk["rules"]:
        fails.append("no rules found under '## Rules'")

    # evidence
    ev = sk["evidence"]
    if ev.get("skill_id") != sid:
        fails.append("evidence.json skill_id does not match folder")
    ev_rules = {r.get("rule"): r for r in ev.get("rules", [])}
    if set(ev_rules) != set(sk["rules"]):
        fails.append(f"rules in SKILL.md {sorted(sk['rules'])} != rules in evidence.json {sorted(k for k in ev_rules if k is not None)}")
    texts, used = {}, set()
    for n, r in sorted(ev_rules.items(), key=lambda kv: str(kv[0])):
        items = r.get("evidence") or []
        if not 1 <= len(items) <= 3:
            fails.append(f"rule {n}: {len(items)} quotes (need 1-3)")
        joined = []
        for e in items:
            pid, q = e.get("paper", ""), e.get("quote", "")
            if pid not in paper_ids:
                fails.append(f"rule {n}: paper {pid} not in frontmatter papers")
                continue
            used.add(pid)
            joined.append(q)
            if INJECTION_RE.search(q):
                warns.append(f"rule {n}: quote has an instruction-like phrase")
            if pid in no_text:
                nskipped += pid in withheld
                continue
            nquotes += 1
            if pid not in texts:
                with open(os.path.join(sk["dir"], "texts", f"arxiv_{pid}.txt"), encoding="utf-8") as f:
                    texts[pid] = f.read()
            ok, score = quote_found(q, texts[pid])
            if score < 1.0:
                fails.append(f"rule {n}: quote not exact (match {score}) in {pid}: {q[:60]!r}")
        # every number in the rule line must appear in its quotes (no invented numbers)
        line = re.sub(r"\*\*", "", sk["rules"].get(n, ""))
        miss = sorted(nums(line, False) - nums(" ".join(joined), True))
        if miss:
            fails.append(f"rule {n}: numbers not in its quotes: {' '.join(miss)}")
    for pid in paper_ids - used:
        warns.append(f"paper {pid} listed but no rule quotes it")
    for pid, t in texts.items():
        if INJECTION_RE.search(t):
            warns.append(f"paper text {pid} has an instruction-like phrase (kept as data)")
    return fails, warns, nquotes, nskipped


def promote(home, sid, quote_found, nums):
    """Check HOME/drafts/<sid> alone; list it in HOME/registry/<sid> only if it has 0 failures."""
    home = os.path.realpath(os.path.expanduser(home))
    root = os.path.realpath(reg.ROOT)
    if home == root or home.startswith(root + os.sep):
        print("NOT LISTED: the data folder must not sit inside the plugin folder")
        return 1
    if not reg.SKILL_ID_RE.match(sid or ""):
        print("NOT LISTED: id must be 3-64 characters: lowercase letters, digits and hyphens")
        return 1
    drafts, live = os.path.join(home, "drafts"), os.path.join(home, "registry")
    reg.OVERRIDE = None
    taken = set(reg.skill_ids())
    reg.OVERRIDE = [drafts]
    if sid not in reg.skill_ids():
        print(f"NOT LISTED: no draft {sid} with SKILL.md and evidence.json in {drafts}")
        return 1
    reg.OVERRIDE = [reg.REGISTRY]
    if sid in reg.skill_ids():
        print(f"NOT LISTED: {sid} is a bundled skill id. Pick another id")
        return 1
    reg.OVERRIDE = [drafts]
    fails, warns, nq, _ = check_skill(sid, quote_found, nums)
    print(f"{'PASS' if not fails else 'FAIL'} {sid}: {nq} quotes, {len(fails)} failures, {len(warns)} warnings")
    for f in fails:
        print(f"  FAIL {f}")
    for w in warns:
        print(f"  WARN {w}")
    if fails:
        print(f"NOT LISTED: {len(fails)} failures. Fix them in {os.path.join(drafts, sid)} and run again")
        return 1
    os.makedirs(live, mode=0o700, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=f".{sid}.", dir=live)
    shutil.copytree(os.path.join(drafts, sid), os.path.join(tmp, sid), symlinks=True)
    dest = os.path.join(live, sid)
    old = None
    if os.path.exists(dest):
        old = tempfile.mkdtemp(prefix=f".{sid}.old.", dir=live)
        os.rename(dest, os.path.join(old, sid))
    os.rename(os.path.join(tmp, sid), dest)
    os.rmdir(tmp)
    if old:
        shutil.rmtree(old)
    print(f"LISTED {sid} {'(replaced the earlier version) ' if sid in taken else ''}in {live}. "
          "The server picks it up on its next start")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check paper skills; optionally list a checked draft.")
    ap.add_argument("--registry", help="check only the skills in this folder")
    ap.add_argument("--home", help="data folder (for --promote)")
    ap.add_argument("--promote", metavar="ID", help="check HOME/drafts/ID and list it only with 0 failures")
    a = ap.parse_args(argv)
    quote_found, nums = _load_papers_helpers()
    if a.promote:
        if not a.home:
            print("NOT LISTED: --promote needs --home")
            return 1
        return promote(a.home, a.promote, quote_found, nums)
    if a.registry:
        reg.OVERRIDE = [os.path.realpath(os.path.expanduser(a.registry))]
    ids = reg.skill_ids()
    total_f = total_q = total_s = 0
    if not ids:
        print("FAIL no skills found in registry/")
        return 1
    for sid in ids:
        fails, warns, nq, ns = check_skill(sid, quote_found, nums)
        total_f += len(fails)
        total_q += nq
        total_s += ns
        print(f"{'PASS' if not fails else 'FAIL'} {sid}: {nq} quotes, {len(fails)} failures, {len(warns)} warnings"
              + (f", {ns} skipped" if ns else ""))
        for f in fails:
            print(f"  FAIL {f}")
        for w in warns:
            print(f"  WARN {w}")
    print(f"skills: {len(ids)}, quotes checked: {total_q}, skipped (text not shipped): {total_s}, failures: {total_f}")
    return 1 if total_f else 0


if __name__ == "__main__":
    sys.exit(main())
