# Corruption & Repair Comparison Report

## Metrics Comparison

| Metric | Baseline | Corrupted | Δ vs Baseline | Repaired | Δ vs Baseline |
|--------|----------|-----------|----------------|----------|----------------|
| Retrieval hit rate | 1.000 | 0.818 | -18.2 pp | 1.000 | +0.0 pp |
| Mean token F1 | 0.930 | 0.687 | -24.3 pp | 0.930 | +0.0 pp |
| Judge accuracy | 1.000 | 0.727 | -27.3 pp | 1.000 | +0.0 pp |
| Mean judge score (/5) | 4.394 | 3.545 | -0.85 | 4.394 | +0.00 |

## Metrics at a Glance

```
Retrieval hit rate   baseline  [##############################] 1.000
                     corrupted [#########################.....] 0.818
                     repaired  [##############################] 1.000

Mean token F1        baseline  [############################..] 0.930
                     corrupted [#####################.........] 0.687
                     repaired  [############################..] 0.930

Judge accuracy       baseline  [##############################] 1.000
                     corrupted [######################........] 0.727
                     repaired  [##############################] 1.000

```

## Data Quality Summary

| Stage | Checks Passed | Checks Failed | Total Rows |
|-------|--------------|---------------|------------|
| Corrupted | 3 | 3 | 11 |
| Repaired  | 6 | 0 | 11 |

Checks that failed on corrupted data: paper_id_unique, summary_length_gte_30, freshness_within_threshold.

## Freshness Summary

| Stage | Latest Published | Stale Rows | Is Fresh |
|-------|-----------------|------------|----------|
| Corrupted | 2026-02-26 | 1 | ❌ |
| Repaired  | 2026-05-06 | 0 | ✅ |

## Analysis

Corruption dropped retrieval hit rate by 18.2 pp and mean token F1 by 24.3 pp relative to baseline. Specific corruption steps and their likely impact:

- **drop_latest_records** (2 rows): removed the most recent papers, directly hurting freshness and reducing recall for questions about them.
- **blank_summary** (1 rows): emptied abstracts, so semantic search on those rows loses its main retrievable signal.
- **inject_noise_summary** (1 rows): polluted abstracts with junk tokens, diluting embedding similarity for affected rows.
- **truncate_title** (1 rows): cut titles short, breaking exact title lookups and title-based retrieval.
- **stale_published_date** (1 rows): pushed publication dates further into the past, triggering freshness-threshold failures.
- **add_duplicates** (2 rows): introduced duplicate rows, wasting top-k retrieval slots on redundant context.

Repairing from the original raw source (re-cleaning `crossref_records.json`) fully restored retrieval hit rate, token F1, judge accuracy, mean judge score, all data quality checks, and freshness back to baseline levels, confirming that the observed degradation was caused by the corrupted cleaned dataset rather than the agent, the embedding model, or the evaluation harness. This demonstrates that continuous data quality and freshness monitoring can catch a corruption event before it silently degrades RAG answer quality, and that repair-from-source is a viable recovery path when raw records remain available.
