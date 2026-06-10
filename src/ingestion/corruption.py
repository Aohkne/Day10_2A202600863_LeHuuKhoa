from __future__ import annotations

import random
from datetime import timedelta

import pandas as pd

from core.utils import write_json


def corrupt_clean_dataframe(df: pd.DataFrame, output_log_path) -> pd.DataFrame:
    """Simulate various forms of data corruption."""
    from pathlib import Path

    rng = random.Random(42)
    corrupted = df.copy()
    log: list[dict] = []
    n = len(corrupted)

    if n == 0:
        write_json(Path(output_log_path), log)
        return corrupted

    # 1. Drop some latest records (top 2)
    drop_n = min(2, n // 6 + 1)
    drop_indices = corrupted.index[:drop_n].tolist()
    corrupted = corrupted.drop(index=drop_indices).reset_index(drop=True)
    log.append({"corruption": "drop_latest_records", "rows_dropped": drop_n})

    n = len(corrupted)
    if n == 0:
        write_json(Path(output_log_path), log)
        return corrupted

    # 2. Blank summary for ~15% of rows
    blank_n = max(1, n // 7)
    blank_indices = rng.sample(range(n), blank_n)
    corrupted.loc[blank_indices, "summary"] = ""
    log.append({"corruption": "blank_summary", "rows_affected": blank_n, "indices": blank_indices})

    # 3. Inject noise into summary text for ~20% of rows
    noise_n = max(1, n // 5)
    noise_indices = rng.sample(range(n), noise_n)
    noise_words = ["CORRUPT", "###ERR###", "????", "N/A", "MISSING"]
    for idx in noise_indices:
        original = str(corrupted.at[idx, "summary"])
        noise = rng.choice(noise_words)
        corrupted.at[idx, "summary"] = f"{noise} {original[:80]} {noise}"
    log.append({"corruption": "inject_noise_summary", "rows_affected": noise_n})

    # 4. Truncate titles for ~15% of rows
    trunc_n = max(1, n // 7)
    trunc_indices = rng.sample(range(n), trunc_n)
    for idx in trunc_indices:
        title = str(corrupted.at[idx, "title"])
        corrupted.at[idx, "title"] = title[:15] + "..."
    log.append({"corruption": "truncate_title", "rows_affected": trunc_n})

    # 5. Make published date stale (~20% rows, shift 400 days back)
    stale_n = max(1, n // 5)
    stale_indices = rng.sample(range(n), stale_n)
    from datetime import datetime
    for idx in stale_indices:
        pub = str(corrupted.at[idx, "published"])
        try:
            dt = datetime.strptime(pub[:10], "%Y-%m-%d")
            new_dt = dt - timedelta(days=400)
            corrupted.at[idx, "published"] = new_dt.strftime("%Y-%m-%d")
            corrupted.at[idx, "age_days"] = corrupted.at[idx, "age_days"] + 400
        except ValueError:
            pass
    log.append({"corruption": "stale_published_date", "rows_affected": stale_n})

    # 6. Add duplicate rows (2 duplicates from random rows)
    dup_n = min(2, n)
    dup_source = rng.sample(range(n), dup_n)
    dup_rows = corrupted.iloc[dup_source].copy()
    corrupted = pd.concat([corrupted, dup_rows], ignore_index=True)
    log.append({"corruption": "add_duplicates", "rows_added": dup_n})

    # 7. Rebuild text_for_embedding
    corrupted["text_for_embedding"] = (
        "Title: " + corrupted["title"].fillna("")
        + "\nAuthors: " + corrupted["authors_joined"].fillna("")
        + "\nCategories: " + corrupted["categories_joined"].fillna("")
        + "\nPublished: " + corrupted["published"].fillna("")
        + "\nAbstract: " + corrupted["summary"].fillna("")
    )
    corrupted["summary_chars"] = corrupted["summary"].fillna("").str.len()

    write_json(Path(output_log_path), log)
    return corrupted
