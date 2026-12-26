"""CLI dashboard and exporter for paper-skills OpenTelemetry-aligned local telemetry.

Python 3.9 standard library only. Never makes network calls.

  python3 -I scripts/telemetry_report.py                       # Markdown dashboard (30d)
  python3 -I scripts/telemetry_report.py --format json         # JSON summary
  python3 -I scripts/telemetry_report.py --format otlp         # OpenTelemetry OTLP/JSON spans
  python3 -I scripts/telemetry_report.py --format prom         # Prometheus text exposition
"""
import argparse
import json
import os
import sys

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PLUGIN, "server"))
import skill_registry as reg  # noqa: E402
import telemetry as tel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Inspect or export paper-skills local telemetry.")
    ap.add_argument("--home", default=None, help="Data folder (defaults to PAPER_SKILLS_HOME or ~/build-playbooks)")
    ap.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30)")
    ap.add_argument("--format", choices=("md", "json", "otlp", "prom"), default="md", help="Output format")
    a = ap.parse_args(argv)

    home = os.path.realpath(os.path.expanduser(a.home)) if a.home else reg.home_dir()
    tdir = os.path.join(home, "telemetry") if home else None

    if a.format == "otlp":
        spans = tel.read_spans(tdir, days=a.days)
        print(json.dumps(tel.to_otlp_json(spans), indent=2))
        return 0

    summary = tel.summarize(tdir, days=a.days)
    if a.format == "json":
        print(json.dumps(summary, indent=2))
    elif a.format == "prom":
        sys.stdout.write(tel.to_prometheus(summary))
    else:
        print(tel.to_markdown(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
