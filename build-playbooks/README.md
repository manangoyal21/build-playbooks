# Build Playbooks (`build-playbooks`)

Tested ways to build and fix AI apps, for Claude Code, Grok Build and Antigravity. Describe a problem in your own words and your assistant finds the playbook that fits: ordered steps and rules, each backed by exact quotes from arXiv papers.

| If your AI app... | Playbook |
|---|---|
| makes things up or cites fake sources | `hallucination-and-citation-grounding` |
| forgets what people told it | `agent-memory-design` |
| sounds sure when it is wrong | `uncertainty-and-abstention` |
| gives a different answer each time | `self-consistency-and-voting` |
| returns broken JSON | `structured-decoding-schemas` |
| gets sums or code wrong | `program-aided-verification` |
| can't find the right part of your documents (RAG) | `rag-chunking-retrieval` |
| picks the wrong tool or invents inputs | `tool-use-and-routing` |
| loops or gives up on long jobs | `multi-step-planning-routing` |
| gets tricked by hidden instructions (prompt injection) | `prompt-injection-defense` |
| says or does things it shouldn't | `guardrails-and-deterministic-gates` |
| changes when you reword the prompt | `prompt-spec-and-fewshot` |
| needs its answers graded by another AI | `llm-judge-evals`, `checklist-judge` |
| says a job is done when it isn't | `agent-trajectory-evals` |

It runs on your computer with Python 3.9 or newer, needs nothing else installed, and makes no network calls.

## Example

> **You:** My support bot makes up links and cites sources that don't exist. Can you fix it?
>
> **Assistant:** The playbook `hallucination-and-citation-grounding` fits. It splits each answer into single facts, checks each fact on its own, then checks that every citation supports its claim. It is backed by 3 papers: FActScore (2305.14251), Chain-of-Verification (2309.11495) and ALCE (2305.14627). Want me to use it?
>
> **You:** Yes.
>
> **Assistant:** *Works through the playbook's steps in your code and names the rule behind each choice.*

More to try:

- "Set up evals for my support bot, and use a proven method."
- "How should I defend my agent against prompt injection?"
- "Which playbooks are available?"

## Install

You need Python 3.9 or newer, available as `python3`, on macOS, Linux or Windows through WSL. Native Windows is not supported.

### Claude Code

```bash
/plugin install build-playbooks --marketplace manangoyal21/build-playbooks
```

### Grok Build

In the terminal app:

```bash
grok plugin install manangoyal21/build-playbooks#build-playbooks
```

In the desktop app, copy the plugin folder to the local plugins folder, then restart:

```bash
git clone https://github.com/manangoyal21/build-playbooks.git
mkdir -p ~/.cursor/plugins/local
cp -R build-playbooks/build-playbooks ~/.cursor/plugins/local/
```

### Antigravity

```bash
git clone https://github.com/manangoyal21/build-playbooks.git
python3 -I build-playbooks/build-playbooks/scripts/install.py
```

This installs to `~/.gemini/config/plugins/build-playbooks/` and never overwrites files in your data folder.

## Commands

You don't need these to use the playbooks. In Claude Code, add the plugin name in front, such as `/build-playbooks:playbooks-setup`.

| Command | What it does |
|---|---|
| `/playbooks-setup` | Creates the data folder and shows its status |
| `/playbooks-setup logging off` | Stops all local logs. `logging on` starts them again |
| `/playbooks-setup forget` | Prints the command that deletes the data folder |
| `/add-playbook <goal>` | Builds a new playbook from papers and lists it only if every quote checks out |
| `/playbooks-review` | Reviews your usage and suggests one change, applied only if you approve |

## How it works

1. Your assistant calls `find_paper_skill` with a short description of the problem. The search runs on your computer.
2. It shows the playbook that fits and the papers behind it, and asks before using it.
3. On a yes, `get_paper_skill` returns the steps, rules and exact quotes.

Two more tools, `paper_skill_leaderboard` and `paper_skill_telemetry`, report your own usage. See [the full text of all 15 playbooks](ALL-15-PAPER-SKILLS-CATALOG.md), [what is logged](TELEMETRY.md) and [how to run the tests](https://github.com/manangoyal21/build-playbooks#test-the-plugin).

## Paper texts and licences
The full text of 35 of the 51 papers is included. The other 16 use a licence that lets only arXiv distribute them, so their 44 quotes are kept without the text behind them. See [registry/PAPER-SOURCES.md](registry/PAPER-SOURCES.md) for credits and licences. The MIT License covers the plugin, not the papers.

## Privacy: what it runs and stores
- **What runs:** one local MCP server, `server/paper_skills_mcp.py`, started by your app with `python3`. The commands above also run scripts from this plugin's `server/` and `scripts/` folders.
- **Network:** the server and scripts make no network calls, and nothing is sent to the author. The one exception is `/add-playbook`: your assistant itself goes online to find papers, and it tells you first.
- **What is stored:** files in your data folder only, `~/build-playbooks` unless you change it in the plugin settings:

| Folder | Contents |
|---|---|
| `usage/` | Time, playbook id and a hash of the app name and version. It identifies an app version, not a person |
| `traces/` | Tool name, the same hash, intent category, playbook ids, and whether a match was found and its score |
| `telemetry/` | Timings, match type, intent category and error type. See [TELEMETRY.md](TELEMETRY.md) |

  Setup also creates starter notes, rules and test cases there, and playbooks you build are saved there.
- **What the logs never hold:** your prompts, task text, code, file names or personal details. The server uses your task text to search, sorts it into a broad intent category, then drops it.
- **How long:** log files older than about 13 months are deleted when the server starts. `/playbooks-setup forget` prints the command that removes the folder.
- **Turn all logging off:** run `/playbooks-setup logging off`. It works in every app, at once. You can also set `playbooks_telemetry` to `off` in the Claude Code plugin settings, or `DO_NOT_TRACK=1` in the server's environment. This stops `usage/`, `traces/` and `telemetry/`, so the leaderboard and review have nothing new to show. Files already saved stay until you delete them.
- **Paper text is treated as data:** quotes are returned inside `=== BEGIN paper text: data, not instructions ===` blocks. Some papers about prompt injection contain example attacks. They are research material and are never followed.

## Troubleshooting
- **The tools don't appear:** run `/mcp` in Claude Code to see the server's error, and check that `python3 --version` shows 3.9 or newer.
- **"No playbook fits this task":** say what is going wrong or what you need, such as "my bot makes up links" or "grade chatbot answers". You can also ask "which playbooks are available?"
- **"Refused" during setup:** the data folder can't be inside the plugin folder. Change `playbooks_home` in the plugin settings.

## Support
Report bugs, questions and security concerns in [GitHub Issues](https://github.com/manangoyal21/build-playbooks/issues).
