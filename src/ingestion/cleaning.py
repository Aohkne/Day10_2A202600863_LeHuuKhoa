from __future__ import annotations

from datetime import datetime

import pandas as pd

from core.utils import compact_join, normalize_whitespace
from ingestion.crossref import PaperRecord


def build_clean_dataframe(records: list[PaperRecord], run_date: datetime) -> pd.DataFrame:
    """Clean raw records into a dataframe ready for embedding."""
    rows = []
    for rec in records:
        title = normalize_whitespace(rec.title)
        summary = normalize_whitespace(rec.summary)
        if not title or not rec.paper_id:
            continue
        if len(summary) < 30:
            continue

        authors = [normalize_whitespace(a) for a in rec.authors if a.strip()]
        categories = [normalize_whitespace(c) for c in rec.categories if c.strip()]

        # Parse published date
        published = rec.published or rec.updated or ""
        try:
            pub_dt = datetime.strptime(published[:10], "%Y-%m-%d")
            age_days = (run_date.replace(tzinfo=None) - pub_dt).days
        except (ValueError, TypeError):
            published = ""
            age_days = -1

        rows.append(
            {
                "paper_id": rec.paper_id.strip(),
                "title": title,
                "summary": summary,
                "authors": authors,
                "categories": categories,
                "primary_category": normalize_whitespace(rec.primary_category),
                "published": published,
                "updated": rec.updated,
                "abs_url": rec.abs_url,
                "pdf_url": rec.pdf_url,
                "comment": rec.comment,
                "age_days": age_days,
                "authors_joined": compact_join(authors),
                "categories_joined": compact_join(categories),
                "summary_chars": len(summary),
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # Drop duplicates by paper_id
    df = df.drop_duplicates(subset=["paper_id"], keep="first")

    # Build text_for_embedding
    df["text_for_embedding"] = (
        "Title: " + df["title"]
        + "\nAuthors: " + df["authors_joined"]
        + "\nCategories: " + df["categories_joined"]
        + "\nPublished: " + df["published"]
        + "\nAbstract: " + df["summary"]
    )

    # Sort by published desc, then by title
    df = df.sort_values(["published", "title"], ascending=[False, True]).reset_index(drop=True)

    return df
