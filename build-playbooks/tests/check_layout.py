"""Claude Marketplace + Antigravity plugin layout check for build-playbooks (v0.3.4).
Python 3.9 standard library only. Reads files, writes nothing. Exit 0 = all checks pass.

  python3 -I tests/check_layout.py
"""
import json
import os
import re
import sys

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = []
EM_DASH = chr(0x2014)


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail and not ok else ""))


def p(*parts):
    return os.path.join(PLUGIN, *parts)


def load_json(*parts):
    with open(p(*parts), encoding="utf-8") as f:
        return json.load(f)


def frontmatter(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, text
    meta = {}
    for line in text[4:end].split("\n"):
        m = re.match(r"^([a-z_-]+):\s*(.*)$", line)
        if m:
            meta[m.group(1)] = m.group(2).strip()
    return meta, text[end + 5:]


def main():
    # Claude Code Marketplace manifests
    pj = load_json(".claude-plugin", "plugin.json")
    mj = load_json(".claude-plugin", "marketplace.json")
    apj = load_json("plugin.json")
    check("Claude plugin.json name is build-playbooks", pj.get("name") == "build-playbooks")
    check("Claude plugin.json version matches Antigravity plugin.json",
          bool(pj.get("version")) and pj.get("version") == apj.get("version"), (pj.get("version"), apj.get("version")))
    check("Claude plugin.json declares SPDX license", bool(pj.get("license")) and os.path.isfile(p("LICENSE")))
    uc = pj.get("userConfig", {})
    uh = uc.get("playbooks_home", {})
    ut = uc.get("playbooks_telemetry", {})
    check("userConfig playbooks_home is directory with default ~/build-playbooks",
          uh.get("type") == "directory" and uh.get("default") == "~/build-playbooks", uh)
    check("userConfig playbooks_home says kept on update and uninstall", "Kept when" in uh.get("description", ""))
    check("userConfig playbooks_telemetry defaults to local",
          ut.get("type") == "string" and ut.get("default") == "local", ut)
    check("marketplace is build-playbooks-marketplace", mj.get("name") == "build-playbooks-marketplace")
    entries = mj.get("plugins", [])
    check("marketplace lists build-playbooks from ./ with no duplicate version",
          len(entries) == 1 and entries[0].get("name") == pj.get("name") and entries[0].get("source") == "./"
          and "version" not in entries[0], entries)
    check("Antigravity plugin.json has displayName and assets/logo.svg",
          bool(apj.get("displayName")) and apj.get("logo") == "assets/logo.svg" and os.path.isfile(p("assets", "logo.svg")))

    # Claude .mcp.json
    mcp = load_json(".mcp.json").get("mcpServers", {})
    srv = mcp.get("build-playbooks", {})
    args = srv.get("args", [])
    check(".mcp.json starts server with python3 -I and ${CLAUDE_PLUGIN_ROOT}",
          srv.get("command") == "python3" and args == ["-I", "${CLAUDE_PLUGIN_ROOT}/server/paper_skills_mcp.py"], srv)
    check(".mcp.json passes PAPER_SKILLS_HOME and PAPER_SKILLS_TELEMETRY from userConfig",
          srv.get("env", {}).get("PAPER_SKILLS_HOME") == "${user_config.playbooks_home}"
          and srv.get("env", {}).get("PAPER_SKILLS_TELEMETRY") == "${user_config.playbooks_telemetry}", srv.get("env"))
    check(".mcp.json has no remote server", all("url" not in s for s in mcp.values()))
    for f in ("paper_skills_mcp.py", "semantic_search.py", "telemetry.py", "skill_registry.py", "check_registry.py", "test_client.py"):
        check(f"server/{f} exists", os.path.isfile(p("server", f)))

    # Grok Build manifest and mcp.json
    check("root plugin.json repository is a string (Grok Build rejects an object)", isinstance(apj.get("repository"), str), apj.get("repository"))
    cj = load_json(".cursor-plugin", "plugin.json")
    check("Grok Build plugin.json name and version match", (cj.get("name"), cj.get("version")) == (pj.get("name"), pj.get("version")), cj)
    check("Grok Build plugin.json paths exist",
          all(os.path.exists(p(cj.get(k, "missing"))) for k in ("logo", "skills", "mcpServers")), cj)
    csrv = load_json("mcp.json").get("mcpServers", {}).get("build-playbooks", {})
    check("mcp.json starts the server from ${CURSOR_PLUGIN_ROOT} with the default data folder",
          csrv.get("command") == "python3" and csrv.get("args") == ["-I", "${CURSOR_PLUGIN_ROOT}/server/paper_skills_mcp.py"]
          and csrv.get("env") == {"PAPER_SKILLS_HOME": "~/build-playbooks"}, csrv)

    # Skills
    want = {"build-playbooks": False, "add-playbook": True, "playbooks-review": True, "playbooks-setup": True}
    for name, user_only in want.items():
        path = p("skills", name, "SKILL.md")
        meta, _ = frontmatter(path)
        ok = meta is not None and meta.get("name") == name and 50 <= len(meta.get("description", "")) <= 1024
        check(f"skills/{name}: frontmatter name and description", ok, meta)
        dmi = (meta or {}).get("disable-model-invocation") == "true"
        check(f"skills/{name}: {'user-run only' if user_only else 'model can invoke it'}", dmi == user_only)
    meta, body = frontmatter(p("skills", "build-playbooks", "SKILL.md"))
    check("build-playbooks description has Use when triggers", "Use when" in (meta or {}).get("description", ""))
    check("build-playbooks skill references paper_skill_telemetry", "paper_skill_telemetry" in body)

    # Registry (15 skills)
    reg_dir = p("registry")
    ids = sorted(d for d in os.listdir(reg_dir) if os.path.isdir(os.path.join(reg_dir, d)))
    check("registry ships 15 skills", len(ids) == 15, f"got {len(ids)}")

    # Templates
    for t in ("memory/MEMORY.md", "journal.md", "rules.md", "cases/dev.jsonl", "cases/heldout.jsonl",
              "cases/regression.jsonl", "cases/semantic.jsonl", "cases/wave1.jsonl", "cases/wave2.jsonl", "cases/wave3.jsonl"):
        check(f"templates/paper_skills_home/{t} exists", os.path.isfile(p("templates", "paper_skills_home", t)))

    # Zero network imports
    net = re.compile(r"^\s*(?:import|from)\s+(?:urllib|http|socket|ssl|ftplib|smtplib|requests)\b", re.M)
    for d in ("server", "scripts"):
        for f in sorted(os.listdir(p(d))):
            if f.endswith(".py") and f != "test_client.py":
                with open(p(d, f), encoding="utf-8") as fh:
                    check(f"{d}/{f}: no network imports", not net.search(fh.read()))

    # Docs, .gitignore, zero em dashes, zero /Users/ leaks
    for f in ("README.md", "CHANGELOG.md", "TELEMETRY.md", ".gitignore", "LICENSE"):
        check(f"{f} exists", os.path.isfile(p(f)))
    gi = open(p(".gitignore"), encoding="utf-8").read()
    check(".gitignore excludes usage/, traces/, and telemetry/",
          "usage/" in gi and "traces/" in gi and "telemetry/" in gi)
    dashes = []
    for base, dirs, files in os.walk(PLUGIN):
        dirs[:] = [d for d in dirs if d not in ("texts", "__pycache__", ".git", "results")]
        for f in files:
            if f.endswith((".md", ".json", ".jsonl", ".py", ".sh")) and f != "evidence.json":
                if EM_DASH in open(os.path.join(base, f), encoding="utf-8").read():
                    dashes.append(os.path.relpath(os.path.join(base, f), PLUGIN))
    check("no em dashes in plugin files", not dashes, dashes)
    leaks = []
    for f in ("server", "scripts", "skills", "README.md", "TELEMETRY.md"):
        path = p(f)
        walk = [(path, [], [""])] if os.path.isfile(path) else os.walk(path)
        for base, _d, files in walk:
            for name in files:
                full = os.path.join(base, name) if name else base
                if full.endswith((".py", ".md")):
                    if "/Users/" in open(full, encoding="utf-8").read():
                        leaks.append(os.path.relpath(full, PLUGIN))
    check("no absolute /Users/ paths in shipped code and skills", not leaks, leaks)

    print(f"{sum(RESULTS)} of {len(RESULTS)} layout checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
