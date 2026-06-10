# Phase 1 — Baseline Pipeline Report

## Source Summary

- Source API: Crossref REST API
- Query: `agentic retrieval augmented generation large language model`
- Total raw records fetched: 24
- Total clean records: 11

## Evaluation Metrics

- Samples evaluated: 33
- Retrieval hit rate: 1.000
- Mean token F1: 0.930
- Judge accuracy: 1.000
- Mean judge score: 4.39 / 5

## Data Quality

- Total rows: 11
- Checks passed: 6
- Checks failed: 0
  - ✅ row_count_gte_4
  - ✅ paper_id_not_null
  - ✅ paper_id_unique
  - ✅ title_not_null
  - ✅ summary_length_gte_30
  - ✅ freshness_within_threshold

## Freshness Report

- Latest published: 2026-05-06
- Oldest published: 2025-12-30
- Stale rows: 0 / 11
- Is fresh: ✅ Yes
