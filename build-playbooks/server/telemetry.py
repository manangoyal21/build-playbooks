"""OpenTelemetry-aligned, privacy-preserving local telemetry for paper-skills.

Python 3.9 standard library only. Zero network calls. Non-blocking safe writes.
Follows OpenTelemetry MCP & GenAI semantic conventions (SEP-414 `_meta.traceparent`
propagation, `{mcp.method.name} {gen_ai.tool.name}` spans, low-cardinality attributes,
structured error taxonomy, and p50/p95/p99 latency histograms).

Privacy invariants:
- Strict attribute allow-list: NEVER records task text, raw arguments, user names, or paths.
- Kill switches: a `logging-off` file in the data folder, `DO_NOT_TRACK=1` or `PAPER_SKILLS_TELEMETRY=off` stop
  spans, traces and the usage log. Any one of them is enough.
- Local storage: `<PAPER_SKILLS_HOME>/telemetry/spans-<YYYY-MM>.jsonl` (mode 0600).
"""
from collections import Counter
import datetime as dt
import fcntl
import json
import math
import os
import re
import sys
import time

import skill_registry as reg

SCHEMA_VERSION = 2
OFF_FILE = "logging-off"  # written by scripts/setup.py --logging off, for apps with no plugin settings
KEEP_DAYS = 400  # logs older than about 13 months are deleted when the server starts
SPAN_FILE_RE = re.compile(r"^spans-(\d{4})-(\d{2})\.jsonl$")
TRACE_FILE_RE = re.compile(r"^(\d{4})-(\d{2})\.jsonl$")
TRACEPARENT_RE = re.compile(r"^([0-9a-f]{2})-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")

# Strict allow-list of scalar/low-cardinality span attributes (zero PII / task text)
ALLOWED_ATTRS = frozenset({
    "service.name",
    "service.version",
    "mcp.method.name",
    "mcp.protocol.version",
    "mcp.session.id",
    "caller.hash",
    "gen_ai.operation.name",
    "gen_ai.tool.name",
    "error.type",
    "paper_skills.found",
    "paper_skills.hit_count",
    "paper_skills.top_hit",
    "paper_skills.top_score",
    "paper_skills.match_mode",
    "paper_skills.intent",
    "paper_skills.skill_id",
    "paper_skills.counted",
    "paper_skills.include_evidence",
    "paper_skills.payload_bytes",
    "paper_skills.bytes_saved",
    "paper_skills.skill_count",
    "paper_skills.hot_reloaded",
    "paper_skills.sort",
    "paper_skills.session_calls",
    "paper_skills.session_errors",
})


def switched_off(home):
    return bool(home) and os.path.exists(os.path.join(home, OFF_FILE))


def is_enabled():
    if switched_off(reg.home_dir()):
        return False
    dnt = os.environ.get("DO_NOT_TRACK", "").strip().lower()
    if dnt in ("1", "true", "yes"):
        return False
    mode = ""
    for var in ("PAPER_SKILLS_TELEMETRY", "CLAUDE_PLUGIN_OPTION_PLAYBOOKS_TELEMETRY",
                "CLAUDE_PLUGIN_OPTION_PAPER_SKILLS_TELEMETRY"):
        v = os.environ.get(var, "").strip()
        if v and "${" not in v:  # unfilled ${user_config...} placeholder counts as unset -> default local
            mode = v.lower()
            break
    mode = mode or "local"
    return mode not in ("off", "0", "false", "disabled", "none")


def prune_months(folder, name_re, cutoff):
    """Delete monthly log files whose whole month ended before `cutoff`."""
    if not folder or not os.path.isdir(folder):
        return
    for name in os.listdir(folder):
        m = name_re.match(name)
        if m and (int(m.group(1)), int(m.group(2))) < (cutoff.year, cutoff.month):
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                print("build-playbooks: could not delete an old log file", file=sys.stderr)


def new_hex_id(nbytes):
    return os.urandom(nbytes).hex()


