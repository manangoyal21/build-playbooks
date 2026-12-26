"""Load and parse the paper skills registry. Python 3.9 standard library only.

Used by paper_skills_mcp.py (the server) and check_registry.py (the checker).

Two places hold skills:
- registry/ inside the plugin: the skills that ship with it (read only, replaced on update).
- <home>/registry/: skills the user added with add-paper-skill. A skill lands there only after
  check_registry.py --promote finds 0 failures. A bundled skill wins if both use one id.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "registry")
DEFAULT_HOME = "~/build-playbooks"

SKILL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$")
ARXIV_RE = re.compile(r"^\d{4}\.\d{4,5}$")
MAX_FILE = 2_000_000  # bytes; skill files are small, refuse anything odd


def home_dir():
    """The user's data folder: PAPER_SKILLS_EVAL_HOME (eval runs only, so they never touch the real
    log), then PAPER_SKILLS_HOME, then the plugin option, then ~/build-playbooks.
    Returns None if it would sit inside the plugin folder (that folder is replaced on update)."""
    raw = ""
    for var in ("PAPER_SKILLS_EVAL_HOME", "PAPER_SKILLS_HOME",
                "CLAUDE_PLUGIN_OPTION_PLAYBOOKS_HOME", "CLAUDE_PLUGIN_OPTION_PAPER_SKILLS_HOME"):
        v = os.environ.get(var, "").strip()
        if v and "${" not in v:  # an unfilled ${user_config...} placeholder counts as unset
            raw = v
            break
    path = os.path.realpath(os.path.expanduser(raw or DEFAULT_HOME))
    root = os.path.realpath(ROOT)
    if path == root or path.startswith(root + os.sep):
        return None
    return path


def registries():
    """Folders searched for skills, bundled first."""
    out = [REGISTRY]
    home = home_dir()
    if home:
        out.append(os.path.join(home, "registry"))
    return out


# check_registry.py sets this to check one folder (for example a drafts folder) on its own.
OVERRIDE = None


def _dirs():
    return OVERRIDE if OVERRIDE is not None else registries()


def _read(path):
    if os.path.getsize(path) > MAX_FILE:
        raise ValueError("file too large")
    with open(path, encoding="utf-8") as f:
        return f.read()


def skill_dirs():
    """Allowlist: {id: folder} for folder names that look like skill ids and hold both files.
    Links are skipped. The first registry that has an id wins."""
    out = {}
    for reg_dir in _dirs():
        if not os.path.isdir(reg_dir):
            continue
        for name in sorted(os.listdir(reg_dir)):
            d = os.path.join(reg_dir, name)
            if (name not in out and SKILL_ID_RE.match(name) and os.path.isdir(d) and not os.path.islink(d)
                    and os.path.isfile(os.path.join(d, "SKILL.md"))
                    and os.path.isfile(os.path.join(d, "evidence.json"))):
                out[name] = d
    return out


def skill_ids():
    return sorted(skill_dirs())


def parse_frontmatter(text):
    """Small subset of YAML: `key: value` lines and `  - item` lists. Returns (meta, body)."""
    if not text.startswith("---\n"):
        raise ValueError("no frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("frontmatter not closed")
    meta, key = {}, None
    for line in text[4:end].split("\n"):
        if not line.strip():
            continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and key:
            if not isinstance(meta.get(key), list):
                meta[key] = []
            meta[key].append(m.group(1).strip())
            continue
        m = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if not m:
            raise ValueError("bad frontmatter line")
        key, val = m.group(1), m.group(2).strip()
        meta[key] = val if val else []
    return meta, text[end + 5:]


def parse_papers(items):
    """`2306.05685 | Title` -> [{"arxiv": ..., "title": ...}]"""
    out = []
    for it in items or []:
        a, _, t = it.partition("|")
        out.append({"arxiv": a.strip(), "title": t.strip()})
    return out


def section(body, title):
    m = re.search(r"^## " + re.escape(title) + r"\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    return m.group(1) if m else ""


def parse_rules(body):
    """Numbered lines in the `## Rules` section -> {n: text}."""
    rules = {}
    for m in re.finditer(r"^(\d+)\.\s+(.*)$", section(body, "Rules"), re.M):
        rules[int(m.group(1))] = m.group(2).strip()
    return rules


def parse_steps(body):
    return [m.group(1).strip() for m in re.finditer(r"^### \d+\.\s+(.*)$", section(body, "Steps"), re.M)]


def load_skill(sid):
    dirs = skill_dirs()
    if sid not in dirs:
        raise KeyError(sid)
    d = dirs[sid]
    meta, body = parse_frontmatter(_read(os.path.join(d, "SKILL.md")))
    evidence = json.loads(_read(os.path.join(d, "evidence.json")))
    triggers = meta.get("triggers") or ""
    if isinstance(triggers, list):
        triggers = ", ".join(triggers)
    return {
        "id": sid,
        "dir": d,
        "name": meta.get("name", ""),
        "description": meta.get("description", ""),
        "pitch": meta.get("pitch", ""),
        "triggers": [t.strip() for t in triggers.split(",") if t.strip()],
        "asks": [a for a in meta.get("asks") or [] if isinstance(a, str)] if isinstance(meta.get("asks"), list) else [],
        "papers": parse_papers(meta.get("papers")),
        "body": body.strip(),
        "rules": parse_rules(body),
        "steps": parse_steps(body),
        "evidence": evidence,
    }
