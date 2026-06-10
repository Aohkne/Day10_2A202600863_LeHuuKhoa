# Corruption & Repair Comparison Report

## Metrics Comparison

| Metric | Baseline | Corrupted | Repaired |
|--------|----------|-----------|----------|
| Retrieval hit rate | 1.000 | 0.818 | 1.000 |
| Mean token F1 | 0.930 | 0.687 | 0.930 |
| Judge accuracy | 1.000 | 0.727 | 1.000 |
| Mean judge score | 4.394 | 3.545 | 4.394 |

## Data Quality Summary

| Stage | Checks Passed | Checks Failed | Total Rows |
|-------|--------------|---------------|------------|
| Corrupted | 3 | 3 | 11 |
| Repaired  | 6 | 0 | 11 |

## Freshness Summary

| Stage | Latest Published | Stale Rows | Is Fresh |
|-------|-----------------|------------|----------|
| Corrupted | 2026-02-26 | 1 | ❌ |
| Repaired  | 2026-05-06 | 0 | ✅ |

## Analysis

Data corruption caused degradation in retrieval and answer quality metrics.
After repairing from the raw source, performance was restored to near-baseline levels,
demonstrating the importance of data quality monitoring in RAG pipelines.
