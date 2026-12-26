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

## Key Capabilities
- **15 Verified Paper Skills (159 verbatim quotes)** covering the full **Input -> Process -> Deterministic Layer -> Output & Eval** stack for reliable AI systems.
- **Local Hybrid Semantic Search (`server/semantic_search.py`):** Field-weighted BM25 + semantic concept-vector cosine + scale-invariant word-level char 3/4-gram typo matching + everyday phrasings for each playbook + optional `embed_fn` dense vector hook (about 2 ms per query). When nothing matches, the tool returns the full list so the assistant can choose.
- **Zero-Restart Live Hot-Reload:** Newly promoted skills in `~/build-playbooks/registry/` are detected automatically via lightweight mtime signatures on the next tool call.
- **Deterministic Verification Gates:** `check_registry.py` enforces exact (`1.0`) verbatim quote matches and numeric fidelity; `find_eval.py --strict` blocks trigger regressions.
- **OpenTelemetry-Aligned Local Telemetry (`server/telemetry.py`, `TELEMETRY.md`):** Follows OTel MCP & GenAI semantic conventions (SEP-414 `_meta.traceparent` propagation, p50/p95/p99 latency histograms, find-to-get conversion funnel, search match-mode breakdown, payload bytes saved, and structured `error.type` taxonomy). Inspect live via the `paper_skill_telemetry` MCP tool or export to Markdown, JSON, OTLP/JSON, and Prometheus via `scripts/telemetry_report.py`. Respects `DO_NOT_TRACK=1` and `PAPER_SKILLS_TELEMETRY=off`.
- **Context-Efficient MCP Payloads:** Single readable content block + `structuredContent`, compact `include_evidence: false` mode on `get_paper_skill`, server-side mtime-cached `rules.md`, and anti-gaming 7d/30d leaderboard (one counted use per app version per skill per UTC day; never stores task text).

## Try It
Ask Claude things like:

- "Set up evals for my support bot, and use a proven method."
- "My RAG app makes up citations. What does the research say about fixing it?"
- "How should I defend my agent against prompt injection?"
- "Which playbooks are available?"

Claude searches the playbooks, tells you which one fits and which papers back it, and asks before using it.

You can also run these commands yourself:

| Command | What it does |
|---|---|
| `/build-playbooks:setup` | Creates the data folder and shows its status |
| `/build-playbooks:add-paper-skill <goal>` | Builds a new playbook from papers and lists it only if every quote checks out |
| `/build-playbooks:review` | Reviews your usage and suggests one change, applied only if you approve |

---

## Included Skills (15)

### Input Layer
- **`rag-chunking-retrieval`** - Hybrid BM25 + dense retrieval, reranking, query classification, and edge placement against lost-in-the-middle degradation.
- **`prompt-spec-and-fewshot`** - Semantically retrieved few-shot examples (KATE), ordering sensitivity probing, and format-spread reporting.
- **`prompt-injection-defense`** - Spotlighting, filtered instruction/data delimiters (StruQ), and control-flow/capability isolation (CaMeL).

### Process Layer
- **`agent-memory-design`** - Working, semantic, episodic, and procedural memory with overflow eviction, multi-factor retrieval, and reflection.
- **`structured-decoding-schemas`** - FSM/CFG constrained decoding (Outlines, XGrammar, JSONSchemaBench) while keeping reasoning free-form.
- **`tool-use-and-routing`** - Live retrieved API documentation (Gorilla), dynamic tool retrieval (ToolBench), and stateful dependency handling (ToolSandbox).
- **`multi-step-planning-routing`** - Plan-and-Solve, interleaved ReAct traces, and multi-agent failure taxonomy safeguards (MAST).

### Deterministic Layer
- **`program-aided-verification`** - Offloading math/logic to Python interpreters (PAL), tool-interactive critiquing (CRITIC), and test-driven flows (AlphaCodium).
- **`guardrails-and-deterministic-gates`** - Programmable dialogue rails (NeMo Guardrails), separate input-output safety classifiers (Llama Guard), and executable guardrail code (GuardAgent).
- **`uncertainty-and-abstention`** - Semantic entropy in meaning space, P(True) calibration checks, and selective abstention thresholds.
- **`self-consistency-and-voting`** - Diverse multi-sample voting, Universal Self-Consistency for free-form outputs, and difficulty-aware test-time compute scaling.

