"""
RadRules Rule Engine
Deterministic scorer for radiology classification systems.

Parses a RadRules knowledge file (MRF Markdown) and executes the classification
logic without any LLM involvement. Pure deterministic scoring.

Usage:
    engine = RuleEngine("knowledge/thyroid/acr_tirads.md")
    result = engine.classify(features)

    # Or via CLI:
    python engine/rule_engine.py --system acr_tirads --input case.json
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ClassificationResult:
    system: str
    total_points: int
    category: str
    risk_level: str
    malignancy_risk: str
    fna_recommended: Optional[bool]
    followup_recommended: Optional[bool]
    fna_size_threshold_mm: Optional[int]
    followup_size_threshold_mm: Optional[int]
    feature_breakdown: dict[str, int]
    flags: list[str] = field(default_factory=list)
    special_rules_applied: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "system": self.system,
            "scoring": {
                "total_points": self.total_points,
                "feature_breakdown": self.feature_breakdown,
            },
            "classification": {
                "category": self.category,
                "risk_level": self.risk_level,
                "malignancy_risk": self.malignancy_risk,
            },
            "management": {
                "fna_recommended": self.fna_recommended,
                "fna_size_threshold_mm": self.fna_size_threshold_mm,
                "followup_recommended": self.followup_recommended,
                "followup_size_threshold_mm": self.followup_size_threshold_mm,
            },
            "flags": self.flags,
            "special_rules_applied": self.special_rules_applied,
        }

    def __str__(self) -> str:
        lines = [
            f"System:          {self.system}",
            f"Category:        {self.category} — {self.risk_level}",
            f"Malignancy risk: {self.malignancy_risk}",
            f"Total points:    {self.total_points}",
            "Feature breakdown:",
        ]
        for feat, pts in self.feature_breakdown.items():
            lines.append(f"  {feat:<25} {pts} pts")
        lines.append("Management:")
        if self.fna_recommended is True:
            lines.append(f"  FNA recommended if nodule ≥ {self.fna_size_threshold_mm} mm")
        elif self.fna_recommended is False:
            lines.append("  FNA not recommended")
        else:
            lines.append("  FNA: provide nodule size for recommendation")
        if self.followup_recommended is True:
            lines.append(f"  Follow-up recommended if nodule ≥ {self.followup_size_threshold_mm} mm")
        elif self.followup_recommended is False:
            lines.append("  Follow-up not recommended")
        if self.flags:
            lines.append("Flags:")
            for flag in self.flags:
                lines.append(f"  ⚠ {flag}")
        if self.special_rules_applied:
            lines.append("Special rules applied:")
            for rule in self.special_rules_applied:
                lines.append(f"  → {rule}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Knowledge file parser
# ---------------------------------------------------------------------------

class KnowledgeFileParser:
    """Extracts the machine_block YAML from a RadRules MRF Markdown file."""

    MACHINE_BLOCK_PATTERN = re.compile(
        r"```yaml\s*\n#\s*radrules:machine_block\n(.*?)```",
        re.DOTALL,
    )

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"Knowledge file not found: {self.filepath}")
        self._raw = self.filepath.read_text(encoding="utf-8")
        self._machine_block: dict | None = None

    @property
    def machine_block(self) -> dict:
        if self._machine_block is None:
            match = self.MACHINE_BLOCK_PATTERN.search(self._raw)
            if not match:
                raise ValueError(
                    f"No '# radrules:machine_block' YAML block found in {self.filepath}"
                )
            self._machine_block = yaml.safe_load(match.group(1))
        return self._machine_block


# ---------------------------------------------------------------------------
# Rule Engine
# ---------------------------------------------------------------------------

class RuleEngine:
    """
    Deterministic radiology classification scorer.

    Parses a RadRules knowledge file and scores a set of features
    according to the embedded machine_block rules.
    """

    def __init__(self, knowledge_file: str | Path):
        parser = KnowledgeFileParser(knowledge_file)
        self._spec = parser.machine_block
        self._system = self._spec.get("system", "unknown")
        self._features_spec = self._spec["features"]
        self._categories = self._spec["categories"]
        self._management = self._spec.get("management", {})

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify(
        self,
        features: dict,
        nodule_size_mm: Optional[float] = None,
        ambiguous_features: Optional[dict[str, list[str]]] = None,
    ) -> ClassificationResult:
        """
        Classify a nodule given its feature values.

        Args:
            features: dict mapping feature names to selected option key(s).
                      Multi-select features (echogenic_foci) accept a list of option keys.
                      Example:
                        {
                          "composition": "solid_or_almost_solid",
                          "echogenicity": "hypoechoic",
                          "shape": "taller_than_wide",
                          "margin": "smooth",
                          "echogenic_foci": ["punctate_echogenic_foci"],
                        }
            nodule_size_mm: maximum nodule diameter in mm. Used to determine
                            whether FNA/follow-up thresholds are met. Optional.
            ambiguous_features: dict mapping feature names to a list of candidate
                                option keys when the examiner is uncertain. The
                                engine selects the highest-point option (conservative)
                                and flags the uncertainty. Example:
                                  {"echogenicity": ["hyperechoic_or_isoechoic", "hypoechoic"]}

        Returns:
            ClassificationResult
        """
        flags: list[str] = []
        special_rules_applied: list[str] = []
        breakdown: dict[str, int] = {}

        # --- Step 1: Check for spongiform override before any other scoring ---
        composition_val = features.get("composition", "")
        if composition_val == "spongiform":
            special_rules_applied.append("Spongiform Override: TR1 assigned regardless of other features")
            category = "TR1"
            cat_spec = self._categories[category]
            mgmt = self._resolve_management(category, nodule_size_mm)
            return ClassificationResult(
                system=self._system,
                total_points=0,
                category=category,
                risk_level=cat_spec["risk"],
                malignancy_risk=cat_spec["malignancy_risk"],
                feature_breakdown={"composition": 0, "(override)": 0},
                flags=flags,
                special_rules_applied=special_rules_applied,
                **mgmt,
            )

        # --- Step 2: Score each feature ---
        total = 0
        for feat_name, feat_spec in self._features_spec.items():
            feat_type = feat_spec.get("type", "single_select")
            options = feat_spec.get("options", {})
            value = features.get(feat_name)

            # Ambiguity default: resolve before the None check so an ambiguous
            # feature omitted from `features` is still scored conservatively.
            if ambiguous_features and feat_name in ambiguous_features:
                candidates = ambiguous_features[feat_name]
                value = max(candidates, key=lambda v: options.get(v, 0))
                special_rules_applied.append(
                    f"Ambiguity Default: '{feat_name}' uncertain between "
                    f"{candidates} — selected '{value}' (highest points)"
                )
                flags.append(
                    f"Ambiguity: '{feat_name}' was uncertain; conservative "
                    f"option '{value}' selected"
                )

            if value is None:
                if feat_spec.get("required", True):
                    flags.append(
                        f"Required feature '{feat_name}' not provided — scored as 0"
                    )
                breakdown[feat_name] = 0
                continue

            if feat_type == "single_select":
                pts = self._score_single(feat_name, value, options, flags)
                breakdown[feat_name] = pts
                total += pts

            elif feat_type == "multi_select":
                if isinstance(value, str):
                    value = [value]
                elif not isinstance(value, list):
                    flags.append(
                        f"Invalid type for '{feat_name}': expected list or str, "
                        f"got {type(value).__name__} — scored as 0"
                    )
                    breakdown[feat_name] = 0
                    total += 0
                    continue
                pts = self._score_multi(feat_name, value, options, flags)
                breakdown[feat_name] = pts
                total += pts

        # --- Step 3: Score gap rule (total == 1 → TR2) ---
        effective_total = total
        if total == 1:
            effective_total = 2
            special_rules_applied.append("Score Gap Rule: score of 1 classified as TR2")

        # --- Step 4: Map to category ---
        category = self._map_to_category(effective_total)
        cat_spec = self._categories[category]
        mgmt = self._resolve_management(category, nodule_size_mm)

        return ClassificationResult(
            system=self._system,
            total_points=total,
            category=category,
            risk_level=cat_spec["risk"],
            malignancy_risk=cat_spec["malignancy_risk"],
            feature_breakdown=breakdown,
            flags=flags,
            special_rules_applied=special_rules_applied,
            **mgmt,
        )

    # ------------------------------------------------------------------
    # Internal scoring helpers
    # ------------------------------------------------------------------

    def _score_single(
        self,
        feat_name: str,
        value: str,
        options: dict,
        flags: list[str],
    ) -> int:
        if value not in options:
            flags.append(
                f"Unknown value '{value}' for feature '{feat_name}' — scored as 0. "
                f"Valid options: {list(options.keys())}"
            )
            return 0
        return options[value]

    def _score_multi(
        self,
        feat_name: str,
        values: list[str],
        options: dict,
        flags: list[str],
    ) -> int:
        total = 0
        for val in values:
            if val not in options:
                flags.append(
                    f"Unknown value '{val}' for feature '{feat_name}' — skipped. "
                    f"Valid options: {list(options.keys())}"
                )
                continue
            total += options[val]
        return total

    def _map_to_category(self, total: int) -> str:
        for cat, spec in self._categories.items():
            min_pts = spec["min_points"]
            max_pts = spec["max_points"]
            if max_pts is None:
                if total >= min_pts:
                    return cat
            elif min_pts <= total <= max_pts:
                return cat
        return "TR5"  # fallback for very high scores

    def _resolve_management(
        self,
        category: str,
        nodule_size_mm: Optional[float],
    ) -> dict:
        mgmt_spec = self._management.get(category, {})
        fna_threshold = mgmt_spec.get("fna_mm")
        followup_threshold = mgmt_spec.get("followup_mm")

        if fna_threshold is None:
            fna_recommended = False
            followup_recommended = False
        elif nodule_size_mm is None:
            fna_recommended = None
            followup_recommended = None
        elif nodule_size_mm >= fna_threshold:
            fna_recommended = True
            followup_recommended = False
        elif followup_threshold is not None and nodule_size_mm >= followup_threshold:
            fna_recommended = False
            followup_recommended = True
        else:
            fna_recommended = False
            followup_recommended = False

        return {
            "fna_recommended": fna_recommended,
            "fna_size_threshold_mm": fna_threshold,
            "followup_recommended": followup_recommended,
            "followup_size_threshold_mm": followup_threshold,
        }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _cli():
    import argparse

    parser = argparse.ArgumentParser(
        description="RadRules Rule Engine — deterministic radiology classifier"
    )
    parser.add_argument(
        "--system",
        required=True,
        help="System slug (e.g. acr_tirads). Looks up knowledge/{organ}/{slug}.md",
    )
    parser.add_argument(
        "--organ",
        default="thyroid",
        help="Organ directory under knowledge/ (default: thyroid)",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to JSON file with feature values (and optional nodule_size_mm)",
    )
    parser.add_argument(
        "--output",
        default="text",
        choices=["text", "json"],
        help="Output format (default: text)",
    )
    args = parser.parse_args()

    # Resolve knowledge file path
    here = Path(__file__).parent.parent
    knowledge_path = here / "knowledge" / args.organ / f"{args.system}.md"
    if not knowledge_path.exists():
        print(f"ERROR: Knowledge file not found: {knowledge_path}", file=sys.stderr)
        sys.exit(1)

    # Load input
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    with input_path.open() as f:
        input_data = json.load(f)

    features = input_data.get("features", input_data)
    nodule_size_mm = input_data.get("nodule_size_mm")

    # Run engine
    engine = RuleEngine(knowledge_path)
    result = engine.classify(features, nodule_size_mm=nodule_size_mm)

    if args.output == "json":
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(result)


if __name__ == "__main__":
    _cli()