def extract_trace_context(params):
    """Extract W3C traceparent from MCP params._meta per OTel SEP-414 (unprefixed keys)."""
    meta = params.get("_meta") if isinstance(params, dict) else None
    if isinstance(meta, dict):
        tp = meta.get("traceparent")
        if isinstance(tp, str):
            m = TRACEPARENT_RE.match(tp.strip().lower())
            if m and m.group(2) != "0" * 32 and m.group(3) != "0" * 16:
                return m.group(2), m.group(3)
    return new_hex_id(16), None


# Privacy-preserving on-device use-case intent classifier (maps raw task -> allow-listed category;
# raw task text is NEVER stored or logged). The group with most cues wins; ties go to the first group listed.
# A cue ending in * matches the start of a word, any other cue matches whole words.
INTENT_CUES = (
    ("harden_secure", "injection* secure* security defend* guardrail* safeguard* polic* untrusted exfiltrat* leak* "
                      "jailbreak* attack* hack* malicious unsafe safe safety moderat* permission* dangerous block trick*"),
    ("unblock_fix", "stuck|fix*|broken|break*|keep*|noisy|fail*|degrad*|worse|lose*|losing|lost|forget*|forgot|swing*|"
                    "inconsistent*|parse error*|malformed|invalid|wrong*|debug*|diagnos*|crash*|hallucinat*|confabulat*|"
                    "makes up|make up|making up|made up|makes stuff up|makes things up|invent*|ignores|skips|loops|"
                    "not working|doesn't|does not|can't|cannot|misses|repeats"),
    ("verify_eval", "eval*|benchmark*|judge*|checklist*|rubric*|grade*|grading|score*|scoring|validat*|test*|pass^k|"
                    "verif*|fact-check*|fact check*|measure*|quality|good enough|any good"),
    ("compare_decide", "compar*|versus|vs|choos*|trade-off*|tradeoff*|which|best way|better|a/b|alternative*|or should"),
    ("research_reference", "paper*|research*|arxiv|evidence|quote*|study|studies|literature|proven method*"),
    ("build_product", "build*|design*|creat*|architect*|set up|setup|implement*|pipeline*|product|system|add|agent*|rag|"
                      "memory|workflow*|orchestrat*|from scratch"),
)


def _cue_regex(cues):
    parts = []
    for cue in (cues.split("|") if "|" in cues else cues.split()):
        body = re.escape(cue.rstrip("*"))
        parts.append(body + (r"\w*" if cue.endswith("*") else ""))
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")


INTENT_PATTERNS = tuple((name, _cue_regex(cues)) for name, cues in INTENT_CUES)


def classify_intent(task):
    """Classify a task locally into a general builder JTBD intent bucket without retaining text."""
    low = (task or "").lower().replace("\u2019", "'")
    best_intent, best_hits = "general_discovery", 0
    for intent, pattern in INTENT_PATTERNS:
        hits = len(set(pattern.findall(low)))
        if hits > best_hits:
            best_intent, best_hits = intent, hits
    return best_intent


def classify_match_mode(why_list):
    """Classify search hit match mode from explainability tags without logging query text."""
    if not why_list:
        return "none"
    has_sem = any(w.startswith("~") and w != "~fuzzy" for w in why_list)
    has_fuzzy = "~fuzzy" in why_list
    has_lex = any(not w.startswith("~") for w in why_list)
    if has_fuzzy and not has_lex:
        return "fuzzy"
    if has_sem and has_lex:
        return "hybrid"
    if has_sem:
        return "semantic"
    return "lexical"


def _sanitize_attrs(attrs):
    out = {}
    for k, v in (attrs or {}).items():
        if k not in ALLOWED_ATTRS or v is None:
            continue
        if isinstance(v, (bool, int, float)):
            out[k] = v
        elif isinstance(v, str):
            out[k] = v[:80]
    return out


