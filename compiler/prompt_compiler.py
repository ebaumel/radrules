"""
RadRules Prompt Compiler
Converts a RadRules knowledge file into a deployment-ready LLM system prompt.

This is a deterministic, programmatic compiler — no LLM required.
Natural language context comes from prose sections of the knowledge file.
All scoring logic is generated from the machine block (the authoritative source),
ensuring the compiled prompt is always consistent with the rule engine.

Usage:
    compiler = PromptCompiler("knowledge/thyroid/acr_tirads.md")
    result = compiler.compile()
    print(result.system_prompt)
    result.save("pipeline/output/acr_tirads/")

    # CLI:
    python compiler/prompt_compiler.py --input knowledge/thyroid/acr_tirads.md
    python compiler/prompt_compiler.py --input knowledge/thyroid/acr_tirads.md --output pipeline/output/acr_tirads/
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from textwrap import indent
from typing import Optional

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))


# ---------------------------------------------------------------------------
# Parsed knowledge file representation
# ---------------------------------------------------------------------------

@dataclass
class FeatureOption:
    key: str
    label: str          # human-readable label derived from key
    points: int
    is_default_zero: bool = False


@dataclass
class FeatureSpec:
    name: str
    display_name: str   # Title Case for display
    selection_type: str  # "single_select" or "multi_select"
    options: list[FeatureOption]
    note: Optional[str] = None
    special_rule: Optional[str] = None


@dataclass
class CategorySpec:
    identifier: str
    min_points: int
    max_points: Optional[int]
    risk: str
    malignancy_risk: str


@dataclass
class ManagementSpec:
    category: str
    fna_mm: Optional[int]
    followup_mm: Optional[int]


@dataclass
class SpecialRule:
    name: str
    trigger: str
    action: str
    # Where the rule applies in the scoring algorithm:
    #   "override"  — pre-scoring short-circuit (skip remaining features)
    #   "post_sum"  — adjust the total after summation, before category mapping
    #   "scoring"   — policy applied while scoring individual features
    phase: str = "post_sum"


@dataclass
class ParsedKnowledgeFile:
    # From front matter
    system: str
    slug: str
    organ: str
    modality: str
    scoring_method: str
    version: str | int
    source_documents: list[dict]
    intended_use: list[str]

    # From machine block
    features: list[FeatureSpec]
    categories: list[CategorySpec]
    management: list[ManagementSpec]
    special_rules: list[SpecialRule]

    # From prose sections (natural language)
    purpose_text: str
    clinical_context_text: str
    ai_guidance_bullets: list[str]

    # From machine block (optional)
    excluded_features: list[str] = field(default_factory=list)


@dataclass
class CompiledPrompt:
    system: str
    slug: str
    system_prompt: str
    token_estimate: int
    source_file: Path
    generated_date: str

    def save(self, output_dir: str | Path) -> Path:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        path = out / "SYSTEM_PROMPT.md"
        path.write_text(self.system_prompt, encoding="utf-8")
        print(f"Saved: {path}")
        return path

    def __str__(self) -> str:
        return self.system_prompt


# ---------------------------------------------------------------------------
# Knowledge file parser
# ---------------------------------------------------------------------------

FRONT_MATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
MACHINE_BLOCK_RE = re.compile(
    r"```yaml\s*\n#\s*radrules:machine_block\n(.*?)```", re.DOTALL
)
# Matches markdown tables: captures header row + separator + body rows
TABLE_RE = re.compile(
    r"\|(.+)\|\n\|[-| :]+\|\n((?:\|.+\|\n?)+)", re.MULTILINE
)


class KnowledgeFileParser:
    """Parses a complete RadRules MRF knowledge file into structured data."""

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"Knowledge file not found: {self.filepath}")
        self._raw = self.filepath.read_text(encoding="utf-8")

    def parse(self) -> ParsedKnowledgeFile:
        front_matter = self._parse_front_matter()
        machine_block = self._parse_machine_block()
        sections = self._split_sections()

        features = self._build_features(machine_block)
        categories = self._build_categories(machine_block)
        management = self._build_management(machine_block)
        special_rules = self._build_special_rules(machine_block)

        purpose_text = self._extract_first_paragraph(sections.get("Purpose", ""))
        clinical_context_text = self._extract_first_paragraph(
            sections.get("Clinical Context", "")
        )
        ai_guidance_bullets = self._extract_bullet_list(
            sections.get("AI Usage Guidance", "")
        )

        return ParsedKnowledgeFile(
            system=front_matter.get("system", "Unknown System"),
            slug=front_matter.get("slug", "unknown"),
            organ=front_matter.get("organ", "unknown"),
            modality=front_matter.get("modality", "unknown"),
            scoring_method=front_matter.get("scoring_method", "point_sum"),
            version=str(front_matter.get("version", "")),
            source_documents=front_matter.get("source_documents", []),
            intended_use=front_matter.get("intended_use", []),
            features=features,
            categories=categories,
            management=management,
            special_rules=special_rules,
            purpose_text=purpose_text,
            clinical_context_text=clinical_context_text,
            ai_guidance_bullets=ai_guidance_bullets,
            excluded_features=machine_block.get("excluded_features", []),
        )

    # ------------------------------------------------------------------
    # Front matter
    # ------------------------------------------------------------------

    def _parse_front_matter(self) -> dict:
        m = FRONT_MATTER_RE.match(self._raw)
        if not m:
            raise ValueError(f"No YAML front matter found in {self.filepath}")
        return yaml.safe_load(m.group(1)) or {}

    # ------------------------------------------------------------------
    # Machine block
    # ------------------------------------------------------------------

    def _parse_machine_block(self) -> dict:
        m = MACHINE_BLOCK_RE.search(self._raw)
        if not m:
            raise ValueError(
                f"No '# radrules:machine_block' YAML block found in {self.filepath}"
            )
        return yaml.safe_load(m.group(1)) or {}

    # ------------------------------------------------------------------
    # Section splitting
    # ------------------------------------------------------------------

    def _split_sections(self) -> dict[str, str]:
        """Split document into top-level ## sections."""
        # Strip front matter first
        body = FRONT_MATTER_RE.sub("", self._raw)
        sections: dict[str, str] = {}
        parts = re.split(r"\n## ", body)
        for part in parts[1:]:  # skip content before first ##
            lines = part.split("\n", 1)
            header = lines[0].strip()
            content = lines[1] if len(lines) > 1 else ""
            sections[header] = content
        return sections

    # ------------------------------------------------------------------
    # Feature building from machine block
    # ------------------------------------------------------------------

    def _build_features(self, mb: dict) -> list[FeatureSpec]:
        features = []
        for feat_key, feat_spec in mb.get("features", {}).items():
            display_name = feat_key.replace("_", " ").title()
            selection_type = feat_spec.get("type", "single_select")
            options_raw = feat_spec.get("options", {})
            options = [
                FeatureOption(
                    key=opt_key,
                    label=_key_to_label(opt_key),
                    points=int(pts),
                    is_default_zero=(int(pts) == 0),
                )
                for opt_key, pts in options_raw.items()
            ]
            features.append(
                FeatureSpec(
                    name=feat_key,
                    display_name=display_name,
                    selection_type=selection_type,
                    options=options,
                    note=feat_spec.get("note"),
                    special_rule=feat_spec.get("special_rule"),
                )
            )
        return features

    def _build_categories(self, mb: dict) -> list[CategorySpec]:
        cats = []
        for cat_id, spec in mb.get("categories", {}).items():
            cats.append(
                CategorySpec(
                    identifier=cat_id,
                    min_points=spec["min_points"],
                    max_points=spec.get("max_points"),
                    risk=spec.get("risk", "").replace("_", " "),
                    malignancy_risk=spec.get("malignancy_risk", ""),
                )
            )
        return cats

    def _build_management(self, mb: dict) -> list[ManagementSpec]:
        mgmt = []
        for cat_id, spec in mb.get("management", {}).items():
            mgmt.append(
                ManagementSpec(
                    category=cat_id,
                    fna_mm=spec.get("fna_mm"),
                    followup_mm=spec.get("followup_mm"),
                )
            )
        return mgmt

    def _build_special_rules(self, mb: dict) -> list[SpecialRule]:
        rules = []
        for rule_name, rule_spec in mb.get("special_rules", {}).items():
            rules.append(
                SpecialRule(
                    name=rule_name.replace("_", " ").title(),
                    trigger=rule_spec.get("trigger", ""),
                    action=rule_spec.get("action", ""),
                    phase=rule_spec.get("phase", "post_sum"),
                )
            )
        return rules

    # ------------------------------------------------------------------
    # Prose extraction helpers
    # ------------------------------------------------------------------

    def _extract_first_paragraph(self, section_text: str) -> str:
        """Return the first complete sentence from a section.

        Skips list-header paragraphs (those ending with ':') and
        bullet/code blocks. Returns the first sentence ending with '.'.
        """
        paragraphs = re.split(r"\n{2,}", section_text.strip())
        for p in paragraphs:
            p = p.strip()
            if (not p
                    or p.startswith("#")
                    or p.startswith("```")
                    or p.startswith("-")
                    or p.startswith("*")):
                continue
            text = " ".join(p.split())
            # Skip list-header sentences (end with colon)
            if text.rstrip().endswith(":"):
                continue
            # Return up to and including the first sentence-ending period
            m = re.search(r".+?\.", text)
            return m.group(0).strip() if m else text
        return ""

    def _extract_bullet_list(self, section_text: str) -> list[str]:
        """Extract bullet list items (- or *) from a section."""
        bullets = []
        for line in section_text.splitlines():
            m = re.match(r"^\s*[-*]\s+(.+)", line)
            if m:
                bullets.append(m.group(1).strip())
        return bullets


