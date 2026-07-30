from __future__ import annotations

from datetime import datetime, timezone

from ingestion.cleaning import build_clean_dataframe
from ingestion.crossref import PaperRecord

RUN_DATE = datetime(2026, 7, 30, tzinfo=timezone.utc)


def make_record(**overrides) -> PaperRecord:
    defaults = dict(
        paper_id="10.1000/valid-paper",
        title="A Valid Paper Title",
        summary="This is a sufficiently long abstract for the paper. " * 2,
        authors=["Jane Doe", "John Smith"],
        categories=["cs.CL", "cs.AI"],
        primary_category="cs.CL",
        published="2026-01-15",
        updated="2026-01-16",
        abs_url="https://doi.org/10.1000/valid-paper",
        pdf_url="",
        comment="",
    )
    defaults.update(overrides)
    return PaperRecord(**defaults)


def test_drops_records_missing_title_or_id():
    records = [
        make_record(paper_id="10.1/a"),
        make_record(paper_id="10.1/b", title=""),
        make_record(paper_id="", title="No id here"),
    ]
    df = build_clean_dataframe(records, RUN_DATE)
    assert len(df) == 1
    assert df.iloc[0]["paper_id"] == "10.1/a"


def test_drops_records_with_short_summary():
    records = [make_record(paper_id="10.1/short", summary="too short")]
    df = build_clean_dataframe(records, RUN_DATE)
    assert df.empty


def test_deduplicates_by_paper_id():
    records = [
        make_record(paper_id="10.1/dup", title="First Copy"),
        make_record(paper_id="10.1/dup", title="Second Copy"),
    ]
    df = build_clean_dataframe(records, RUN_DATE)
    assert len(df) == 1
    assert df.iloc[0]["title"] == "First Copy"


def test_text_for_embedding_contains_key_fields():
    records = [make_record()]
    df = build_clean_dataframe(records, RUN_DATE)
    text = df.iloc[0]["text_for_embedding"]
    assert "Title: A Valid Paper Title" in text
    assert "Jane Doe" in text
    assert "cs.CL" in text
    assert "2026-01-15" in text


def test_age_days_computed_from_published_date():
    records = [make_record(published="2026-01-01")]
    df = build_clean_dataframe(records, RUN_DATE)
    expected_age = (RUN_DATE.replace(tzinfo=None) - datetime(2026, 1, 1)).days
    assert df.iloc[0]["age_days"] == expected_age


def test_unparsable_published_date_falls_back_gracefully():
    records = [make_record(published="not-a-date", updated="also-not-a-date")]
    df = build_clean_dataframe(records, RUN_DATE)
    assert df.iloc[0]["published"] == ""
    assert df.iloc[0]["age_days"] == -1


def test_empty_input_returns_empty_dataframe():
    df = build_clean_dataframe([], RUN_DATE)
    assert df.empty
