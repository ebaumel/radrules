"""
run_pipeline.py — CLI entry point for the RadRules 5-agent pipeline.

Usage:
    python pipeline/run_pipeline.py --input knowledge/thyroid/acr_tirads.md
    python pipeline/run_pipeline.py --input knowledge/thyroid/acr_tirads.md \\
        --output pipeline/output/acr_tirads/ \\
        --stress-tests tests/cases/tirads_cases.yaml

Requires:
    ANTHROPIC_API_KEY environment variable (or pass --api-key)
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.orchestrator import Pipeline


def main():
    parser = argparse.ArgumentParser(
        description="Run the RadRules 5-agent pipeline on a knowledge file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to RadRules knowledge file (e.g. knowledge/thyroid/acr_tirads.md)"
    )
    parser.add_argument(
        "--output", default=None,
        help="Output directory (default: pipeline/output/{slug}/)"
    )
    parser.add_argument(
        "--stress-tests", default=None,
        help="Path to YAML stress test library (default: auto-discovered by slug)"
    )
    parser.add_argument(
        "--api-key", default=None,
        help="Anthropic API key (default: ANTHROPIC_API_KEY env var)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print agent inputs and wiring without making any API calls"
    )
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key and not args.dry_run:
        print("ERROR: No API key. Set ANTHROPIC_API_KEY or pass --api-key.")
        print("       To test without an API key, use --dry-run.")
        sys.exit(1)

    try:
        pipeline = Pipeline(
            knowledge_file=args.input,
            output_dir=args.output,
            stress_test_file=args.stress_tests,
            api_key=api_key,
            dry_run=args.dry_run,
        )
        state = pipeline.run()
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nPipeline error: {e}")
        raise

    # Exit non-zero if pipeline ended in REJECTED after max cycles
    if state.approval_status == "REJECTED":
        sys.exit(2)


if __name__ == "__main__":
    main()
