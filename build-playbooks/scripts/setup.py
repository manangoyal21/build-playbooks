"""Create the paper-skills data folder from templates/paper_skills_home/ and print its status.

Python 3.9 standard library only. Never overwrites a file. The only file it removes is
its own `logging-off` switch.

  python3 -I scripts/setup.py --home ~/build-playbooks            # create missing files, print status
  python3 -I scripts/setup.py --home ~/build-playbooks --forget   # print the delete command only
  python3 -I scripts/setup.py --home ~/build-playbooks --logging off  # stop all local logs (or: on)
"""
import argparse
import shlex
import os
import shutil
import sys

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(PLUGIN, "templates", "paper_skills_home")
sys.path.insert(0, os.path.join(PLUGIN, "server"))
import skill_registry as reg  # noqa: E402
import telemetry as tel  # noqa: E402


def resolve(home):
    raw = (home or "").strip()
    if not raw or "${" in raw:
        raw = reg.DEFAULT_HOME
    return os.path.realpath(os.path.expanduser(raw))


def inside_plugin(path):
    root = os.path.realpath(PLUGIN)
    return path == root or path.startswith(root + os.sep)


def seed(home):
    """Copy every template file that is missing. Returns the list of files created."""
    made = []
    os.makedirs(home, mode=0o700, exist_ok=True)
    for d in ("usage", "traces", "telemetry", "drafts", "registry"):
        os.makedirs(os.path.join(home, d), mode=0o700, exist_ok=True)
    for base, _dirs, files in os.walk(TEMPLATE):
        rel = os.path.relpath(base, TEMPLATE)
        dest_dir = home if rel == "." else os.path.join(home, rel)
        os.makedirs(dest_dir, mode=0o700, exist_ok=True)
        for name in sorted(files):
            if name == ".DS_Store":
                continue
            dest = os.path.join(dest_dir, name)
            if os.path.exists(dest):
                continue
            tmp = dest + ".tmp"
            shutil.copyfile(os.path.join(base, name), tmp)
            os.chmod(tmp, 0o600)
            os.rename(tmp, dest)
            made.append(os.path.relpath(dest, home))
    return made


def count_lines(path):
    try:
        with open(path, encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


def set_logging(home, mode):
    path = os.path.join(home, tel.OFF_FILE)
    if mode == "off":
        os.makedirs(home, mode=0o700, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("Build Playbooks writes no logs while this file exists.\n")
        os.chmod(path, 0o600)
        print("Logging is off. Nothing new is written to usage/, traces/ or telemetry/. Files already there stay.")
        print("Deleting the data folder also deletes this setting, so turn logging off again if you do that.")
        return
    if os.path.exists(path):
        os.remove(path)
    print("Logging is on, unless your app's settings turn it off. Logs stay on this computer.")


def report(home, made):
    reg.OVERRIDE = [reg.REGISTRY]
    bundled = len(reg.skill_ids())
    reg.OVERRIDE = [os.path.join(home, "registry")]
    added = len(reg.skill_ids())
    reg.OVERRIDE = [os.path.join(home, "drafts")]
    drafts = len(reg.skill_ids())
    reg.OVERRIDE = None
    traces = os.path.join(home, "traces")
    trace_rows = sum(count_lines(os.path.join(traces, n)) for n in os.listdir(traces)
                     if n.endswith(".jsonl")) if os.path.isdir(traces) else 0
    tdir = os.path.join(home, "telemetry")
    span_rows = sum(count_lines(os.path.join(tdir, n)) for n in os.listdir(tdir)
                    if n.startswith("spans-") and n.endswith(".jsonl")) if os.path.isdir(tdir) else 0
    cases = {n: count_lines(os.path.join(home, "cases", n + ".jsonl"))
             for n in ("dev", "heldout", "regression", "semantic")}
    py = ".".join(map(str, sys.version_info[:3]))
    rows = [
        ("Data folder", home),
        ("Files created now", ", ".join(made) if made else "none (all present)"),
        ("Python", py + (" ok" if sys.version_info >= (3, 9) else " too old, need 3.9+")),
        ("Skills shipped with the plugin", str(bundled)),
        ("Skills you added", str(added)),
        ("Drafts not yet listed", str(drafts)),
        ("Counted uses in the log", str(count_lines(os.path.join(home, "usage", "usage.jsonl")))),
        ("Logging", "off" if tel.switched_off(home) else "on, unless your app's settings turn it off"),
        ("Trace lines", str(trace_rows)),
        ("OTel telemetry spans", str(span_rows)),
        ("Test cases dev / heldout / regression / semantic",
         f"{cases['dev']} / {cases['heldout']} / {cases['regression']} / {cases['semantic']}"),
    ]
    print("| Check | Status |")
    print("|---|---|")
    for k, v in rows:
        print(f"| {k} | {v} |")
    nxt = ("Ask for a method, for example: how should I set up evals for my support bot?"
           if not trace_rows else "Run /build-playbooks:playbooks-review once a week.")
    print()
    print("Next step: " + nxt)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=reg.DEFAULT_HOME)
    ap.add_argument("--forget", action="store_true", help="print the command that deletes the data folder")
    ap.add_argument("--logging", choices=("on", "off"), help="turn the local logs on or off")
    a = ap.parse_args(argv)
    home = resolve(a.home)
    if inside_plugin(home):
        print("Refused: the data folder must not sit inside the plugin folder. It is replaced on update.")
        return 1
    if a.forget:
        print("This deletes the usage log, traces, journal, memory and every skill you added. Run it yourself:")
        print(f"rm -rf {shlex.quote(home)}")
        return 0
    if os.path.exists(home) and not os.path.isdir(home):
        print("Refused: the data folder path is a file, not a folder.")
        return 1
    if a.logging:
        set_logging(home, a.logging)
        return 0
    made = seed(home)
    report(home, made)
    return 0


if __name__ == "__main__":
    sys.exit(main())
