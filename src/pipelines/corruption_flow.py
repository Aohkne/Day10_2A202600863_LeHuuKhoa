from __future__ import annotations

import ast
from datetime import UTC, datetime

import pandas as pd

from core.config import load_settings
from core.utils import read_json, write_csv, write_json
from evaluation.metrics import evaluate_pipeline
from ingestion.cleaning import build_clean_dataframe
from ingestion.corruption import corrupt_clean_dataframe
from ingestion.crossref import load_raw_records
from observability.quality import build_freshness_report, run_data_quality_checks
from observability.reporting import generate_corruption_report
from retrieval.index import LocalEmbeddingIndex


def main() -> None:
    """Corruption -> evaluate -> repair -> compare flow."""
    print("=" * 60)
    print("Corruption Flow Pipeline")
    print("=" * 60)

    settings = load_settings()
    run_date = datetime.now(UTC)

    # Step 1: Load baseline clean dataset
    print("[INFO] Loading baseline clean dataset...")
    if not settings.paths.clean_csv.exists():
        raise FileNotFoundError(
            f"Baseline clean data not found at {settings.paths.clean_csv}. "
            "Run phase1 pipeline first."
        )
    baseline_df = pd.read_csv(settings.paths.clean_csv)
    # Fix list columns stored as strings
    for col in ["authors", "categories"]:
        if col in baseline_df.columns:
            baseline_df[col] = baseline_df[col].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) and x.startswith("[") else x
            )

    # Load baseline metrics
    baseline_metrics = read_json(settings.paths.baseline_metrics) if settings.paths.baseline_metrics.exists() else {}

    # Step 2: Create corrupted dataframe
    print("[INFO] Corrupting dataset...")
    settings.paths.corruption_log.parent.mkdir(parents=True, exist_ok=True)
    corrupted_df = corrupt_clean_dataframe(baseline_df, settings.paths.corruption_log)
    print(f"[INFO] Corrupted records: {len(corrupted_df)}")

    # Step 3: Save corrupted artifacts
    write_csv(corrupted_df, settings.paths.corrupted_clean_csv)
    write_json(settings.paths.corrupted_clean_json, corrupted_df.to_dict(orient="records"))
    print(f"[INFO] Saved corrupted data to {settings.paths.corrupted_clean_csv}")

    # Step 4: Rebuild index on corrupted data and evaluate
    print("[INFO] Building corrupted index...")
    corrupted_index = LocalEmbeddingIndex.build(
        df=corrupted_df,
        settings=settings,
        embeddings_output_path=settings.paths.corrupted_embeddings_json,
    )

    print("[INFO] Evaluating corrupted pipeline...")
    settings.paths.corrupted_metrics.parent.mkdir(parents=True, exist_ok=True)
    corrupted_bundle = evaluate_pipeline(
        settings=settings,
        index=corrupted_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.corrupted_metrics,
        answers_output_path=settings.paths.corrupted_answers,
    )
    print(f"[INFO] Corrupted retrieval hit rate: {corrupted_bundle.summary['retrieval_hit_rate']:.3f}")

    # Step 5: Quality checks and freshness on corrupted data
    print("[INFO] Running quality checks on corrupted data...")
    corrupted_quality = run_data_quality_checks(corrupted_df, settings, "corrupted_quality")
    corrupted_freshness_path = settings.paths.quality_dir / "corrupted_freshness_report.json"
    corrupted_freshness = build_freshness_report(corrupted_df, settings, corrupted_freshness_path)

    # Step 6: Repair from raw records
    print("[INFO] Repairing from raw records...")
    if not settings.paths.raw_records_json.exists():
        raise FileNotFoundError(
            f"Raw records not found at {settings.paths.raw_records_json}. "
            "Run phase1 pipeline first."
        )
    raw_records = load_raw_records(settings.paths.raw_records_json)
    repaired_df = build_clean_dataframe(raw_records, run_date)
    print(f"[INFO] Repaired records: {len(repaired_df)}")

    write_csv(repaired_df, settings.paths.repaired_clean_csv)
    write_json(settings.paths.repaired_clean_json, repaired_df.to_dict(orient="records"))

    # Step 7: Evaluate repaired dataset
    print("[INFO] Building repaired index...")
    repaired_index = LocalEmbeddingIndex.build(
        df=repaired_df,
        settings=settings,
        embeddings_output_path=settings.paths.repaired_embeddings_json,
    )

    print("[INFO] Evaluating repaired pipeline...")
    settings.paths.repaired_metrics.parent.mkdir(parents=True, exist_ok=True)
    repaired_bundle = evaluate_pipeline(
        settings=settings,
        index=repaired_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.repaired_metrics,
        answers_output_path=settings.paths.repaired_answers,
    )
    print(f"[INFO] Repaired retrieval hit rate: {repaired_bundle.summary['retrieval_hit_rate']:.3f}")

    # Step 8: Quality checks and freshness on repaired data
    print("[INFO] Running quality checks on repaired data...")
    repaired_quality = run_data_quality_checks(repaired_df, settings, "repaired_quality")
    repaired_freshness_path = settings.paths.quality_dir / "repaired_freshness_report.json"
    repaired_freshness = build_freshness_report(repaired_df, settings, repaired_freshness_path)

    # Step 9: Comparison report
    print("[INFO] Generating comparison report...")
    settings.paths.comparison_report.parent.mkdir(parents=True, exist_ok=True)
    generate_corruption_report(
        report_path=settings.paths.comparison_report,
        baseline_metrics=baseline_metrics,
        corrupted_metrics=corrupted_bundle.summary,
        repaired_metrics=repaired_bundle.summary,
        corrupted_quality=corrupted_quality,
        repaired_quality=repaired_quality,
        corrupted_freshness=corrupted_freshness,
        repaired_freshness=repaired_freshness,
        corruption_log=read_json(settings.paths.corruption_log),
    )
    print(f"[INFO] Comparison report saved to {settings.paths.comparison_report}")

    print("=" * 60)
    print("Summary:")
    print(f"  Baseline  - hit rate: {baseline_metrics.get('retrieval_hit_rate', 'N/A')}")
    print(f"  Corrupted - hit rate: {corrupted_bundle.summary['retrieval_hit_rate']:.3f}")
    print(f"  Repaired  - hit rate: {repaired_bundle.summary['retrieval_hit_rate']:.3f}")
    print("=" * 60)
    print("Corruption flow complete!")