class TelemetryCollector:
    """Non-blocking, OTel-aligned local span collector for a single MCP server session."""

    def __init__(self, home_dir, service_name="build-playbooks", service_version="0.3.4"):
        self.telemetry_dir = os.path.join(home_dir, "telemetry") if home_dir else None
        self.service_name = service_name
        self.service_version = service_version
        self.session_id = new_hex_id(8)
        self.protocol_version = None
        self.session_start_ns = time.time_ns()
        self.session_start_mono = time.perf_counter()
        self.session_calls = 0
        self.session_errors = 0
        self.hot_reloads = 0

    def emit_span(self, name, start_ns, duration_ms, attrs, trace_id=None, parent_span_id=None, status="OK"):
        if not self.telemetry_dir or not is_enabled():
            return
        end_ns = start_ns + int(max(0.0, duration_ms) * 1_000_000)
        base_attrs = {
            "service.name": self.service_name,
            "service.version": self.service_version,
            "mcp.session.id": self.session_id,
            "mcp.protocol.version": self.protocol_version,
        }
        base_attrs.update(attrs or {})
        span = {
            "schema_version": SCHEMA_VERSION,
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "start_time_unix_nano": start_ns,
            "end_time_unix_nano": end_ns,
            "duration_ms": round(duration_ms, 3),
            "trace_id": trace_id or new_hex_id(16),
            "span_id": new_hex_id(8),
            "parent_span_id": parent_span_id,
            "name": str(name)[:80],
            "kind": "SERVER",
            "status": "ERROR" if status == "ERROR" else "OK",
            "attributes": _sanitize_attrs(base_attrs),
        }
        try:
            os.makedirs(self.telemetry_dir, mode=0o700, exist_ok=True)
            fname = "spans-" + dt.datetime.now(dt.timezone.utc).strftime("%Y-%m") + ".jsonl"
            path = os.path.join(self.telemetry_dir, fname)
            with open(path, "a", encoding="utf-8") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                try:
                    f.write(json.dumps(span, ensure_ascii=True) + "\n")
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        except OSError:
            print("paper-skills: could not write telemetry span", file=sys.stderr)

    def emit_session_end(self, caller_hash):
        dur_ms = (time.perf_counter() - self.session_start_mono) * 1000.0
        self.emit_span(
            name="mcp.session",
            start_ns=self.session_start_ns,
            duration_ms=dur_ms,
            attrs={
                "mcp.method.name": "session/close",
                "caller.hash": caller_hash,
                "paper_skills.session_calls": self.session_calls,
                "paper_skills.session_errors": self.session_errors,
            },
        )


# ---------------- aggregation & export ----------------

def read_spans(telemetry_dir, days=30):
    if not telemetry_dir or not os.path.isdir(telemetry_dir):
        return []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    rows = []
    for name in sorted(os.listdir(telemetry_dir)):
        if not (name.startswith("spans-") and name.endswith(".jsonl")):
            continue
        path = os.path.join(telemetry_dir, name)
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        ts = dt.datetime.fromisoformat(r["ts"])
                        if ts.tzinfo is None:
                            ts = ts.replace(tzinfo=dt.timezone.utc)
                        if ts >= cutoff:
                            rows.append(r)
                    except (ValueError, KeyError, TypeError):
                        continue
        except OSError:
            continue
    return rows


def _percentile(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 3)
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return round(sorted_vals[lo], 3)
    val = sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)
    return round(val, 3)


