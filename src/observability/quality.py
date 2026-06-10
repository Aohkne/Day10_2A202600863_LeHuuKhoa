from __future__ import annotations

from typing import Any

import pandas as pd

from core.config import Settings
from core.utils import write_json


def run_data_quality_checks(df: pd.DataFrame, settings: Settings, report_name: str) -> dict[str, Any]:
    """Run data quality checks and save results."""
    checks: list[dict[str, Any]] = []

    # 1. Row count check
    row_count = len(df)
    checks.append({
        "check": "row_count_gte_4",
        "passed": row_count >= 4,
        "value": row_count,
        "threshold": 4,
    })

    # 2. paper_id not null
    null_ids = int(df["paper_id"].isna().sum()) if "paper_id" in df.columns else row_count
    checks.append({
        "check": "paper_id_not_null",
        "passed": null_ids == 0,
        "null_count": null_ids,
    })

    # 3. paper_id unique
    dup_ids = int(df["paper_id"].duplicated().sum()) if "paper_id" in df.columns else 0
    checks.append({
        "check": "paper_id_unique",
        "passed": dup_ids == 0,
        "duplicate_count": dup_ids,
    })

    # 4. title not null
    null_titles = int(df["title"].isna().sum() + (df["title"] == "").sum()) if "title" in df.columns else row_count
    checks.append({
        "check": "title_not_null",
        "passed": null_titles == 0,
        "null_count": null_titles,
    })

    # 5. summary length >= 30 chars
    if "summary" in df.columns:
        short_summaries = int((df["summary"].fillna("").str.len() < 30).sum())
    else:
        short_summaries = row_count
    checks.append({
        "check": "summary_length_gte_30",
        "passed": short_summaries == 0,
        "short_count": short_summaries,
    })

    # 6. Freshness: age_days within threshold
    if "age_days" in df.columns:
        stale = int((df["age_days"] > settings.freshness_threshold_days).sum())
    else:
        stale = 0
    checks.append({
        "check": "freshness_within_threshold",
        "passed": stale == 0,
        "stale_count": stale,
        "threshold_days": settings.freshness_threshold_days,
    })

    passed = sum(1 for c in checks if c["passed"])
    failed = len(checks) - passed
    result: dict[str, Any] = {
        "report_name": report_name,
        "total_rows": row_count,
        "checks_passed": passed,
        "checks_failed": failed,
        "checks": checks,
    }

    # Save to quality dir
    out_path = settings.paths.quality_dir / f"{report_name}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(out_path, result)

    return result


def build_freshness_report(df: pd.DataFrame, settings: Settings, report_path) -> dict[str, Any]:
    """Build freshness report and save as JSON."""
    total_rows = len(df)

    if "published" in df.columns and not df.empty:
        valid_dates = df["published"].dropna().replace("", pd.NA).dropna()
        latest_published = valid_dates.max() if len(valid_dates) > 0 else ""
        oldest_published = valid_dates.min() if len(valid_dates) > 0 else ""
    else:
        latest_published = ""
        oldest_published = ""

    if "age_days" in df.columns and not df.empty:
        stale_rows = int((df["age_days"] > settings.freshness_threshold_days).sum())
    else:
        stale_rows = 0

    is_fresh = stale_rows == 0 and latest_published != ""

    payload: dict[str, Any] = {
        "latest_published": latest_published,
        "oldest_published": oldest_published,
        "stale_rows": stale_rows,
        "total_rows": total_rows,
        "freshness_threshold_days": settings.freshness_threshold_days,
        "is_fresh": is_fresh,
    }

    from pathlib import Path
    report_path = Path(report_path)
    write_json(report_path, payload)
    return payload
