from __future__ import annotations

from datetime import UTC, datetime

from core.config import load_settings
from core.utils import read_json, write_csv, write_json
from evaluation.metrics import evaluate_pipeline
from evaluation.testset import build_test_set
from ingestion.cleaning import build_clean_dataframe
from ingestion.crossref import fetch_source_records, load_raw_records
from observability.quality import build_freshness_report, run_data_quality_checks
from observability.reporting import generate_phase1_report
from retrieval.index import LocalEmbeddingIndex


def main() -> None:
    """Baseline pipeline end-to-end."""
    print("=" * 60)
    print("Phase 1: Baseline Pipeline")
    print("=" * 60)

    settings = load_settings()
    run_date = datetime.now(UTC)

    # Step 1: Load or fetch raw records
    if settings.paths.raw_records_json.exists() and not settings.refresh_source:
        print(f"[INFO] Loading cached raw records from {settings.paths.raw_records_json}")
        records = load_raw_records(settings.paths.raw_records_json)
    else:
        print("[INFO] Fetching records from Crossref API...")
        records = fetch_source_records(settings)
    print(f"[INFO] Raw records: {len(records)}")

    # Step 2: Clean data
    print("[INFO] Cleaning data...")
    df = build_clean_dataframe(records, run_date)
    print(f"[INFO] Clean records: {len(df)}")

    # Step 3: Save clean CSV/JSON
    write_csv(df, settings.paths.clean_csv)
    write_json(settings.paths.clean_json, df.to_dict(orient="records"))
    print(f"[INFO] Saved clean data to {settings.paths.clean_csv}")

    # Step 4: Build Chroma index
    print("[INFO] Building embedding index...")
    index = LocalEmbeddingIndex.build(
        df=df,
        settings=settings,
        embeddings_output_path=settings.paths.embeddings_json,
    )
    print(f"[INFO] Index built with {len(index.documents)} documents")

    # Step 5: Create or load evaluation set
    if settings.paths.eval_testset.exists() and not settings.refresh_test_set:
        print(f"[INFO] Loading existing test set from {settings.paths.eval_testset}")
    else:
        print("[INFO] Building evaluation test set...")
        settings.paths.eval_testset.parent.mkdir(parents=True, exist_ok=True)
        build_test_set(df, settings.paths.eval_testset)
    print(f"[INFO] Test set ready at {settings.paths.eval_testset}")

    # Step 6: Evaluate
    print("[INFO] Evaluating pipeline...")
    settings.paths.baseline_metrics.parent.mkdir(parents=True, exist_ok=True)
    bundle = evaluate_pipeline(
        settings=settings,
        index=index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.baseline_metrics,
        answers_output_path=settings.paths.baseline_answers,
    )
    print(f"[INFO] Retrieval hit rate: {bundle.summary['retrieval_hit_rate']:.3f}")
    print(f"[INFO] Mean token F1: {bundle.summary['mean_token_f1']:.3f}")
    print(f"[INFO] Judge accuracy: {bundle.summary['judge_accuracy']:.3f}")
    print(f"[INFO] Mean judge score: {bundle.summary['mean_judge_score']:.2f} / 5")

    # Step 7: Run quality checks
    print("[INFO] Running data quality checks...")
    quality = run_data_quality_checks(df, settings, "baseline_quality")
    print(f"[INFO] Quality checks passed: {quality['checks_passed']} / {quality['checks_passed'] + quality['checks_failed']}")

    # Step 8: Freshness report
    print("[INFO] Building freshness report...")
    freshness = build_freshness_report(df, settings, settings.paths.freshness_report)
    print(f"[INFO] Latest published: {freshness['latest_published']}, is_fresh: {freshness['is_fresh']}")

    # Step 9: Generate markdown report
    print("[INFO] Generating baseline report...")
    source_summary = {
        "source_api": settings.source_api,
        "source_query": settings.source_query,
        "raw_count": len(records),
        "clean_count": len(df),
    }
    settings.paths.baseline_report.parent.mkdir(parents=True, exist_ok=True)
    generate_phase1_report(
        report_path=settings.paths.baseline_report,
        source_summary=source_summary,
        metrics=bundle.summary,
        quality=quality,
        freshness=freshness,
    )
    print(f"[INFO] Report saved to {settings.paths.baseline_report}")

    print("=" * 60)
    print("Phase 1 complete!")
    print("=" * 60)
