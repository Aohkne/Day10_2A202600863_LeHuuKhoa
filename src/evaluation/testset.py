from __future__ import annotations

from typing import Any

import pandas as pd

from core.utils import write_json


def build_test_set(df: pd.DataFrame, output_path) -> list[dict[str, Any]]:
    """Create evaluation set from cleaned dataframe."""
    if len(df) < 4:
        raise ValueError(f"Need at least 4 documents to build a test set, got {len(df)}")

    # Pick representative papers (spread across the dataset)
    n_samples = min(len(df), 12)
    step = max(1, len(df) // n_samples)
    selected = df.iloc[::step].head(n_samples).copy()

    test_items: list[dict[str, Any]] = []
    item_id = 1

    for _, row in selected.iterrows():
        paper_id = row["paper_id"]
        title = row["title"]
        doc_ids = [paper_id]

        # summary question
        test_items.append(
            {
                "id": item_id,
                "question_type": "summary",
                "question": f"What is the paper '{title}' about?",
                "ground_truth": row["summary"][:300].strip(),
                "ground_truth_doc_ids": doc_ids,
            }
        )
        item_id += 1

        # authors question
        if row["authors_joined"]:
            test_items.append(
                {
                    "id": item_id,
                    "question_type": "authors",
                    "question": f"Who authored the paper '{title}'?",
                    "ground_truth": row["authors_joined"],
                    "ground_truth_doc_ids": doc_ids,
                }
            )
            item_id += 1

        # date question
        if row["published"]:
            test_items.append(
                {
                    "id": item_id,
                    "question_type": "date",
                    "question": f"When was '{title}' published on?",
                    "ground_truth": row["published"],
                    "ground_truth_doc_ids": doc_ids,
                }
            )
            item_id += 1

        # categories question
        if row["categories_joined"]:
            test_items.append(
                {
                    "id": item_id,
                    "question_type": "categories",
                    "question": f"What categories does '{title}' belong to?",
                    "ground_truth": row["categories_joined"],
                    "ground_truth_doc_ids": doc_ids,
                }
            )
            item_id += 1

    write_json(output_path, test_items)
    return test_items
