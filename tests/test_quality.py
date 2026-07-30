from __future__ import annotations

from types import SimpleNamespace

import pandas as pd

from observability.quality import build_freshness_report, run_data_quality_checks


def make_settings(tmp_path, freshness_threshold_days: int = 180):
    return SimpleNamespace(
        freshness_threshold_days=freshness_threshold_days,
        paths=SimpleNamespace(quality_dir=tmp_path),
    )


def make_df(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)


GOOD_ROWS = [
    {"paper_id": f"p{i}", "title": f"Title {i}", "summary": "x" * 40, "age_days": 10}
    for i in range(5)
]


def test_all_checks_pass_on_clean_data(tmp_path):
    df = make_df(GOOD_ROWS)
    result = run_data_quality_checks(df, make_settings(tmp_path), "unit_test_quality")
    assert result["checks_failed"] == 0
    assert result["checks_passed"] == len(result["checks"])
    assert (tmp_path / "unit_test_quality.json").exists()


def test_duplicate_paper_id_fails_uniqueness_check(tmp_path):
    rows = GOOD_ROWS.copy()
    rows.append(dict(rows[0]))
    df = make_df(rows)
    result = run_data_quality_checks(df, make_settings(tmp_path), "dup_quality")
    check = next(c for c in result["checks"] if c["check"] == "paper_id_unique")
    assert check["passed"] is False
    assert check["duplicate_count"] == 1


def test_short_summary_fails_length_check(tmp_path):
    rows = GOOD_ROWS.copy()
    rows[0] = {**rows[0], "summary": "too short"}
    df = make_df(rows)
    result = run_data_quality_checks(df, make_settings(tmp_path), "short_quality")
    check = next(c for c in result["checks"] if c["check"] == "summary_length_gte_30")
    assert check["passed"] is False
    assert check["short_count"] == 1


def test_row_count_below_threshold_fails(tmp_path):
    df = make_df(GOOD_ROWS[:2])
    result = run_data_quality_checks(df, make_settings(tmp_path), "small_quality")
    check = next(c for c in result["checks"] if c["check"] == "row_count_gte_4")
    assert check["passed"] is False


def test_freshness_report_flags_stale_rows(tmp_path):
    rows = GOOD_ROWS.copy()
    rows[0] = {**rows[0], "age_days": 400, "published": "2025-01-01"}
    for i, row in enumerate(rows[1:], start=1):
        rows[i] = {**row, "published": "2026-06-01"}
    df = make_df(rows)
    settings = make_settings(tmp_path)
    report = build_freshness_report(df, settings, tmp_path / "freshness.json")
    assert report["stale_rows"] == 1
    assert report["is_fresh"] is False


def test_freshness_report_all_fresh(tmp_path):
    rows = [{**row, "published": "2026-06-01"} for row in GOOD_ROWS]
    df = make_df(rows)
    settings = make_settings(tmp_path)
    report = build_freshness_report(df, settings, tmp_path / "freshness.json")
    assert report["stale_rows"] == 0
    assert report["is_fresh"] is True
