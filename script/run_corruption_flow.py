from __future__ import annotations

import argparse
import os


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the corruption flow: corrupt the baseline dataset, evaluate the "
            "degraded agent, repair from raw records, evaluate again, and generate a "
            "baseline vs corrupted vs repaired comparison report."
        )
    )
    parser.add_argument(
        "--run-ragas",
        action="store_true",
        help="Also compute RAGAS metrics for the corrupted/repaired evaluations (slower, makes extra LLM calls).",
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
    if args.run_ragas:
        os.environ["RUN_RAGAS"] = "1"
    if args.provider:
        os.environ["LLM_PROVIDER"] = args.provider
    if args.model:
        os.environ["LLM_MODEL"] = args.model


if __name__ == "__main__":
    apply_env_overrides(parse_args())

    from pipelines.corruption_flow import main

    main()
