from __future__ import annotations

from datetime import datetime, timezone

from ingestion.cleaning import build_clean_dataframe
from ingestion.corruption import corrupt_clean_dataframe
from ingestion.crossref import PaperRecord

RUN_DATE = datetime(2026, 7, 30, tzinfo=timezone.utc)


def make_df(n: int = 8):
    records = [
        PaperRecord(
            paper_id=f"10.1000/paper-{i}",
            title=f"Paper Title Number {i}",
            summary=f"Abstract content for paper {i} describing the research in enough detail. " * 2,
            authors=[f"Author {i}"],
            categories=["cs.CL"],
            primary_category="cs.CL",
            published=f"2026-0{(i % 6) + 1}-15",
            updated=f"2026-0{(i % 6) + 1}-16",
            abs_url=f"https://doi.org/10.1000/paper-{i}",
            pdf_url="",
            comment="",
        )
        for i in range(n)
    ]
    return build_clean_dataframe(records, RUN_DATE)


def test_corruption_log_records_every_step(tmp_path):
    df = make_df()
    log_path = tmp_path / "corruption_log.json"
    corrupt_clean_dataframe(df, log_path)

    import json

    log = json.loads(log_path.read_text())
    kinds = {entry["corruption"] for entry in log}
    assert kinds == {
        "drop_latest_records",
        "blank_summary",
        "inject_noise_summary",
        "truncate_title",
        "stale_published_date",
        "add_duplicates",
    }


def test_corruption_drops_latest_and_adds_duplicates(tmp_path):
    df = make_df()
    original_ids = set(df["paper_id"])
    corrupted = corrupt_clean_dataframe(df, tmp_path / "log.json")

    # Duplicates were added back so row count isn't a simple predictor, but ids should
    # still be a subset of the original set.
    assert set(corrupted["paper_id"]).issubset(original_ids)
    assert corrupted["paper_id"].duplicated().any()


def test_corruption_rebuilds_text_for_embedding(tmp_path):
    df = make_df()
    corrupted = corrupt_clean_dataframe(df, tmp_path / "log.json")
    for _, row in corrupted.iterrows():
        assert row["summary"] in row["text_for_embedding"]


def test_corruption_is_deterministic(tmp_path):
    df = make_df()
    first = corrupt_clean_dataframe(df.copy(), tmp_path / "log1.json")
    second = corrupt_clean_dataframe(df.copy(), tmp_path / "log2.json")
    assert first["paper_id"].tolist() == second["paper_id"].tolist()
    assert first["summary"].tolist() == second["summary"].tolist()


def test_corruption_on_empty_dataframe(tmp_path):
    df = make_df(0)
    corrupted = corrupt_clean_dataframe(df, tmp_path / "log.json")
    assert corrupted.empty
