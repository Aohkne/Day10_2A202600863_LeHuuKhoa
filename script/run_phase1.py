from __future__ import annotations

import argparse
import os


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the Phase 1 baseline pipeline: fetch/clean data, build the embedding "
            "index, evaluate the agent, and generate quality/freshness reports."
        )
    )
    parser.add_argument(
        "--refresh-source",
        action="store_true",
        help="Re-fetch raw records from Crossref instead of reusing data/raw/crossref_records.json.",
    )
    parser.add_argument(
        "--refresh-test-set",
        action="store_true",
        help="Rebuild the evaluation test set instead of reusing data/eval/test_set.json.",
    )
    parser.add_argument(
        "--run-ragas",
        action="store_true",
        help="Also compute RAGAS metrics (slower, makes extra LLM calls).",
    )
    parser.add_argument(
        "--provider",
        help="Override LLM_PROVIDER for this run (openai, gemini, anthropic, openrouter, ollama, custom).",
    )
    parser.add_argument(
        "--model",
        help="Override LLM_MODEL for this run.",
    )
    return parser.parse_args()


def apply_env_overrides(args: argparse.Namespace) -> None:
    if args.refresh_source:
        os.environ["REFRESH_SOURCE"] = "1"
    if args.refresh_test_set:
        os.environ["REFRESH_TEST_SET"] = "1"
    if args.run_ragas:
        os.environ["RUN_RAGAS"] = "1"
    if args.provider:
        os.environ["LLM_PROVIDER"] = args.provider
    if args.model:
        os.environ["LLM_MODEL"] = args.model


if __name__ == "__main__":
    apply_env_overrides(parse_args())

    from pipelines.phase1 import main

    main()