def summarize(telemetry_dir, days=30):
    spans = read_spans(telemetry_dir, days=days)
    sessions = set()
    callers = set()
    tool_lat = {}
    tool_calls = Counter()
    tool_errors = Counter()
    error_taxonomy = Counter()
    match_modes = Counter()
    intent_calls = Counter()
    intent_hits = Counter()
    skill_shown = Counter()
    skill_reads = Counter()
    find_total = 0
    find_hits = 0
    get_total = 0
    get_compact = 0
    get_counted = 0
    hot_reloads = 0
    total_payload_bytes = 0
    total_bytes_saved = 0
    session_durs = []
    open_find = {}  # session -> playbook shown first by its latest search, until a playbook is opened
    converted = 0
    skill_converted = Counter()

    for sp in sorted(spans, key=lambda s: s.get("start_time_unix_nano") or 0):
        attrs = sp.get("attributes") or {}
        sid = attrs.get("mcp.session.id")
        if sid:
            sessions.add(sid)
        ch = attrs.get("caller.hash")
        if ch:
            callers.add(ch)
        if attrs.get("paper_skills.hot_reloaded"):
            hot_reloads += 1
        method = attrs.get("mcp.method.name")
        if method == "session/close":
            session_durs.append(float(sp.get("duration_ms", 0.0)))
            continue

        err = attrs.get("error.type")
        if err:
            error_taxonomy[err] += 1

        if method == "tools/call":
            tname = attrs.get("gen_ai.tool.name") or "unknown"
            tool_calls[tname] += 1
            tool_lat.setdefault(tname, []).append(float(sp.get("duration_ms", 0.0)))
            if sp.get("status") == "ERROR" or err:
                tool_errors[tname] += 1

            total_payload_bytes += int(attrs.get("paper_skills.payload_bytes") or 0)
            total_bytes_saved += int(attrs.get("paper_skills.bytes_saved") or 0)

            if tname == "find_paper_skill" and not err:
                find_total += 1
                intent = attrs.get("paper_skills.intent") or "general_discovery"
                intent_calls[intent] += 1
                open_find.pop(sid, None)
                if attrs.get("paper_skills.found"):
                    find_hits += 1
                    intent_hits[intent] += 1
                    top = attrs.get("paper_skills.top_hit")
                    open_find[sid] = top
                    if top:
                        skill_shown[top] += 1
                    mm = attrs.get("paper_skills.match_mode")
                    if mm:
                        match_modes[mm] += 1
                else:
                    match_modes["zero_hit"] += 1
            elif tname == "get_paper_skill" and not err:
                get_total += 1
                if attrs.get("paper_skills.include_evidence") is False:
                    get_compact += 1
                if attrs.get("paper_skills.counted"):
                    get_counted += 1
                sk = attrs.get("paper_skills.skill_id")
                if sk:
                    skill_reads[sk] += 1
                if sid in open_find:
                    converted += 1
                    if open_find.pop(sid) == sk:
                        skill_converted[sk] += 1

    tools_summary = {}
    for tname in sorted(tool_calls):
        vals = sorted(tool_lat.get(tname, []))
        c = tool_calls[tname]
        e = tool_errors[tname]
        tools_summary[tname] = {
            "calls": c,
            "errors": e,
            "error_rate": round(e / c, 4) if c else 0.0,
            "p50_ms": _percentile(vals, 50),
            "p95_ms": _percentile(vals, 95),
            "p99_ms": _percentile(vals, 99),
        }

    ctr = round(converted / find_hits, 4) if find_hits else 0.0
    zero_hit_rate = round((find_total - find_hits) / find_total, 4) if find_total else 0.0
    compact_rate = round(get_compact / get_total, 4) if get_total else 0.0
    session_durs.sort()

    per_skill_ctr = []
    for sk in sorted(set(skill_shown) | set(skill_reads)):
        sh = skill_shown[sk]
        rd = skill_reads[sk]
        per_skill_ctr.append({
            "skill_id": sk,
            "shown_top1": sh,
            "reads": rd,
            "ctr": round(skill_converted[sk] / sh, 4) if sh else None,
        })

    intent_funnel = {}
    for intent in sorted(intent_calls):
        ic = intent_calls[intent]
        ih = intent_hits[intent]
        intent_funnel[intent] = {
            "calls": ic,
            "hits": ih,
            "zero_hit_rate": round((ic - ih) / ic, 4) if ic else 0.0,
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "window_days": days,
        "telemetry_enabled": is_enabled(),
        "total_spans": len(spans),
        "sessions": len(sessions),
        "unique_callers": len(callers),
        "session_p50_ms": _percentile(session_durs, 50),
        "funnel": {
            "find_calls": find_total,
            "find_hits": find_hits,
            "zero_hit_rate": zero_hit_rate,
            "get_calls": get_total,
            "counted_uses": get_counted,
            "find_to_get_ctr": ctr,
            "finds_followed_by_read": converted,
            "compact_fetch_rate": compact_rate,
        },
        "efficiency": {
            "payload_bytes": total_payload_bytes,
            "bytes_saved": total_bytes_saved,
            "hot_reloads": hot_reloads,
        },
        "match_modes": dict(match_modes),
        "intent_funnel": intent_funnel,
        "tools": tools_summary,
        "errors": dict(error_taxonomy),
        "per_skill_funnel": per_skill_ctr,
    }