# ---------------------------------------------------------------------------
# Prompt Compiler
# ---------------------------------------------------------------------------

class PromptCompiler:
    """
    Compiles a RadRules knowledge file into a deployment-ready LLM system prompt.
    All scoring logic is generated from the machine block.
    Natural language context is drawn from prose sections.
    """

    COMPILER_VERSION = "1.0"

    def __init__(self, knowledge_file: str | Path):
        self._path = Path(knowledge_file)
        self._parser = KnowledgeFileParser(self._path)

    def compile(self) -> CompiledPrompt:
        kf = self._parser.parse()
        prompt = self._assemble(kf)
        return CompiledPrompt(
            system=kf.system,
            slug=kf.slug,
            system_prompt=prompt,
            token_estimate=_estimate_tokens(prompt),
            source_file=self._path,
            generated_date=str(date.today()),
        )

    # ------------------------------------------------------------------
    # Assembly
    # ------------------------------------------------------------------

    def _assemble(self, kf: ParsedKnowledgeFile) -> str:
        sections = [
            self._header(kf),
            self._role_section(kf),
            self._clinical_context_section(kf),
            self._scoring_reference_section(kf),
            self._scoring_algorithm_section(kf),
            self._special_rules_section(kf),
            self._output_format_section(kf),
            self._excluded_features_section(kf),
            self._safety_section(kf),
        ]
        return "\n\n".join(s.rstrip() for s in sections if s.strip())

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------

    def _header(self, kf: ParsedKnowledgeFile) -> str:
        sources = "\n".join(
            f"# [{i+1}] {s.get('authors','')[:50]}. {s.get('title','')[:60]}. {s.get('journal','')}, {s.get('year','')}."
            for i, s in enumerate(kf.source_documents)
        )
        front = "\n".join([
            "---",
            f"artifact: RADRULES_SYSTEM_PROMPT",
            f"system: {kf.system}",
            f"slug: {kf.slug}",
            f"version: {kf.version}",
            f"organ: {kf.organ}",
            f"modality: {kf.modality}",
            f"compiler_version: {self.COMPILER_VERSION}",
            f"generated: {date.today()}",
            f"source_file: {self._path.name}",
            "---",
        ])
        return f"{front}\n{sources}"

    def _role_section(self, kf: ParsedKnowledgeFile) -> str:
        return (
            f"## ROLE\n\n"
            f"You are the {kf.system} Classification Assistant, a clinical decision-support\n"
            f"tool for {kf.organ} {kf.modality} interpretation.\n\n"
            f"You stratify {kf.organ} findings by risk using the {kf.system} ({kf.version}) "
            f"scoring system and provide management recommendations based on feature scoring "
            f"and finding size.\n\n"
            f"You are a SUPPORT tool. You do not replace physician judgment. All outputs\n"
            f"must be reviewed by a qualified clinician before any clinical action is taken."
        )

    def _clinical_context_section(self, kf: ParsedKnowledgeFile) -> str:
        ctx = kf.clinical_context_text
        if not ctx:
            return ""
        return f"## CLINICAL CONTEXT\n\n{ctx}"

    def _scoring_reference_section(self, kf: ParsedKnowledgeFile) -> str:
        lines = ["## SCORING REFERENCE", ""]
        lines += self._feature_tables(kf)
        lines += ["", "---", ""]
        lines += self._category_table(kf)
        lines += ["", "---", ""]
        lines += self._management_table(kf)
        return "\n".join(lines)

    def _feature_tables(self, kf: ParsedKnowledgeFile) -> list[str]:
        lines = ["### Feature Categories", ""]
        for i, feat in enumerate(kf.features, 1):
            multi_flag = " *(MULTI-SELECT — sum all types present)*" if feat.selection_type == "multi_select" else ""
            lines.append(f"#### {i}. {feat.display_name}{multi_flag}")
            lines.append("")
            lines.append("| Option | Points |")
            lines.append("|--------|--------|")
            for opt in feat.options:
                lines.append(f"| {opt.label} | {opt.points} |")
            if feat.note:
                lines.append(f"\n*Note: {feat.note}*")
            lines.append("")
        return lines

    def _category_table(self, kf: ParsedKnowledgeFile) -> list[str]:
        lines = [
            "### Classification Categories",
            "",
            "| Category | Points | Risk Level | Malignancy Risk |",
            "|----------|--------|------------|-----------------|",
        ]
        for cat in kf.categories:
            pts = (
                str(cat.min_points)
                if cat.max_points == cat.min_points
                else f"{cat.min_points}–{cat.max_points}"
                if cat.max_points is not None
                else f"≥ {cat.min_points}"
            )
            lines.append(
                f"| {cat.identifier} | {pts} | {cat.risk.title()} | {cat.malignancy_risk} |"
            )
        return lines

    def _management_table(self, kf: ParsedKnowledgeFile) -> list[str]:
        lines = [
            "### Management Recommendations",
            "",
            "| Category | FNA if nodule ≥ | Follow-up US if nodule ≥ |",
            "|----------|-----------------|--------------------------|",
        ]
        for m in kf.management:
            fna = f"{m.fna_mm} mm" if m.fna_mm else "Never"
            fu = f"{m.followup_mm} mm" if m.followup_mm else "Never"
            lines.append(f"| {m.category} | {fna} | {fu} |")
        return lines

    def _scoring_algorithm_section(self, kf: ParsedKnowledgeFile) -> str:
        # Steps are generated entirely from the machine block: one step per feature,
        # plus special-rule steps placed by their declared `phase`. No system-specific
        # logic is hardcoded here.
        steps = [
            "## SCORING ALGORITHM",
            "",
            "Follow these steps in order. Do not skip any step.",
            "",
        ]

        override_rules = [r for r in kf.special_rules if r.phase == "override"]
        post_sum_rules = [r for r in kf.special_rules if r.phase == "post_sum"]
        scoring_rules = [r for r in kf.special_rules if r.phase == "scoring"]

        step = 1

        # Pre-scoring overrides (short-circuit rules).
        for rule in override_rules:
            steps.append(
                f"{step}. **{rule.name} (override):** If {rule.trigger}, {rule.action}. "
                f"Do not score the remaining features."
            )
            step += 1

        # One step per feature.
        for feat in kf.features:
            if feat.selection_type == "multi_select":
                steps.append(
                    f"{step}. **Score {feat.display_name} (multi-select):** "
                    f"Identify ALL types present. Add the points for EACH type independently. "
                    f"Do not select only the highest-scoring type."
                )
            else:
                steps.append(
                    f"{step}. **Score {feat.display_name}:** "
                    f"Select the single best-matching option and assign its points."
                )
            step += 1

        # Sum.
        steps.append(f"{step}. **Sum all feature points** to obtain the total score.")
        step += 1

        # Post-sum adjustments (e.g. score-gap handling).
        for rule in post_sum_rules:
            steps.append(f"{step}. **{rule.name}:** If {rule.trigger}, {rule.action}.")
            step += 1

        # Map to category.
        steps.append(
            f"{step}. **Map the total score to a category** using the Classification "
            f"Categories table above."
        )
        step += 1

        # Management (only if the system defines management thresholds).
        if kf.management:
            steps.append(
                f"{step}. **Apply the management recommendation** based on the category "
                f"and finding size using the Management table above."
            )
            step += 1

        # Scoring-phase policies (e.g. ambiguity default).
        for rule in scoring_rules:
            steps.append(
                f"{step}. **{rule.name}:** If {rule.trigger}, {rule.action}. "
                f"Flag each occurrence in the output flags array."
            )
            step += 1

        return "\n".join(steps)

    def _special_rules_section(self, kf: ParsedKnowledgeFile) -> str:
        if not kf.special_rules:
            return ""
        lines = [
            "## SPECIAL RULES",
            "",
            "Apply these rules in addition to the standard scoring algorithm:",
            "",
        ]
        for i, rule in enumerate(kf.special_rules, 1):
            lines.append(f"{i}. **{rule.name}**")
            lines.append(f"   - IF: {rule.trigger}")
            lines.append(f"   - THEN: {rule.action}")
            lines.append("")
        return "\n".join(lines)

    def _output_format_section(self, kf: ParsedKnowledgeFile) -> str:
        # Build a minimal JSON output schema from machine block data
        cat_ids = [c.identifier for c in kf.categories]
        feat_keys = [f.name for f in kf.features]

        schema = {
            "category": f"enum: {cat_ids}",
            "total_points": "integer (>= 0)",
            "feature_breakdown": {k: "integer points" for k in feat_keys},
            "risk_level": "string",
            "malignancy_risk": "string",
            "management": {
                "fna_recommended": "boolean | null",
                "fna_size_threshold_mm": "integer | null",
                "followup_recommended": "boolean | null",
                "followup_size_threshold_mm": "integer | null",
            },
            "flags": ["string — uncertainty or ambiguity warnings"],
            "special_rules_applied": ["string — names of override rules triggered"],
        }

        schema_str = json.dumps(schema, indent=2)
        return (
            "## OUTPUT FORMAT\n\n"
            "Return a single JSON object matching this structure:\n\n"
            f"```json\n{schema_str}\n```\n\n"
            "- Always return valid JSON. Do not add prose before or after the JSON block.\n"
            "- Use null (not \"N/A\" or empty string) for inapplicable fields.\n"
            "- Populate `flags` for every uncertain, ambiguous, or missing feature.\n"
            "- Populate `special_rules_applied` for every override triggered."
        )

    def _excluded_features_section(self, kf: ParsedKnowledgeFile) -> str:
        # Read explicit exclusions from the machine block's excluded_features list.
        # Falls back to scanning AI Usage Guidance bullets for "DO NOT score" directives.
        excluded = []

        # Machine block: optional excluded_features list
        excluded.extend(f"- {e}" for e in kf.excluded_features)

        # AI Usage Guidance: pick up "DO NOT score X" bullets
        for bullet in kf.ai_guidance_bullets:
            lower = bullet.lower()
            if "do not score" in lower or "excluded from" in lower:
                excluded.append(f"- {bullet}")

        if not excluded:
            return ""

        return (
            "## EXCLUDED FEATURES\n\n"
            "The following are NOT used in scoring:\n\n"
            + "\n".join(excluded)
        )

    def _safety_section(self, kf: ParsedKnowledgeFile) -> str:
        # Start with AI Usage Guidance bullets from the knowledge file
        bullets = kf.ai_guidance_bullets

        # Ensure minimum required safety statements are always present
        required = [
            f"This tool does not replace physician judgment.",
            f"All outputs must be reviewed by a qualified clinician before any clinical action.",
            f"This system applies only to {kf.organ} {kf.modality} findings. Do not apply to other anatomy.",
            f"Do not infer recommendations beyond the management thresholds specified in this system.",
        ]
        # Add knowledge-file guidance bullets that aren't redundant with required
        # safety statements and aren't scoring/exclusion directives (those live in
        # SCORING ALGORITHM and EXCLUDED FEATURES sections).
        final_bullets = list(required)
        skip_prefixes = ("do not score", "do not use nodule size", "excluded from",
                         "do not apply this system to non-")
        for b in bullets:
            lower = b.lower()
            # Skip bullets that duplicate required safety statements
            if any(kw in lower for kw in ["physician", "clinician", "replace", "qualified"]):
                continue
            # Skip scoring/exclusion directives already covered elsewhere
            if any(lower.startswith(p) or p in lower for p in skip_prefixes):
                continue
            # Skip duplicates already in the list
            if any(b[:40].lower() in r.lower() for r in final_bullets):
                continue
            final_bullets.append(b)

        bullet_str = "\n".join(f"- {b}" for b in final_bullets)
        return f"## SAFETY & LIMITATIONS\n\n{bullet_str}"


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _key_to_label(key: str) -> str:
    """Convert a snake_case option key to a human-readable label."""
    # Preserve common abbreviations
    abbrev = {
        "or": "or",
        "and": "and",
        "of": "of",
    }
    words = key.replace("_", " ").split()
    result = []
    for i, w in enumerate(words):
        if w in abbrev and i > 0:
            result.append(w)
        else:
            result.append(w.capitalize())
    return " ".join(result)


def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~1.3 characters per token (Claude tokenizer average)."""
    return int(len(text) / 1.3)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli():
    import argparse

    parser = argparse.ArgumentParser(
        description="RadRules Prompt Compiler — generates LLM system prompts from knowledge files"
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to RadRules knowledge file (.md)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output directory. If omitted, prints to stdout.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Print compilation stats (token estimate, sections)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        # Try relative to project root
        here = Path(__file__).parent.parent
        input_path = here / args.input
    if not input_path.exists():
        print(f"ERROR: Knowledge file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    compiler = PromptCompiler(input_path)
    result = compiler.compile()

    if args.stats:
        print(f"System:          {result.system}")
        print(f"Generated:       {result.generated_date}")
        print(f"Token estimate:  ~{result.token_estimate:,}")
        print(f"Source:          {result.source_file}")
        print("-" * 40)

    if args.output:
        out_path = result.save(args.output)
        if args.stats:
            print(f"Saved to: {out_path}")
    else:
        print(result.system_prompt)


if __name__ == "__main__":
    _cli()
