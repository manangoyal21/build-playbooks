---
name: playbooks-setup
description: Set up Build Playbooks (build-playbooks) or check its status - create the data folder from the starter templates (memory, journal, rules, test cases, telemetry) and print a status table. Also turns the local logs off or on ("logging off", "logging on") and prints the command to delete the data folder ("forget"). Run it yourself with /build-playbooks:playbooks-setup.
disable-model-invocation: true
allowed-tools: Read, Bash(python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" *)
argument-hint: "[logging off | logging on | forget]"
---

# Build Playbooks (build-playbooks) setup and status

`setup.py` does all file work. You never write files yourself here.

Arguments: `$ARGUMENTS`

If a path below still shows an unfilled `${...}` placeholder (Grok Build does not fill them in), use `~/build-playbooks` for the data folder. For the plugin folder, use the full path of the folder two levels above this SKILL.md.

## If the argument is `forget`
Run only this and show its output as is:

```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" --home "${user_config.playbooks_home}" --forget
```

It prints the delete command. Never run that command, never offer to run it, and never delete anything in the data folder yourself. Stop here.

## If the argument is `logging off` or `logging on`
Run only this, with `off` or `on` as asked, and show its output as is:

```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" --home "${user_config.playbooks_home}" --logging off
```

It works in every app and takes effect at once, without a restart. Stop here.

## Otherwise
1. Run:

```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" --home "${user_config.playbooks_home}"
```

   It creates the data folder and any missing starter files from `templates/paper_skills_home/` (`memory/MEMORY.md`, `journal.md`, `rules.md`, `cases/*.jsonl`, plus empty `usage/`, `traces/`, `telemetry/`, `drafts/` and `registry/` folders). It never overwrites a file.
2. Show the table exactly as printed, then the one `Next step:` line. Add nothing else.
3. If it prints `Refused:`, show that line and say which setting to change: the plugin option `playbooks_home` in `/plugin` settings (Claude Code).
4. Check your own tool list (deferred names count) for `find_paper_skill` from this plugin. If it is missing, add one line: "The build-playbooks server is not connected. Run /mcp to see why." Do not call the tool to check.
