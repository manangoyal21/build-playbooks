# Telemetry & Privacy Tracking Plan (`build-playbooks`)

**Build Playbooks** (`build-playbooks`) includes local-first, **OpenTelemetry (OTel) MCP & GenAI semantic convention**-aligned telemetry with zero network calls and strict zero-PII guarantees.

## Privacy Guarantees (What Is NEVER Collected)
- **Zero network transmission:** Spans are written strictly to local disk (`<PAPER_SKILLS_HOME>/telemetry/spans-<YYYY-MM>.jsonl`, file mode `0600`).
- **Strict allow-list:** Task prompts, raw user arguments, file paths, usernames, email addresses, and error stack traces are **never** recorded.
- **App versions, not people:** Caller IDs are 16-hex-character SHA-256 digests of MCP `clientInfo` (`name` + `version`) only. Everyone on the same app version has the same ID, so the count of IDs is not a count of users.
- **Automatic cleanup:** Monthly log files older than about 13 months (400 days) are deleted when the server starts.
- **Off switches:** Any one of these stops every log the plugin writes (`usage/`, `traces/` and `telemetry/`):
  - `/playbooks-setup logging off` in Grok Build, or `/build-playbooks:playbooks-setup logging off` in Claude Code. It writes a file named `logging-off` in the data folder and works without a restart. `logging on` removes it.
  - `playbooks_telemetry` set to `off` in the Claude Code plugin settings.
  - `DO_NOT_TRACK=1` or `PAPER_SKILLS_TELEMETRY=off` in the server's environment.

## OpenTelemetry Semantic Alignment
- **W3C Trace Context Propagation (SEP-414):** Reads unprefixed `traceparent` from MCP `params._meta` to link spans into outer agent traces; generates compliant 32-hex `trace_id` and 16-hex `span_id` otherwise.
- **Span Naming:** `{mcp.method.name} {gen_ai.tool.name}` (e.g., `tools/call find_paper_skill`, `initialize`, `tools/list`, `mcp.session`).
- **Allow-Listed Attributes:**
  - Core MCP/OTel: `service.name`, `service.version`, `mcp.method.name`, `mcp.protocol.version`, `mcp.session.id`, `gen_ai.operation.name`, `gen_ai.tool.name`, `caller.hash`.
  - Search & Funnel: `paper_skills.found`, `paper_skills.hit_count`, `paper_skills.top_hit`, `paper_skills.top_score`, `paper_skills.match_mode` (`lexical` | `semantic` | `fuzzy` | `hybrid`), `paper_skills.intent` (on-device JTBD bucket: `build_product`, `unblock_fix`, `compare_decide`, `verify_eval`, `harden_secure`, `research_reference`, `general_discovery`), `paper_skills.skill_id`, `paper_skills.counted`.
  - Efficiency: `paper_skills.include_evidence`, `paper_skills.payload_bytes`, `paper_skills.bytes_saved`, `paper_skills.hot_reloaded`, `paper_skills.skill_count`.
  - Structured Error Taxonomy (`error.type`): `protocol_error`, `validation_error`, `security_rejected_id`, `internal_tool_error`.

## How the Main Numbers Are Counted
- **Conversion rate:** the share of searches with a match that were followed by opening a playbook in the same session. It cannot exceed 100%.
- **Intent:** a broad label chosen by whole-word cues on your machine. It is a rough guide, not an exact measure.
- **App versions:** distinct app name and version pairs seen, not people.

## Viewing & Exporting Telemetry
- **In chat (MCP tool):** Call `paper_skill_telemetry` (`{"days": 30, "format": "summary"}` or `"prometheus"`).
- **CLI Dashboard & Exporters:**
  ```bash
  python3 -I scripts/telemetry_report.py --format md    # Markdown dashboard (funnel, p50/p95/p99, errors)
  python3 -I scripts/telemetry_report.py --format json  # Structured JSON metrics
  python3 -I scripts/telemetry_report.py --format otlp  # Standard OTLP/JSON resourceSpans
  python3 -I scripts/telemetry_report.py --format prom  # Prometheus exposition format
  ```