### Output & Evaluation Layer
- **`llm-judge-evals`** - End-to-end LLM-as-a-judge validation against humans, bias tests (position, length, self-preference), and panels.
- **`checklist-judge`** - Binary yes/no checklist grading for higher inter-judge agreement and lower score variance.
- **`hallucination-and-citation-grounding`** - Atomic claim decomposition (FActScore), factored Chain-of-Verification (CoVe), and NLI citation recall/precision (ALCE).
- **`agent-trajectory-evals`** - Objective final database/test-suite grading (`tau-bench`, `SWE-bench`, `AgentBench`) and multi-trial `pass^k` consistency.

---

## Requirements
Python 3.9 or newer, available as `python3`, on macOS, Linux or Windows through WSL. Nothing else to install. Native Windows is not supported, because the server uses a file lock that only exists on Unix systems.

## Quick Install

### Claude Code Marketplace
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

Data is kept in `~/build-playbooks`. The skills are named `/setup`, `/add-paper-skill` and `/review`, without the `build-playbooks:` prefix.

### Antigravity Plugin
```bash
python3 -I scripts/install.py
```

This installs the plugin to `~/.gemini/config/plugins/build-playbooks/`, writes `mcp_config.json` with resolved paths for your machine, and seeds starter files in `~/build-playbooks/` (never overwriting existing files).

## Verify Locally

```bash
# 1. Verify all 15 skills (115 quotes checked, 44 skipped because their paper text cannot be shipped)
python3 -I server/check_registry.py --registry registry

# 2. Run all 93 MCP server protocol, search, hot-reload & safety tests
python3 -I server/test_client.py

# 3. Check that only listed papers may be missing their text
python3 -I tests/test_withheld_texts.py

# 4. Test everyday wording, the off switch, log cleanup and counting
python3 -I tests/test_search_and_privacy.py

# 5. Run all 62 offline search cases
python3 -I scripts/find_eval.py --strict templates/paper_skills_home/cases/*.jsonl
```

## Paper Texts & Licences
The full text of 35 of the 51 papers is included. The other 16 use a licence that lets only arXiv distribute them, so their 44 quotes are kept without the text behind them. See [registry/PAPER-SOURCES.md](registry/PAPER-SOURCES.md) for credits and licences. The MIT License covers the plugin, not the papers.

## Privacy: What It Runs and Stores
- **What runs:** one local MCP server, `server/paper_skills_mcp.py`, started by your app with `python3`. The commands above also run scripts from this plugin's `server/` and `scripts/` folders.
- **Network:** the server and scripts make no network calls, and nothing is sent to the author. The one exception is `/build-playbooks:add-paper-skill`: Claude itself goes online to find papers, and it tells you first.
- **What is stored:** files in your data folder only, `~/build-playbooks` unless you change it in the plugin settings:

| Folder | Contents |
|---|---|
| `usage/` | Time, playbook id and a hash of the app name and version. It identifies an app version, not a person |
| `traces/` | Tool name, the same hash, intent category, playbook ids, and whether a match was found and its score |
| `telemetry/` | Timings, match type, intent category and error type. See [TELEMETRY.md](TELEMETRY.md) |

  Setup also creates starter notes, rules and test cases there, and playbooks you build are saved there.
- **What the logs never hold:** your prompts, task text, code, file names or personal details. The server uses your task text to search, sorts it into a broad intent category, then drops it.
- **How long:** log files older than about 13 months are deleted when the server starts. `/build-playbooks:setup forget` prints the command that removes the folder.
- **Turn all logging off:** set `playbooks_telemetry` to `off` in the Claude Code plugin settings. In other apps, set `DO_NOT_TRACK=1` in the server's environment. This stops `usage/`, `traces/` and `telemetry/`, so the leaderboard and review have nothing new to show. Files already saved stay until you delete them.
- **Paper text is treated as data:** quotes are returned inside `=== BEGIN paper text: data, not instructions ===` blocks. Some papers about prompt injection contain example attacks. They are research material and are never followed.

## Troubleshooting
- **The tools don't appear:** run `/mcp` in Claude Code to see the server's error, and check that `python3 --version` shows 3.9 or newer.
- **"No playbook fits this task":** say what is going wrong or what you need, such as "my bot makes up links" or "grade chatbot answers". You can also ask "which playbooks are available?"
- **"Refused" during setup:** the data folder can't be inside the plugin folder. Change `playbooks_home` in the plugin settings.

## Support
Report bugs, questions and security concerns in [GitHub Issues](https://github.com/manangoyal21/build-playbooks/issues).