def _otlp_attr(k, v):
    if isinstance(v, bool):
        return {"key": k, "value": {"boolValue": v}}
    if isinstance(v, int):
        return {"key": k, "value": {"intValue": str(v)}}
    if isinstance(v, float):
        return {"key": k, "value": {"doubleValue": v}}
    return {"key": k, "value": {"stringValue": str(v)}}


def to_otlp_json(spans, service_name="build-playbooks", service_version="0.3.4"):
    """Export spans as standard OpenTelemetry OTLP/JSON resourceSpans."""
    otlp_spans = []
    for sp in spans:
        attrs = sp.get("attributes") or {}
        entry = {
            "traceId": sp.get("trace_id", ""),
            "spanId": sp.get("span_id", ""),
            "name": sp.get("name", ""),
            "kind": 2,  # SPAN_KIND_SERVER
            "startTimeUnixNano": str(sp.get("start_time_unix_nano", 0)),
            "endTimeUnixNano": str(sp.get("end_time_unix_nano", 0)),
            "attributes": [_otlp_attr(k, v) for k, v in sorted(attrs.items())],
            "status": {"code": 2 if sp.get("status") == "ERROR" else 1},
        }
        if sp.get("parent_span_id"):
            entry["parentSpanId"] = sp["parent_span_id"]
        otlp_spans.append(entry)
    return {
        "resourceSpans": [{
            "resource": {
                "attributes": [
                    _otlp_attr("service.name", service_name),
                    _otlp_attr("service.version", service_version),
                    _otlp_attr("telemetry.sdk.name", "paper-skills-stdlib-otel"),
                ]
            },
            "scopeSpans": [{
                "scope": {"name": "paper-skills.mcp", "version": service_version},
                "spans": otlp_spans,
            }],
        }]
    }


