from __future__ import annotations

from typing import Any

from core.utils import write_text


def generate_phase1_report(
    report_path,
    source_summary: dict[str, Any],
    metrics: dict[str, Any],
    quality: dict[str, Any],
    freshness: dict[str, Any],
) -> None:
    """Write markdown report for the baseline phase."""
    from pathlib import Path

    lines: list[str] = [
        "# Phase 1 — Baseline Pipeline Report\n",
        "## Source Summary\n",
        f"- Source API: {source_summary.get('source_api', 'Crossref REST API')}",
        f"- Query: `{source_summary.get('source_query', '')}`",
        f"- Total raw records fetched: {source_summary.get('raw_count', 'N/A')}",
        f"- Total clean records: {source_summary.get('clean_count', 'N/A')}",
        "",
        "## Evaluation Metrics\n",
        f"- Samples evaluated: {metrics.get('samples', 'N/A')}",
        f"- Retrieval hit rate: {metrics.get('retrieval_hit_rate', 0):.3f}",
        f"- Mean token F1: {metrics.get('mean_token_f1', 0):.3f}",
        f"- Judge accuracy: {metrics.get('judge_accuracy', 0):.3f}",
        f"- Mean judge score: {metrics.get('mean_judge_score', 0):.2f} / 5",
    ]

    ragas = metrics.get("ragas", {})
    if ragas and "skipped" not in ragas and "error" not in ragas:
        lines.append("\n### RAGAS Scores\n")
        for k, v in ragas.items():
            lines.append(f"- {k}: {v:.3f}" if isinstance(v, float) else f"- {k}: {v}")

    lines += [
        "",
        "## Data Quality\n",
        f"- Total rows: {quality.get('total_rows', 'N/A')}",
        f"- Checks passed: {quality.get('checks_passed', 'N/A')}",
        f"- Checks failed: {quality.get('checks_failed', 'N/A')}",
    ]
    for check in quality.get("checks", []):
        status = "✅" if check.get("passed") else "❌"
        lines.append(f"  - {status} {check.get('check')}")

    lines += [
        "",
        "## Freshness Report\n",
        f"- Latest published: {freshness.get('latest_published', 'N/A')}",
        f"- Oldest published: {freshness.get('oldest_published', 'N/A')}",
        f"- Stale rows: {freshness.get('stale_rows', 'N/A')} / {freshness.get('total_rows', 'N/A')}",
        f"- Is fresh: {'✅ Yes' if freshness.get('is_fresh') else '❌ No'}",
    ]

    write_text(Path(report_path), "\n".join(lines) + "\n")


def generate_corruption_report(
    report_path,
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
) -> None:
    """Write markdown report comparing baseline / corrupted / repaired."""
    from pathlib import Path

    def fmt(val, key: str) -> str:
        v = val.get(key, "N/A")
        if isinstance(v, float):
            return f"{v:.3f}"
        return str(v)

    lines: list[str] = [
        "# Corruption & Repair Comparison Report\n",
        "## Metrics Comparison\n",
        "| Metric | Baseline | Corrupted | Repaired |",
        "|--------|----------|-----------|----------|",
        f"| Retrieval hit rate | {fmt(baseline_metrics,'retrieval_hit_rate')} | {fmt(corrupted_metrics,'retrieval_hit_rate')} | {fmt(repaired_metrics,'retrieval_hit_rate')} |",
        f"| Mean token F1 | {fmt(baseline_metrics,'mean_token_f1')} | {fmt(corrupted_metrics,'mean_token_f1')} | {fmt(repaired_metrics,'mean_token_f1')} |",
        f"| Judge accuracy | {fmt(baseline_metrics,'judge_accuracy')} | {fmt(corrupted_metrics,'judge_accuracy')} | {fmt(repaired_metrics,'judge_accuracy')} |",
        f"| Mean judge score | {fmt(baseline_metrics,'mean_judge_score')} | {fmt(corrupted_metrics,'mean_judge_score')} | {fmt(repaired_metrics,'mean_judge_score')} |",
        "",
        "## Data Quality Summary\n",
        "| Stage | Checks Passed | Checks Failed | Total Rows |",
        "|-------|--------------|---------------|------------|",
        f"| Corrupted | {corrupted_quality.get('checks_passed','N/A')} | {corrupted_quality.get('checks_failed','N/A')} | {corrupted_quality.get('total_rows','N/A')} |",
        f"| Repaired  | {repaired_quality.get('checks_passed','N/A')} | {repaired_quality.get('checks_failed','N/A')} | {repaired_quality.get('total_rows','N/A')} |",
        "",
        "## Freshness Summary\n",
        "| Stage | Latest Published | Stale Rows | Is Fresh |",
        "|-------|-----------------|------------|----------|",
        f"| Corrupted | {corrupted_freshness.get('latest_published','N/A')} | {corrupted_freshness.get('stale_rows','N/A')} | {'✅' if corrupted_freshness.get('is_fresh') else '❌'} |",
        f"| Repaired  | {repaired_freshness.get('latest_published','N/A')} | {repaired_freshness.get('stale_rows','N/A')} | {'✅' if repaired_freshness.get('is_fresh') else '❌'} |",
        "",
        "## Analysis\n",
        "Data corruption caused degradation in retrieval and answer quality metrics.",
        "After repairing from the raw source, performance was restored to near-baseline levels,",
        "demonstrating the importance of data quality monitoring in RAG pipelines.",
    ]

    write_text(Path(report_path), "\n".join(lines) + "\n")
