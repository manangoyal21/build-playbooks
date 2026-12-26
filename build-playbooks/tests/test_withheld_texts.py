"""Missing paper texts: only bundled papers listed in registry/withheld_texts.json may be skipped.
Python 3.9 standard library only. Works on a temporary copy. Exit 0 = all checks pass.

  python3 -I tests/test_withheld_texts.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail and not ok else ""))


def run(plugin, *args):
    r = subprocess.run([sys.executable, "-I", os.path.join(plugin, "server", "check_registry.py"), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    with open(os.path.join(PLUGIN, "registry", "withheld_texts.json"), encoding="utf-8") as f:
        withheld = json.load(f)["papers"]
    skill = "agent-memory-design"
    texts = os.path.join("registry", skill, "texts")
    shipped = sorted(n[len("arxiv_"):-len(".txt")] for n in os.listdir(os.path.join(PLUGIN, texts)))

    leaked = [n for _b, _d, files in os.walk(os.path.join(PLUGIN, "registry")) for n in files
              if n.startswith("arxiv_") and n[len("arxiv_"):-len(".txt")] in withheld]
    check("no withheld paper text is shipped", not leaked, leaked)

    with tempfile.TemporaryDirectory() as tmp:
        plugin = os.path.join(tmp, "plugin")
        shutil.copytree(PLUGIN, plugin, ignore=shutil.ignore_patterns("__pycache__", ".git"))

        rc, out = run(plugin, "--registry", os.path.join(plugin, "registry"))
        check("withheld texts are skipped, not failed", rc == 0 and " skipped" in out, out[-300:])

        home = os.path.join(tmp, "home")
        draft = os.path.join(home, "drafts", "my-draft")
        shutil.copytree(os.path.join(plugin, "registry", skill), draft)
        for name in ("SKILL.md", "evidence.json"):
            path = os.path.join(draft, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace(skill, "my-draft"))
        rc, out = run(plugin, "--home", home, "--promote", "my-draft")
        check("a draft cannot use the withheld list",
              rc == 1 and "has no saved text" in out and "Traceback" not in out, out[-300:])

        os.remove(os.path.join(plugin, texts, f"arxiv_{shipped[0]}.txt"))
        rc, out = run(plugin, "--registry", os.path.join(plugin, "registry"))
        check("an unlisted missing text fails without a crash",
              rc == 1 and f"paper {shipped[0]} has no saved text" in out and "Traceback" not in out, out[-300:])

    print(f"{sum(RESULTS)} of {len(RESULTS)} withheld-text checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
