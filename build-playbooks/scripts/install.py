"""Install paper-skills as a local Antigravity plugin with resolved machine-local paths.

Python 3.9 standard library only. Copies the plugin bundle to ~/.gemini/config/plugins/paper-skills,
writes mcp_config.json with absolute paths for this machine, and initializes ~/build-playbooks.

  python3 -I scripts/install.py
  python3 -I scripts/install.py --home ~/build-playbooks
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PLUGIN_DIR = "~/.gemini/config/plugins/build-playbooks"
DEFAULT_DATA_HOME = "~/build-playbooks"
COPY_ITEMS = ("plugin.json", "README.md", "CHANGELOG.md", "TELEMETRY.md", "assets", "server", "scripts", "skills", "templates", "registry")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install paper-skills as an Antigravity plugin.")
    ap.add_argument("--target", default=DEFAULT_PLUGIN_DIR, help="Plugin install directory")
    ap.add_argument("--home", default=DEFAULT_DATA_HOME, help="Local data folder (kept across updates)")
    ap.add_argument("--no-setup", action="store_true", help="Skip seeding starter files in --home")
    a = ap.parse_args(argv)

    target = os.path.realpath(os.path.expanduser(a.target))
    data_home = os.path.realpath(os.path.expanduser(a.home))
    if data_home == target or data_home.startswith(target + os.sep):
        print("Refused: --home must not sit inside --target.")
        return 1

    os.makedirs(target, exist_ok=True)
    for item in COPY_ITEMS:
        src = os.path.join(REPO, item)
        dst = os.path.join(target, item)
        if not os.path.exists(src):
            continue
        if os.path.isdir(src):
            if os.path.exists(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        else:
            shutil.copy2(src, dst)

    # Resolve Claude Code placeholders inside installed Antigravity skills
    skills_dir = os.path.join(target, "skills")
    if os.path.isdir(skills_dir):
        for sname in os.listdir(skills_dir):
            sk_md = os.path.join(skills_dir, sname, "SKILL.md")
            if os.path.isfile(sk_md):
                txt = open(sk_md, encoding="utf-8").read()
                txt = txt.replace("${CLAUDE_PLUGIN_ROOT}", target)
                txt = txt.replace("${user_config.playbooks_home}", data_home)
                txt = txt.replace("${user_config.paper_skills_home}", data_home)
                with open(sk_md, "w", encoding="utf-8") as f:
                    f.write(txt)

    mcp_cfg = {
        "mcpServers": {
            "build-playbooks": {
                "command": "python3",
                "args": ["-I", os.path.join(target, "server", "paper_skills_mcp.py")],
                "env": {"PAPER_SKILLS_HOME": data_home},
            }
        }
    }
    with open(os.path.join(target, "mcp_config.json"), "w", encoding="utf-8") as f:
        json.dump(mcp_cfg, f, indent=2)
        f.write("\n")

    print(f"Installed build-playbooks plugin to {target}")
    print(f"Configured PAPER_SKILLS_HOME={data_home}")

    if not a.no_setup:
        setup_py = os.path.join(target, "scripts", "setup.py")
        subprocess.run([sys.executable, "-I", setup_py, "--home", data_home], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
