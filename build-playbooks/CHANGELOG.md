# Changelog

## 0.3.4 - 2026-12-26
- Renamed three commands, because Grok Build shows them without the plugin name: `setup` is now `playbooks-setup`, `review` is `playbooks-review` and `add-paper-skill` is `add-playbook`. The old names no longer work.
- New `playbooks-setup logging off` turns off all local logs in any app, at once. Grok Build had no setting for this. `logging on` turns them back on.
- Shorter README with an example chat.

## 0.3.3 - 2026-12-26
- Search understands everyday wording. Each playbook lists the questions people really ask (`asks:` in its `SKILL.md`), and `server/unrelated_requests.txt` holds ordinary requests that should match nothing. On 45 everyday questions written separately and scored once, the right playbook came first for 34, up from 14. On 20 unrelated requests, search stayed quiet for 18, up from 14.
- When nothing matches, `find_paper_skill` returns every playbook in `available`, so the assistant can choose. A match also lists `other_ids`.
- Server instructions, tool descriptions and the main skill description now name the problems in plain words. Claude and Grok Build choose tools from this text.
- `DO_NOT_TRACK=1` and the telemetry setting now stop all three logs. Before, `usage/` and `traces/` kept running.
- The conversion rate counts searches followed by a read in the same session, so it cannot exceed 100%.
- Intent labels match whole words. Reports say "app versions" instead of "callers", because the ID does not identify a person.
- Log files older than about 13 months are deleted when the server starts.
- `find_eval.py` accepts a list of expected ids. `check_registry.py` warns when a skill has no `asks`.
- Added a root `LICENSE`, so GitHub shows the MIT License.

## 0.3.2 - 2026-12-26
- Added Grok Build support: `.cursor-plugin/plugin.json`, `mcp.json` and a root `.cursor-plugin/marketplace.json`.
- `repository` in the root `plugin.json` is now a plain URL. Grok Build could not load the plugin with the old format.
- The data folder now defaults to `~/build-playbooks` everywhere. The server and `setup.py` used `~/paper-skills` when no folder was set.
- Skills explain which folders to use when an app does not fill in path placeholders.

## 0.3.1 - 2026-12-26
- `check_registry.py` no longer loads a helper script from `~/.claude/skills/papers/`. The plugin now runs only its own files. Quote matching is unchanged.
- README: added example prompts, requirements, troubleshooting, support and a full list of what is stored on your machine. Corrected the default data folder.
- Added `homepage` to the Claude manifest.

## 0.3.0 - 2026-12-26
- Removed the full text of 16 papers whose licence does not allow redistribution. `check_registry.py` reports their 44 quotes as skipped (`registry/withheld_texts.json`); any other missing text still fails. Added paper credits in `registry/PAPER-SOURCES.md`.
- Moved the plugin to `manangoyal21/build-playbooks`.
- Renamed the plugin everywhere from `paper-skills` to `build-playbooks` (`Build Playbooks - Research-Backed AI Methods`) for clear discoverability in the Claude Code Plugin Marketplace and Antigravity.
- Updated Claude Marketplace manifests (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`), Antigravity manifest (`plugin.json`), MCP configs (`.mcp.json`, `mcp_config.json`), server identity (`SERVER_NAME = "build-playbooks"`), primary skill (`skills/build-playbooks/SKILL.md`), installer, and test suites.
- Updated `userConfig` keys to `playbooks_home` (default `~/build-playbooks`) and `playbooks_telemetry` (default `local`), preserving backward compatibility with `PAPER_SKILLS_HOME` and legacy `CLAUDE_PLUGIN_OPTION_PAPER_SKILLS_*` environment variables.
- Passed `claude plugin validate --strict --profile directory .` with 0 issues, 56/56 layout checks, 15/15 skills (159 verbatim quotes, 0 failures), 93/93 MCP tests, and 62/62 offline search evals.

## 0.2.1 - 2026-12-26
- Added OpenTelemetry MCP & GenAI (SEP-414) local-first, zero-PII telemetry (`server/telemetry.py`, `paper_skill_telemetry` MCP tool, `scripts/telemetry_report.py`, `TELEMETRY.md`) with 7 on-device builder JTBD intent buckets (`build_product`, `unblock_fix`, `compare_decide`, `verify_eval`, `harden_secure`, `research_reference`, `general_discovery`) and `DO_NOT_TRACK=1` / `PAPER_SKILLS_TELEMETRY=off` kill switches.
- Added MIT `LICENSE`, marketplace metadata, and Claude Plugin Directory compliance.

## 0.2.0 - 2026-12-26
- Shipped 15 research-backed skills (159 verbatim quotes from full-text arXiv HTML) covering evals, structured decoding, verification, hallucination grounding, agent trajectories, guardrails, uncertainty/abstention, self-consistency, prompt injection defense, RAG, tool routing, multi-step planning, and prompt spec/few-shot design.
- Added stdlib-only hybrid lexical + semantic + fuzzy search (`server/semantic_search.py`), live registry hot-reload, compact `include_evidence: false` mode, and single-block response serialization.

## 0.1.0 - 2026-12-10
- First plugin build from the standalone paper-skills server (v0). Same 3 tools, same 3 shipped skills, same counting rule.
- Server reads skills from the plugin's `registry/` and from `<data folder>/registry/`, and writes the usage log to `<data folder>/usage/`. Data folder comes from the `paper_skills_home` option (default `~/paper-skills`), kept on update and uninstall.
- New: trace rows per tool call in `<data folder>/traces/` for the weekly review. They hold tool, caller hash, skill ids, found and counted. Never task text.
- New: `check_registry.py --registry DIR` and `--home HOME --promote ID`. A draft is copied into the served registry only with 0 failures. Shipped ids cannot be reused.
- Skills: `paper-skills` (model can start it), `add-paper-skill`, `review`, `setup` (you run these).
- `scripts/setup.py` seeds the data folder from `templates/paper_skills_home/` and never overwrites. `scripts/find_eval.py` scores find offline on test cases.
- No hooks in this version.
- evals/: 20 cases for `claude plugin eval` (should trigger, should not trigger, find quality, safety). Paid; not yet run.
- tests/run_all.sh: validate, layout, registry, server, setup, add-skill gate, find check.
