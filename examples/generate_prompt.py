"""
generate_prompt.py — Example: use the RadRules prompt compiler to generate a
deployment-ready LLM system prompt from a knowledge file.

Usage:
    python examples/generate_prompt.py
    python examples/generate_prompt.py --output pipeline/output/acr_tirads/ --stats
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from compiler.prompt_compiler import PromptCompiler

KNOWLEDGE_FILE = "knowledge/thyroid/acr_tirads.md"


def main():
    parser = argparse.ArgumentParser(description="Generate a system prompt from a RadRules knowledge file.")
    parser.add_argument("--input", default=KNOWLEDGE_FILE, help="Path to knowledge file")
    parser.add_argument("--output", default=None, help="Output directory (optional; prints to stdout if omitted)")
    parser.add_argument("--stats", action="store_true", help="Print token estimate and metadata")
    args = parser.parse_args()

    compiler = PromptCompiler(args.input)
    result = compiler.compile()

    if args.stats:
        print(f"System:          {result.system}")
        print(f"Generated:       {result.generated_date}")
        print(f"Token estimate:  ~{result.token_estimate:,}")
        print(f"Source:          {args.input}")
        print("-" * 40)

    if args.output:
        path = result.save(args.output)
        print(f"Saved to: {path}")
    else:
        print(result.system_prompt)


if __name__ == "__main__":
    main()
