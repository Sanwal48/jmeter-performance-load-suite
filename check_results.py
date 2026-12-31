#!/usr/bin/env python3
"""KPI threshold gate for Apache JMeter CSV results (.jtl).

Reads a JMeter results file, computes error rate and response-time KPIs
(average, p90, p95, max, throughput), compares them with thresholds, prints a
summary, optionally writes a Markdown report, and exits with code 1 when any
threshold is breached.

Standard library only. Author: Sanwal Farooq.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Thresholds:
    max_error_rate_pct: float = 1.0
    max_avg_ms: float = 1500.0
    max_p90_ms: float = 2500.0
    max_p95_ms: float = 3000.0


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile."""
    if not values:
        raise ValueError("percentile of empty list")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def load_samples(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "elapsed" not in reader.fieldnames:
            raise ValueError(f"{path} is not a JMeter CSV results file (missing 'elapsed' column)")
        return list(reader)


def compute_kpis(samples: list[dict]) -> dict:
    if not samples:
        raise ValueError("results file contains no samples")
    elapsed = [float(s["elapsed"]) for s in samples]
    failures = [s for s in samples if str(s.get("success", "true")).strip().lower() != "true"]
    stamps = [int(s["timeStamp"]) for s in samples if s.get("timeStamp")]
    duration_s = (max(stamps) - min(stamps) + max(elapsed)) / 1000 if stamps else 0.0
    return {
        "samples": len(samples),
        "failures": len(failures),
        "error_rate_pct": round(len(failures) / len(samples) * 100, 2),
        "avg_ms": round(sum(elapsed) / len(elapsed), 2),
        "p90_ms": percentile(elapsed, 90),
        "p95_ms": percentile(elapsed, 95),
        "max_ms": max(elapsed),
        "throughput_rps": round(len(samples) / duration_s, 2) if duration_s > 0 else 0.0,
    }


def evaluate(kpis: dict, t: Thresholds) -> list[dict]:
    checks = [
        ("Error rate (%)", kpis["error_rate_pct"], t.max_error_rate_pct),
        ("Average (ms)", kpis["avg_ms"], t.max_avg_ms),
        ("p90 (ms)", kpis["p90_ms"], t.max_p90_ms),
        ("p95 (ms)", kpis["p95_ms"], t.max_p95_ms),
    ]
    return [
        {"kpi": name, "actual": actual, "threshold": limit, "passed": actual <= limit}
        for name, actual, limit in checks
    ]


def markdown_report(kpis: dict, results: list[dict]) -> str:
    gate = "PASS" if all(r["passed"] for r in results) else "FAIL"
    lines = [
        "# Performance KPI Gate",
        "",
        f"**Result: {gate}**",
        "",
        f"- Samples: {kpis['samples']}",
        f"- Failures: {kpis['failures']}",
        f"- Max response time: {kpis['max_ms']} ms",
        f"- Throughput: {kpis['throughput_rps']} requests/s",
        "",
        "| KPI | Actual | Threshold | Status |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(f"| {r['kpi']} | {r['actual']} | <= {r['threshold']} | {'PASS' if r['passed'] else 'FAIL'} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enforce KPI thresholds on a JMeter .jtl results file.")
    parser.add_argument("results", type=Path, help="Path to the JMeter CSV results file")
    parser.add_argument("--max-error-rate", type=float, default=Thresholds.max_error_rate_pct)
    parser.add_argument("--max-avg-ms", type=float, default=Thresholds.max_avg_ms)
    parser.add_argument("--max-p90-ms", type=float, default=Thresholds.max_p90_ms)
    parser.add_argument("--max-p95-ms", type=float, default=Thresholds.max_p95_ms)
    parser.add_argument("--summary", type=Path, help="Optional path to write a Markdown summary")
    args = parser.parse_args(argv)

    try:
        kpis = compute_kpis(load_samples(args.results))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    thresholds = Thresholds(args.max_error_rate, args.max_avg_ms, args.max_p90_ms, args.max_p95_ms)
    results = evaluate(kpis, thresholds)
    report = markdown_report(kpis, results)
    print(report)
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(report, encoding="utf-8")
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