def to_prometheus(summary):
    """Export aggregated summary in Prometheus text exposition format."""
    lines = [
        "# HELP paper_skills_tool_calls_total Total MCP tool calls in window.",
        "# TYPE paper_skills_tool_calls_total counter",
    ]
    for tname, st in summary["tools"].items():
        lines.append(f'paper_skills_tool_calls_total{{tool="{tname}"}} {st["calls"]}')
    lines += [
        "# HELP mcp_server_operation_duration_ms MCP tool latency quantiles in milliseconds.",
        "# TYPE mcp_server_operation_duration_ms summary",
    ]
    for tname, st in summary["tools"].items():
        lines.append(f'mcp_server_operation_duration_ms{{tool="{tname}",quantile="0.5"}} {st["p50_ms"]}')
        lines.append(f'mcp_server_operation_duration_ms{{tool="{tname}",quantile="0.95"}} {st["p95_ms"]}')
        lines.append(f'mcp_server_operation_duration_ms{{tool="{tname}",quantile="0.99"}} {st["p99_ms"]}')
    f = summary["funnel"]
    e = summary["efficiency"]
    lines += [
        "# HELP paper_skills_find_zero_hit_ratio Share of find_paper_skill calls with no match.",
        "# TYPE paper_skills_find_zero_hit_ratio gauge",
        f'paper_skills_find_zero_hit_ratio {f["zero_hit_rate"]}',
        "# HELP paper_skills_find_to_get_ctr Share of find hits followed by a get_paper_skill read in the same session.",
        "# TYPE paper_skills_find_to_get_ctr gauge",
        f'paper_skills_find_to_get_ctr {f["find_to_get_ctr"]}',
        "# HELP paper_skills_bytes_saved_total Estimated payload bytes saved via compact responses.",
        "# TYPE paper_skills_bytes_saved_total counter",
        f'paper_skills_bytes_saved_total {e["bytes_saved"]}',
        "# HELP paper_skills_errors_total Total errors by structured error.type.",
        "# TYPE paper_skills_errors_total counter",
    ]
    for etype, cnt in sorted(summary["errors"].items()):
        lines.append(f'paper_skills_errors_total{{error_type="{etype}"}} {cnt}')
    lines += [
        "# HELP paper_skills_intent_calls_total Total find calls bucketed by privacy-preserving builder intent.",
        "# TYPE paper_skills_intent_calls_total counter",
    ]
    for intent, ist in sorted((summary.get("intent_funnel") or {}).items()):
        lines.append(f'paper_skills_intent_calls_total{{intent="{intent}"}} {ist["calls"]}')
    lines += [
        "# HELP paper_skills_intent_zero_hit_ratio Zero-hit gap rate per builder intent.",
        "# TYPE paper_skills_intent_zero_hit_ratio gauge",
    ]
    for intent, ist in sorted((summary.get("intent_funnel") or {}).items()):
        lines.append(f'paper_skills_intent_zero_hit_ratio{{intent="{intent}"}} {ist["zero_hit_rate"]}')
    return "\n".join(lines) + "\n"


def to_markdown(summary):
    """Render a concise Markdown telemetry dashboard."""
    f = summary["funnel"]
    e = summary["efficiency"]
    lines = [
        f"## Build Playbooks Telemetry ({summary['window_days']}d window)",
        f"- **Sessions / App Versions / Spans:** {summary['sessions']} / {summary['unique_callers']} / {summary['total_spans']} (enabled: `{summary['telemetry_enabled']}`)",
        f"- **Funnel:** {f['find_calls']} finds -> {f['find_hits']} hits ({f['zero_hit_rate']*100:.1f}% zero-hit gap) -> {f['finds_followed_by_read']} followed by a read ({f['find_to_get_ctr']*100:.1f}%); {f['get_calls']} reads in total, {f['counted_uses']} counted as uses",
        f"- **Efficiency:** {e['payload_bytes']} B served, {e['bytes_saved']} B saved ({f['compact_fetch_rate']*100:.1f}% compact fetches), {e['hot_reloads']} hot-reloads",
    ]
    if summary["match_modes"]:
        mm = ", ".join(f"{k}: {v}" for k, v in sorted(summary["match_modes"].items()))
        lines.append(f"- **Search Match Modes:** {mm}")
    if summary.get("intent_funnel"):
        lines += ["", "| Builder Intent | Calls | Hits | Zero-Hit Gap |", "|---|---:|---:|---:|"]
        for intent, ist in sorted(summary["intent_funnel"].items(), key=lambda kv: (-kv[1]["calls"], kv[0])):
            lines.append(f"| `{intent}` | {ist['calls']} | {ist['hits']} | {ist['zero_hit_rate']*100:.1f}% |")
    if summary["tools"]:
        lines += ["", "| Tool | Calls | Errors | p50 ms | p95 ms | p99 ms |", "|---|---:|---:|---:|---:|---:|"]
        for tname, st in summary["tools"].items():
            lines.append(f"| `{tname}` | {st['calls']} | {st['errors']} | {st['p50_ms']:.2f} | {st['p95_ms']:.2f} | {st['p99_ms']:.2f} |")
    if summary["errors"]:
        errs = ", ".join(f"`{k}`: {v}" for k, v in sorted(summary["errors"].items()))
        lines += ["", f"- **Errors by `error.type`:** {errs}"]
    return "\n".join(lines)
