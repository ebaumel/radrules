"""
RadRules Test Runner
Validates the rule engine against the stress-test case library.

Usage:
    python tests/run_tests.py
    python tests/run_tests.py --cases tests/cases/tirads_cases.yaml
    python tests/run_tests.py --verbose
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from engine.rule_engine import RuleEngine


def run_tests(cases_path: Path, verbose: bool = False) -> bool:
    """
    Run all test cases. Returns True if all pass, False otherwise.
    """
    with cases_path.open() as f:
        spec = yaml.safe_load(f)

    system_slug = spec["system"]
    cases = spec["cases"]

    # Resolve knowledge file
    here = Path(__file__).parent.parent
    # Try to find the knowledge file by slug
    knowledge_files = list(here.glob(f"knowledge/**/{system_slug}.md"))
    if not knowledge_files:
        print(f"ERROR: No knowledge file found for system '{system_slug}'")
        sys.exit(1)
    knowledge_path = knowledge_files[0]

    engine = RuleEngine(knowledge_path)

    passed = 0
    failed = 0
    errors = []

    print(f"RadRules Test Runner")
    print(f"System:         {system_slug}")
    print(f"Knowledge file: {knowledge_path.relative_to(here)}")
    print(f"Cases:          {len(cases)}")
    print("-" * 60)

    for case in cases:
        case_id = case["id"]
        description = case.get("description", "").strip().replace("\n", " ")
        trap = case.get("trap", "").strip().replace("\n", " ")
        features = case["features"]
        nodule_size_mm = case.get("nodule_size_mm")
        ambiguous_features = case.get("ambiguous_features")
        expected_points = case["expected_points"]
        expected_category = case["expected_category"]
        expected_fna = case.get("expected_fna_recommended")
        expected_rules = case.get("expected_special_rules", [])
        expected_flags = case.get("expected_flags", [])

        case_errors = []

        try:
            result = engine.classify(
                features,
                nodule_size_mm=nodule_size_mm,
                ambiguous_features=ambiguous_features,
            )
        except Exception as e:
            failed += 1
            errors.append(f"{case_id}: EXCEPTION — {e}")
            print(f"  FAIL  {case_id}: EXCEPTION — {e}")
            continue

        # --- Check total points ---
        if result.total_points != expected_points:
            case_errors.append(
                f"points: expected {expected_points}, got {result.total_points}"
            )

        # --- Check category ---
        if result.category != expected_category:
            case_errors.append(
                f"category: expected {expected_category}, got {result.category}"
            )

        # --- Check FNA recommendation (only if size was provided) ---
        if nodule_size_mm is not None and expected_fna is not None:
            if result.fna_recommended != expected_fna:
                case_errors.append(
                    f"fna_recommended: expected {expected_fna}, got {result.fna_recommended}"
                )

        # --- Check special rules applied ---
        for rule_keyword in expected_rules:
            matched = any(
                rule_keyword.lower() in r.lower()
                for r in result.special_rules_applied
            )
            if not matched:
                case_errors.append(
                    f"expected special rule containing '{rule_keyword}' — not applied"
                )

        # --- Check expected flags ---
        for flag_keyword in expected_flags:
            matched = any(
                flag_keyword.lower() in f.lower()
                for f in result.flags
            )
            if not matched:
                case_errors.append(
                    f"expected flag containing '{flag_keyword}' — not present"
                )

        # --- Check per-feature point breakdown ---
        expected_breakdown = case.get("point_breakdown", {})
        for feat, expected_pts in expected_breakdown.items():
            if not isinstance(expected_pts, int):
                continue  # skip sentinels like "(not scored — override)"
            actual_pts = result.feature_breakdown.get(feat)
            if actual_pts is None:
                case_errors.append(
                    f"breakdown: feature '{feat}' missing from result"
                )
            elif actual_pts != expected_pts:
                case_errors.append(
                    f"breakdown[{feat}]: expected {expected_pts}, got {actual_pts}"
                )

        if case_errors:
            failed += 1
            errors.append(f"{case_id}: {'; '.join(case_errors)}")
            print(f"  FAIL  {case_id}: {'; '.join(case_errors)}")
            if verbose:
                print(f"        Trap: {trap[:100]}")
                print(f"        Result:\n{_indent(str(result), 8)}")
        else:
            passed += 1
            status = f"{result.category} ({result.total_points} pts)"
            print(f"  PASS  {case_id}  →  {status}")
            if verbose:
                print(f"        {description[:100]}")

    # --- Summary ---
    print("-" * 60)
    print(f"Results: {passed} passed, {failed} failed out of {len(cases)} cases")

    if failed > 0:
        print("\nFailed cases:")
        for err in errors:
            print(f"  ✗ {err}")
        print("\nFAIL")
        return False

    print("\nPASS — all cases validated")
    return True


def _indent(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line for line in text.splitlines())


def main():
    parser = argparse.ArgumentParser(description="RadRules Test Runner")
    parser.add_argument(
        "--cases",
        default="tests/cases/tirads_cases.yaml",
        help="Path to test cases YAML file",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed output for each case",
    )
    args = parser.parse_args()

    cases_path = Path(args.cases)
    if not cases_path.exists():
        # Try relative to project root
        here = Path(__file__).parent.parent
        cases_path = here / args.cases
    if not cases_path.exists():
        print(f"ERROR: Test cases file not found: {args.cases}")
        sys.exit(1)

    success = run_tests(cases_path, verbose=args.verbose)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
