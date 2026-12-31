"""Unit tests for the JMeter KPI threshold checker."""
import csv
from pathlib import Path

import pytest

import check_results as cr

HERE = Path(__file__).parent
SAMPLE = HERE / "sample-results.jtl"


def write_jtl(path: Path, rows: list[tuple[int, int, bool]]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["timeStamp", "elapsed", "label", "responseCode", "success"])
        for stamp, elapsed, ok in rows:
            writer.writerow([stamp, elapsed, "GET /posts", 200 if ok else 500, str(ok).lower()])
    return path


def test_sample_results_pass_default_thresholds():
    kpis = cr.compute_kpis(cr.load_samples(SAMPLE))
    results = cr.evaluate(kpis, cr.Thresholds())
    assert kpis["samples"] == 30
    assert kpis["error_rate_pct"] == 0
    assert all(r["passed"] for r in results)
    assert cr.main([str(SAMPLE)]) == 0


def test_percentile_nearest_rank():
    values = list(range(1, 101))
    assert cr.percentile(values, 90) == 90
    assert cr.percentile(values, 95) == 95
    assert cr.percentile([42], 95) == 42


def test_error_rate_breach_fails_gate(tmp_path):
    rows = [(1000 + i * 100, 200, i >= 2) for i in range(10)]  # 20% failures
    jtl = write_jtl(tmp_path / "errors.jtl", rows)
    kpis = cr.compute_kpis(cr.load_samples(jtl))
    assert kpis["error_rate_pct"] == 20.0
    assert cr.main([str(jtl)]) == 1


def test_slow_responses_breach_p95(tmp_path):
    rows = [(1000 + i * 100, 300, True) for i in range(18)] + [(3000, 4500, True), (3100, 5000, True)]
    jtl = write_jtl(tmp_path / "slow.jtl", rows)
    results = cr.evaluate(cr.compute_kpis(cr.load_samples(jtl)), cr.Thresholds())
    p95 = next(r for r in results if r["kpi"] == "p95 (ms)")
    assert not p95["passed"]


def test_custom_threshold_flags(tmp_path):
    rows = [(1000 + i * 100, 800, True) for i in range(10)]
    jtl = write_jtl(tmp_path / "ok.jtl", rows)
    assert cr.main([str(jtl), "--max-avg-ms", "500"]) == 1
    assert cr.main([str(jtl), "--max-avg-ms", "900"]) == 0


def test_summary_file_is_written(tmp_path):
    summary = tmp_path / "out" / "kpi-summary.md"
    assert cr.main([str(SAMPLE), "--summary", str(summary)]) == 0
    text = summary.read_text(encoding="utf-8")
    assert "**Result: PASS**" in text
    assert "| p95 (ms) |" in text


def test_invalid_file_returns_error_code(tmp_path):
    bad = tmp_path / "bad.jtl"
    bad.write_text("foo,bar\n1,2\n", encoding="utf-8")
    assert cr.main([str(bad)]) == 2
    assert cr.main([str(tmp_path / "missing.jtl")]) == 2


def test_empty_results_raise(tmp_path):
    empty = write_jtl(tmp_path / "empty.jtl", [])
    with pytest.raises(ValueError):
        cr.compute_kpis(cr.load_samples(empty))
