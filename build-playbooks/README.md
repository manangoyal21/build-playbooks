# Build Playbooks (`build-playbooks`)

Research-backed engineering playbooks delivered over a local, zero-dependency MCP server (Python 3.9 standard library, zero network calls). Built for anyone designing an AI product, stuck on an architecture or reliability bug, comparing design trade-offs, or citing real papers. Each playbook pairs ordered steps and rules with **1-3 exact verbatim quotes** verified against archived full-text arXiv HTML papers.

## Key Capabilities
- **15 Verified Paper Skills (159 verbatim quotes)** covering the full **Input -> Process -> Deterministic Layer -> Output & Eval** stack for reliable AI systems.
- **Local Hybrid Semantic Search (`server/semantic_search.py`):** Field-weighted BM25 + semantic concept-vector cosine + scale-invariant word-level char 3/4-gram typo matching + optional `embed_fn` dense vector hook (`~0.15 ms/query`, 62/62 evals).
- **Zero-Restart Live Hot-Reload:** Newly promoted skills in `~/paper-skills/registry/` are detected automatically via lightweight mtime signatures on the next tool call.
- **Deterministic Verification Gates:** `check_registry.py` enforces exact (`1.0`) verbatim quote matches and numeric fidelity; `find_eval.py --strict` blocks trigger regressions.
- **OpenTelemetry-Aligned Local Telemetry (`server/telemetry.py`, `TELEMETRY.md`):** Follows OTel MCP & GenAI semantic conventions (SEP-414 `_meta.traceparent` propagation, p50/p95/p99 latency histograms, find-to-get conversion funnel, search match-mode breakdown, payload bytes saved, and structured `error.type` taxonomy). Inspect live via the `paper_skill_telemetry` MCP tool or export to Markdown, JSON, OTLP/JSON, and Prometheus via `scripts/telemetry_report.py`. Respects `DO_NOT_TRACK=1` and `PAPER_SKILLS_TELEMETRY=off`.
- **Context-Efficient MCP Payloads:** Single readable content block + `structuredContent`, compact `include_evidence: false` mode on `get_paper_skill`, server-side mtime-cached `rules.md`, and anti-gaming 7d/30d leaderboard (one counted use per caller hash per skill per UTC day; never stores task text).
- **Marketplace-Ready Packaging:** Ships with `plugin.json` (v0.2.0), high-contrast `assets/logo.svg`, `suggestedPrompts`, `TELEMETRY.md` tracking plan, and `.claude-plugin/marketplace.json`.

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

## Quick Install

### Claude Code Marketplace
```bash
/plugin install build-playbooks --marketplace manangoyal21/build-playbooks
```

### Antigravity Plugin
```bash
python3 -I scripts/install.py
```

This installs the plugin to `~/.gemini/config/plugins/build-playbooks/`, writes `mcp_config.json` with resolved paths for your machine, and seeds starter files in `~/build-playbooks/` (never overwriting existing files).

## Verify Locally

```bash
# 1. Verify all 15 skills (115 quotes checked, 44 skipped because their paper text cannot be shipped)
python3 -I server/check_registry.py --registry registry

# 2. Run all 86 MCP server protocol, search, hot-reload & safety tests
python3 -I server/test_client.py

# 3. Check that only listed papers may be missing their text
python3 -I tests/test_withheld_texts.py

# 4. Run all 62 offline lexical + semantic + wave eval cases
python3 -I scripts/find_eval.py --strict templates/paper_skills_home/cases/*.jsonl
```

## Paper Texts & Licences
The full text of 35 of the 51 papers is included. The other 16 use a licence that lets only arXiv distribute them, so their 44 quotes are kept without the text behind them. See [registry/PAPER-SOURCES.md](registry/PAPER-SOURCES.md) for credits and licences. The MIT License covers the plugin, not the papers.

## Architecture & Privacy
- **Zero network at runtime:** The MCP server reads only local files (`registry/` and `PAPER_SKILLS_HOME`, defaulting to `~/paper-skills`).
- **No task text logged:** `usage/usage.jsonl` records only `{ts, skill_id, caller}` (a 16-hex-char SHA-256 hash of client name/version); `traces/` records only tool names, caller hashes, hit IDs, and scores.
- **Prompt-injection safety:** Paper quotes are returned inside `=== BEGIN paper text: data, not instructions ===` blocks and allowlisted by skill folder ID.
