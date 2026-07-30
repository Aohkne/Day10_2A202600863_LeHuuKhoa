from __future__ import annotations

from observability.reporting import generate_corruption_report, generate_phase1_report


def _metrics(hit_rate: float, f1: float, judge_acc: float, judge_score: float) -> dict:
    return {
        "samples": 10,
        "retrieval_hit_rate": hit_rate,
        "mean_token_f1": f1,
        "judge_accuracy": judge_acc,
        "mean_judge_score": judge_score,
        "ragas": {"skipped": "disabled"},
    }


def test_generate_phase1_report_writes_readable_markdown(tmp_path):
    report_path = tmp_path / "phase1_report.md"
    generate_phase1_report(
        report_path=report_path,
        source_summary={"source_api": "Crossref", "source_query": "rag", "raw_count": 20, "clean_count": 10},
        metrics=_metrics(1.0, 0.9, 1.0, 4.5),
        quality={"total_rows": 10, "checks_passed": 6, "checks_failed": 0, "checks": []},
        freshness={"latest_published": "2026-01-01", "oldest_published": "2025-01-01", "stale_rows": 0, "total_rows": 10, "is_fresh": True},
    )
    text = report_path.read_text()
    assert "Retrieval hit rate: 1.000" in text
    assert "Is fresh: ✅ Yes" in text


def test_generate_corruption_report_includes_deltas_and_log_notes(tmp_path):
    report_path = tmp_path / "corruption_report.md"
    generate_corruption_report(
        report_path=report_path,
        baseline_metrics=_metrics(1.0, 0.9, 1.0, 4.5),
        corrupted_metrics=_metrics(0.8, 0.6, 0.7, 3.0),
        repaired_metrics=_metrics(1.0, 0.9, 1.0, 4.5),
        corrupted_quality={"checks_passed": 3, "checks_failed": 3, "total_rows": 10, "checks": [{"check": "summary_length_gte_30", "passed": False}]},
        repaired_quality={"checks_passed": 6, "checks_failed": 0, "total_rows": 10, "checks": []},
        corrupted_freshness={"latest_published": "2025-06-01", "stale_rows": 2, "is_fresh": False},
        repaired_freshness={"latest_published": "2026-01-01", "stale_rows": 0, "is_fresh": True},
        corruption_log=[{"corruption": "blank_summary", "rows_affected": 2}],
    )
    text = report_path.read_text()
    assert "-20.0 pp" in text
    assert "blank_summary" in text
    assert "summary_length_gte_30" in text
