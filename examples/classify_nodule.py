"""
classify_nodule.py — Example: use the RadRules rule engine to classify a thyroid nodule.

Usage:
    python examples/classify_nodule.py

This demonstrates the deterministic rule engine (no LLM required).
"""

import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from engine.rule_engine import RuleEngine

KNOWLEDGE_FILE = "knowledge/thyroid/acr_tirads.md"

# ---------------------------------------------------------------------------
# Example cases
# ---------------------------------------------------------------------------

CASES = [
    {
        "label": "Classic TR5 — highly suspicious",
        "nodule_size_mm": 18,
        "features": {
            "composition": "solid_or_almost_solid",
            "echogenicity": "very_hypoechoic",
            "shape": "taller_than_wide",
            "margin": "lobulated_or_irregular",
            "echogenic_foci": ["punctate_echogenic_foci"],
        },
    },
    {
        "label": "Spongiform override — TR1 regardless of other features",
        "nodule_size_mm": 22,
        "features": {
            "composition": "spongiform",
            "echogenicity": "hypoechoic",
            "shape": "taller_than_wide",
            "margin": "lobulated_or_irregular",
            "echogenic_foci": ["punctate_echogenic_foci", "macrocalcifications"],
        },
    },
    {
        "label": "Multi-select echogenic foci — additive scoring",
        "nodule_size_mm": 14,
        "features": {
            "composition": "solid_or_almost_solid",
            "echogenicity": "hypoechoic",
            "shape": "wider_than_tall",
            "margin": "smooth",
            "echogenic_foci": ["macrocalcifications", "punctate_echogenic_foci"],
        },
    },
    {
        "label": "Score gap — 1 pt scores as TR2",
        "nodule_size_mm": 8,
        "features": {
            "composition": "mixed_cystic_and_solid",
            "echogenicity": "anechoic",
            "shape": "wider_than_tall",
            "margin": "smooth",
            "echogenic_foci": ["none_or_large_comet_tail"],
        },
    },
]


def main():
    engine = RuleEngine(KNOWLEDGE_FILE)
    print(f"RadRules Rule Engine — {engine._system}\n")
    print("=" * 60)

    for case in CASES:
        print(f"\n{case['label']}")
        print("-" * 60)

        result = engine.classify(case["features"], nodule_size_mm=case["nodule_size_mm"])

        print(f"  Category:         {result.category}")
        print(f"  Total points:     {result.total_points}")
        print(f"  Risk level:       {result.risk_level}")
        print(f"  Malignancy risk:  {result.malignancy_risk}")

        print(f"  Feature breakdown:")
        for feat, pts in result.feature_breakdown.items():
            print(f"    {feat:25s} {pts} pts")

        if result.fna_recommended:
            print(f"  Management:       FNA recommended (nodule >= {result.fna_size_threshold_mm} mm)")
        elif result.followup_recommended:
            print(f"  Management:       Follow-up US (nodule >= {result.followup_size_threshold_mm} mm)")
        else:
            print(f"  Management:       No FNA or follow-up needed")

        if result.special_rules_applied:
            print(f"  Special rules:    {', '.join(result.special_rules_applied)}")
        if result.flags:
            print(f"  Flags:            {', '.join(result.flags)}")

    print("\n" + "=" * 60)
    print("Done.")


if __name__ == "__main__":
    main()
