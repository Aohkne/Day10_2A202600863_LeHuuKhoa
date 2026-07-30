from __future__ import annotations

import pytest
import pandas as pd

from evaluation.testset import build_test_set

ROWS = [
    {
        "paper_id": f"p{i}",
        "title": f"Paper {i}",
        "summary": f"This is the abstract for paper number {i}, long enough to be truncated.",
        "authors_joined": f"Author {i}",
        "categories_joined": "cs.CL",
        "published": "2026-01-01",
    }
    for i in range(6)
]


def test_raises_when_fewer_than_four_documents(tmp_path):
    df = pd.DataFrame(ROWS[:3])
    with pytest.raises(ValueError):
        build_test_set(df, tmp_path / "test_set.json")


def test_builds_items_with_required_keys(tmp_path):
    df = pd.DataFrame(ROWS)
    items = build_test_set(df, tmp_path / "test_set.json")
    assert len(items) > 0
    for item in items:
        assert set(item) == {"id", "question_type", "question", "ground_truth", "ground_truth_doc_ids"}
        assert item["ground_truth_doc_ids"]
        assert item["question"]
        assert item["ground_truth"]


def test_writes_output_file(tmp_path):
    df = pd.DataFrame(ROWS)
    output_path = tmp_path / "test_set.json"
    build_test_set(df, output_path)
    assert output_path.exists()


def test_skips_authors_question_when_missing(tmp_path):
    rows = [{**row, "authors_joined": ""} for row in ROWS]
    df = pd.DataFrame(rows)
    items = build_test_set(df, tmp_path / "test_set.json")
    assert all(item["question_type"] != "authors" for item in items)
