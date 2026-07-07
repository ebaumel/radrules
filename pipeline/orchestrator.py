"""
orchestrator.py — RadRules 5-Agent Pipeline Orchestrator

Runs the full pipeline against a RadRules knowledge file:

  Agent 1 (Intake)       → canonical extraction
  Agent 2 (Schema)       → three JSON schemas
  Agent 3 (Prompt Eng.)  → system prompt + few-shot examples
  Agent 4 (Validator)    → validation report (feedback loop → Agent 3, max 3 cycles)
  Agent 5 (Formatter)    → four final artifacts

Usage (programmatic):
    from pipeline.orchestrator import Pipeline
    result = Pipeline("knowledge/thyroid/acr_tirads.md").run()

Usage (CLI):
    python pipeline/run_pipeline.py --input knowledge/thyroid/acr_tirads.md
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import anthropic
import yaml

from engine.rule_engine import KnowledgeFileParser, RuleEngine

# ---------------------------------------------------------------------------
# Agent configuration (mirrors agent md front matter)
# ---------------------------------------------------------------------------

AGENTS_DIR = Path(__file__).parent / "agents"

AGENT_CONFIG = {
    "intake": {
        "md_file": "01_intake_agent.md",
        "temperature": 0.2,
        "model": "claude-opus-4-8",
        "max_tokens": 8192,
    },
    "schema": {
        "md_file": "02_schema_agent.md",
        "temperature": 0.0,
        "model": "claude-opus-4-8",
        "max_tokens": 8192,
    },
    "prompt_engineer": {
        "md_file": "03_prompt_agent.md",
        "temperature": 0.1,  # low but non-zero: determinism matters, slight variation aids phrasing
        "model": "claude-opus-4-8",
        "max_tokens": 8192,
    },
    "validator": {
        "md_file": "04_validation_agent.md",
        "temperature": 0.0,  # deterministic judge
        "model": "claude-opus-4-8",
        "max_tokens": 8192,
    },
    "formatter": {
        "md_file": "05_formatter_agent.md",
        "temperature": 0.2,
        "model": "claude-opus-4-8",
        "max_tokens": 32768,
    },
}

MAX_FEEDBACK_CYCLES = 3

# Anthropic pricing (USD per million tokens) — update when pricing changes
_INPUT_COST_PER_MTOK  = 15.00   # claude-opus-4-8 input
_OUTPUT_COST_PER_MTOK = 75.00   # claude-opus-4-8 output


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

@dataclass
class PipelineState:
    """Holds all artifacts as the pipeline progresses."""

    knowledge_file: Path
    slug: str = ""

    # Per-agent outputs
    agent1_output: str = ""
    agent2_output: str = ""
    agent3_output_a: str = ""   # system prompt artifact
    agent3_output_b: str = ""   # few-shot examples
    agent4_output: str = ""     # validation report
    agent5_output: str = ""     # formatted final artifacts

    # Feedback loop tracking
    feedback_cycles: int = 0
    approval_status: str = ""
    validation_score: float = 0.0

    # Timing
    start_time: float = field(default_factory=time.time)
    agent_timings: dict[str, float] = field(default_factory=dict)

    # Final artifact paths
    output_paths: dict[str, Path] = field(default_factory=dict)

    def elapsed(self) -> str:
        secs = time.time() - self.start_time
        return f"{secs:.1f}s"


# ---------------------------------------------------------------------------
# System prompt loader
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_RE = re.compile(r"## SYSTEM PROMPT\s*\n```\n(.*?)\n```", re.DOTALL)


def _load_system_prompt(agent_key: str) -> str:
    """Extract the system prompt from an agent blueprint .md file."""
    md_path = AGENTS_DIR / AGENT_CONFIG[agent_key]["md_file"]
    raw = md_path.read_text(encoding="utf-8")
    match = _SYSTEM_PROMPT_RE.search(raw)
    if not match:
        raise ValueError(f"Could not parse system prompt from {md_path}")
    return match.group(1).strip()


# ---------------------------------------------------------------------------
# Agent runner
# ---------------------------------------------------------------------------

class AgentRunner:
    """Wraps a single Anthropic API call for one pipeline agent."""

    def __init__(self, client: anthropic.Anthropic, agent_key: str, dry_run: bool = False):
        self._client = client
        self._key = agent_key
        self._dry_run = dry_run
        cfg = AGENT_CONFIG[agent_key]
        self._system_prompt = _load_system_prompt(agent_key)
        self._temperature = cfg["temperature"]
        self._model = cfg["model"]
        self._max_tokens = cfg["max_tokens"]
        self._calls: list[tuple[str, int, int]] = []  # (label, input_tokens, output_tokens)

    def run(self, user_content: str, label: str = "") -> str:
        """Call the API and return the text response."""
        tag = label or self._key

        if self._dry_run:
            return self._dry_run_response(tag, user_content)

        print(f"  [{tag}] calling {self._model} (temp={self._temperature}) ...", end=" ", flush=True)
        t0 = time.time()

        with self._client.messages.stream(
            model=self._model,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
            system=self._system_prompt,
            messages=[{"role": "user", "content": user_content}],
        ) as stream:
            text = stream.get_final_text()
            final = stream.get_final_message()

        elapsed = time.time() - t0
        tokens_in = final.usage.input_tokens
        tokens_out = final.usage.output_tokens
        self._calls.append((tag, tokens_in, tokens_out))
        print(f"done ({elapsed:.1f}s, {tokens_in:,}→{tokens_out:,} tokens)")
        return text

    def usage_summary(self) -> dict:
        """Return per-call and cumulative token counts."""
        return {
            "calls": self._calls,
            "total_input": sum(c[1] for c in self._calls),
            "total_output": sum(c[2] for c in self._calls),
        }

    def _dry_run_response(self, label: str, user_content: str) -> str:
        """Print a wiring summary and return a minimal stub response."""
        sp_lines = self._system_prompt.count("\n")
        uc_lines = user_content.count("\n")
        sp_chars = len(self._system_prompt)
        uc_chars = len(user_content)
        est_in = (sp_chars + uc_chars) // 4
        est_out = self._max_tokens // 4  # rough midpoint estimate

        print(f"  [{label}] DRY RUN — {self._model} (temp={self._temperature})")
        print(f"    system prompt : {sp_lines} lines, {sp_chars:,} chars")
        print(f"    user message  : {uc_lines} lines, {uc_chars:,} chars")
        print(f"    sections      : {_summarise_sections(user_content)}")
        print(f"    ~est. tokens  : {est_in:,} in / {est_out:,} out")

        return _DRY_RUN_STUBS[self._key]


def _summarise_sections(text: str) -> str:
    """Return a comma-separated list of ## section headers found in text."""
    headers = re.findall(r"^## (.+)", text, re.MULTILINE)
    return ", ".join(headers) if headers else "(none)"


# Minimal stub responses — realistic enough for the orchestrator to parse
# all control-flow signals without making any API calls.
_DRY_RUN_STUBS: dict[str, str] = {
    "intake": """\
# SYSTEM_METADATA
[DRY RUN] system: acr_tirads, version: 2017, organ: thyroid, modality: ultrasound

# FEATURE_CATEGORIES
[DRY RUN] composition (single_select), echogenicity (single_select),
shape (single_select), margin (single_select), echogenic_foci (multi_select)

# CLASSIFICATION_CATEGORIES
[DRY RUN] TR1=0, TR2=2, TR3=3, TR4=4–6, TR5=≥7

# MANAGEMENT_RECOMMENDATIONS
[DRY RUN] TR3: FNA≥25mm, FU≥15mm; TR4: FNA≥15mm, FU≥10mm; TR5: FNA≥10mm, FU≥5mm

# SPECIAL_RULES
[DRY RUN] spongiform_override, score_gap, ambiguity_default

# AMBIGUITY_POLICY
[DRY RUN] Select higher-point option when uncertain; flag in output.

# MACHINE_READABLE_BLOCK
[DRY RUN — verbatim copy would appear here]

# COMPLETENESS_SCORE
95 — all sections present, no mismatches detected.

# AMBIGUITY_LOG
No issues found.

# SEED_TEST_CASES
[DRY RUN — generated test cases would appear here]
""",

    "schema": """\
[DRY RUN] Schema generation skipped.

```json NODULE_INPUT_SCHEMA
{"$schema": "http://json-schema.org/draft-07/schema#", "type": "object",
 "properties": {"composition": {"type": "string"}, "echogenic_foci": {"type": "array"}},
 "x-dry-run": true}
```

```json CLASSIFICATION_OUTPUT_SCHEMA
{"$schema": "http://json-schema.org/draft-07/schema#", "type": "object",
 "properties": {"category": {"type": "string"}, "total_points": {"type": "integer"}},
 "x-dry-run": true}
```

```json FULL_VOCABULARY
{"composition": [{"key": "solid_or_almost_solid", "label": "Solid or Almost Solid", "points": 2}],
 "x-dry-run": true}
```
""",

    "prompt_engineer": """\
[DRY RUN] System prompt artifact (Artifact A) would appear here.

## ARTIFACT B
[DRY RUN] Few-shot examples would appear here.
""",

    "validator": """\
# VALIDATION_REPORT

## APPROVAL_STATUS: APPROVED

## DIMENSION_SCORES
| Dimension            | Score | Weight | Weighted |
|----------------------|-------|--------|---------|
| Clinical Accuracy    | 95    | 35%    | 33.25   |
| Schema Integrity     | 95    | 20%    | 19.00   |
| Prompt Completeness  | 90    | 20%    | 18.00   |
| Safety & Compliance  | 100   | 15%    | 15.00   |
| AI Optimization      | 90    | 5%     | 4.50    |
| Coverage Completeness| 95    | 5%     | 4.75    |
| **FINAL SCORE**      |       |        | **94.50** |

## CRITICAL_FINDINGS
None.

## MAJOR_FINDINGS
None (dry run — no actual validation performed).

## MINOR_FINDINGS
None.

## STRESS_TEST_RESULTS
[DRY RUN — stress tests skipped]

## CORRECTION_DIRECTIVES
None.

## APPROVAL_RATIONALE
Dry run — no real validation was performed. This stub response allows the
orchestrator to exercise all wiring through Agent 5.
""",

    "formatter": """\
=== ARTIFACT_01_SYSTEM_PROMPT.md ===
[DRY RUN] Final system prompt would appear here.
=== END ARTIFACT_01 ===

=== ARTIFACT_02_SCHEMAS.json ===
{"dry_run": true}
=== END ARTIFACT_02 ===

=== ARTIFACT_03_FEW_SHOT_EXAMPLES.md ===
[DRY RUN] Few-shot examples would appear here.
=== END ARTIFACT_03 ===

=== ARTIFACT_04_DECISION_TREE.md ===
[DRY RUN] Decision tree would appear here.
=== END ARTIFACT_04 ===

=== DELIVERY_SUMMARY ===
- Artifacts delivered: 4
- Validation status: APPROVED
- Validation score: 94.50
- Corrections applied: 0
- Stress tests passed: DRY RUN
- Token count (Artifact 01): DRY RUN
=== END DELIVERY_SUMMARY ===
""",
}


# ---------------------------------------------------------------------------
# Approval status parser
# ---------------------------------------------------------------------------

_APPROVAL_RE = re.compile(
    r"APPROVAL_STATUS:\s*(APPROVED|APPROVED_WITH_REVISIONS|REJECTED)", re.IGNORECASE
)
_SCORE_RE = re.compile(r"\*\*FINAL SCORE\*\*\s*(?:\|[^|]*){1,3}\|\s*\*\*([\d.]+)\*\*", re.IGNORECASE)


def _parse_approval(report: str) -> tuple[str, float]:
    """Return (status, final_score) from a validation report."""
    status_match = _APPROVAL_RE.search(report)
    status = status_match.group(1).upper() if status_match else "UNKNOWN"

    score_match = _SCORE_RE.search(report)
    score = float(score_match.group(1)) if score_match else 0.0

    return status, score


# ---------------------------------------------------------------------------
# Output extractor (Agent 5 produces delimited artifact blocks)
# ---------------------------------------------------------------------------

_ARTIFACT_RE = re.compile(
    r"===\s*(ARTIFACT_\d+_\S+\.(?:md|json))\s*===\n(.*?)\n===\s*END\s+ARTIFACT_\d+",
    re.DOTALL,
)
_SUMMARY_RE = re.compile(
    r"===\s*DELIVERY_SUMMARY\s*===\n(.*?)\n===\s*END\s+DELIVERY_SUMMARY",
    re.DOTALL,
)


def _extract_artifacts(formatter_output: str) -> dict[str, str]:
    """Parse === ARTIFACT_XX_NAME.ext === ... === END ARTIFACT_XX === blocks."""
    artifacts: dict[str, str] = {}
    for match in _ARTIFACT_RE.finditer(formatter_output):
        artifacts[match.group(1)] = match.group(2).strip()

    summary = _SUMMARY_RE.search(formatter_output)
    if summary:
        artifacts["DELIVERY_SUMMARY.md"] = summary.group(1).strip()

    return artifacts


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

class Pipeline:
    """
    Executes the full 5-agent RadRules pipeline.

    Parameters
    ----------
    knowledge_file : str or Path
        Path to a RadRules knowledge file (MRF format).
    output_dir : str or Path, optional
        Root output directory. Defaults to pipeline/output/{slug}/.
    stress_test_file : str or Path, optional
        YAML stress test library passed to Agent 4. If None, Agent 4 is
        told to derive tests from the knowledge file itself.
    api_key : str, optional
        Anthropic API key. Defaults to ANTHROPIC_API_KEY env variable.
    """

    def __init__(
        self,
        knowledge_file: str | Path,
        output_dir: Optional[str | Path] = None,
        stress_test_file: Optional[str | Path] = None,
        api_key: Optional[str] = None,
        dry_run: bool = False,
    ):
        self._kf_path = Path(knowledge_file)
        if not self._kf_path.exists():
            raise FileNotFoundError(f"Knowledge file not found: {self._kf_path}")

        self._stress_test_path = Path(stress_test_file) if stress_test_file else None
        self._dry_run = dry_run

        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
        self._knowledge_text: str | None = None  # cached on first read

        # Derive slug from filename
        slug = self._kf_path.stem  # e.g. acr_tirads
        self._output_dir = Path(output_dir) if output_dir else (
            Path(__file__).parent / "output" / slug
        )

        self._state = PipelineState(knowledge_file=self._kf_path, slug=slug)
        self._validate_knowledge_file()

    # ------------------------------------------------------------------
    # Knowledge file validation
    # ------------------------------------------------------------------

    def _validate_knowledge_file(self) -> None:
        """Fail fast if the file is not a valid RadRules knowledge file."""
        raw = self._kf_path.read_text(encoding="utf-8")

        if not raw.startswith("---"):
            raise ValueError(
                f"{self._kf_path.name} is missing YAML front matter. "
                "RadRules knowledge files must begin with a '---' front matter block."
            )

        try:
            KnowledgeFileParser(self._kf_path).machine_block
        except ValueError as exc:
            raise ValueError(
                f"{self._kf_path.name} is not a valid RadRules knowledge file: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> PipelineState:
        """Run the full pipeline and return the final state."""
        print(f"\nRadRules Pipeline — {self._kf_path.name}")
        print("=" * 60)

        self._run_agent1()
        self._run_agent2()
        self._run_agent3_4_loop()

        if self._state.approval_status == "ESCALATED":
            self._save_escalation_report()
            report = self._report_token_usage()
            (self._output_dir / "TOKEN_REPORT.md").write_text(report.strip(), encoding="utf-8")
            state = self._state
            print(f"\nPipeline halted (escalated) in {state.elapsed()}")
            print(f"  Status:  {state.approval_status}")
            print(f"  Cycles:  {state.feedback_cycles}")
            print(f"  Report:  {self._output_dir}/ESCALATION_REPORT.md")
            return state

        self._run_agent5()
        self._save_outputs()
        report = self._report_token_usage()
        (self._output_dir / "TOKEN_REPORT.md").write_text(report.strip(), encoding="utf-8")
        print(f"  Saved: TOKEN_REPORT.md")

        state = self._state
        print(f"\nPipeline complete in {state.elapsed()}")
        print(f"  Status:  {state.approval_status}")
        print(f"  Score:   {state.validation_score}")
        print(f"  Cycles:  {state.feedback_cycles}")
        print(f"  Output:  {self._output_dir}/")
        return state

    # ------------------------------------------------------------------
    # Agent 1 — Intake & Extraction
    # ------------------------------------------------------------------

    def _knowledge_file_text(self) -> str:
        if self._knowledge_text is None:
            self._knowledge_text = self._kf_path.read_text(encoding="utf-8")
        return self._knowledge_text

    def _run_agent1(self):
        print("\nAgent 1 — Intake & Extraction")
        self._runner1 = AgentRunner(self._client, "intake", self._dry_run)

        knowledge_text = self._knowledge_file_text()
        user_msg = f"## KNOWLEDGE_FILE\n\n{knowledge_text}"

        t0 = time.time()
        self._state.agent1_output = self._runner1.run(user_msg, "Agent 1")
        self._state.agent_timings["agent1"] = time.time() - t0

    # ------------------------------------------------------------------
    # Agent 2 — Schema Architect
    # ------------------------------------------------------------------

    def _run_agent2(self):
        print("\nAgent 2 — Schema Architect")
        self._runner2 = AgentRunner(self._client, "schema", self._dry_run)

        user_msg = (
            "## AGENT_1_OUTPUT\n\n"
            + self._state.agent1_output
        )

        t0 = time.time()
        self._state.agent2_output = self._runner2.run(user_msg, "Agent 2")
        self._state.agent_timings["agent2"] = time.time() - t0

        if "SCHEMA_GENERATION_HALTED" in self._state.agent2_output:
            raise RuntimeError(
                "Agent 2 halted — Agent 1 extraction is incomplete. "
                "Review Agent 2 output for details before re-running."
            )

    # ------------------------------------------------------------------
    # Agent 3 ↔ Agent 4 — Prompt Engineer + Validator feedback loop
    # ------------------------------------------------------------------

    def _run_agent3_4_loop(self):
        print("\nAgent 3/4 — Prompt Engineer ↔ Validator (max 3 cycles)")

        self._runner3 = AgentRunner(self._client, "prompt_engineer", self._dry_run)
        self._runner4 = AgentRunner(self._client, "validator", self._dry_run)

        stress_tests = self._load_stress_tests()
        engine_results = self._engine_ground_truth(stress_tests)

        feedback: Optional[str] = None

        for cycle in range(1, MAX_FEEDBACK_CYCLES + 1):
            self._state.feedback_cycles = cycle

            # --- Agent 3 ---
            user_msg3 = self._build_agent3_input(feedback)
            label3 = f"Agent 3 (cycle {cycle})"
            t0 = time.time()
            agent3_raw = self._runner3.run(user_msg3, label3)
            self._state.agent_timings[f"agent3_cycle{cycle}"] = time.time() - t0

            # Split Agent 3 output into Artifact A and Artifact B
            self._state.agent3_output_a, self._state.agent3_output_b = (
                self._split_agent3_output(agent3_raw)
            )

            # --- Agent 4 ---
            user_msg4 = self._build_agent4_input(stress_tests, engine_results)
            label4 = f"Agent 4 (cycle {cycle})"
            t0 = time.time()
            self._state.agent4_output = self._runner4.run(user_msg4, label4)
            self._state.agent_timings[f"agent4_cycle{cycle}"] = time.time() - t0

            status, score = _parse_approval(self._state.agent4_output)
            self._state.approval_status = status
            self._state.validation_score = score

            print(f"    → {status} (score {score:.1f})")

            # Clean approval — no outstanding corrections. Ship as-is.
            if status == "APPROVED":
                break

            # Explicit escalation from the validator.
            if "ESCALATION_STATUS: MAX_CYCLES_EXCEEDED" in self._state.agent4_output:
                self._state.approval_status = "ESCALATED"
                print(f"    ⚠ Escalation triggered — saving report and halting pipeline")
                break

            if cycle == MAX_FEEDBACK_CYCLES:
                # Out of cycles. APPROVED_WITH_REVISIONS is still an approving verdict,
                # so accept it — its remaining corrections were applied this cycle.
                # A REJECTED verdict here is a genuine failure — escalate.
                if status == "APPROVED_WITH_REVISIONS":
                    print(f"    → accepted with revisions after {cycle} cycles")
                else:
                    self._state.approval_status = "ESCALATED"
                    print(f"    ⚠ Max cycles ({MAX_FEEDBACK_CYCLES}) reached without approval — halting")
                break

            # REJECTED or APPROVED_WITH_REVISIONS — send correction directives back to
            # Agent 3 so the revisions are actually applied, then re-validate.
            feedback = self._state.agent4_output
            if status == "APPROVED_WITH_REVISIONS":
                print(f"    → approved with revisions — sending directives to Agent 3 to apply (cycle {cycle + 1})")
            else:
                print(f"    → REJECTED — sending correction directives to Agent 3 (cycle {cycle + 1})")

    def _build_agent3_input(self, feedback: Optional[str]) -> str:
        parts = [
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
        ]
        if feedback:
            parts.append("## FEEDBACK\n\n" + feedback)
        return "\n\n---\n\n".join(parts)

    def _build_agent4_input(self, stress_tests: str, engine_results: str) -> str:
        parts = [
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
            "## AGENT_3_OUTPUT_A\n\n" + self._state.agent3_output_a,
            "## AGENT_3_OUTPUT_B\n\n" + self._state.agent3_output_b,
            "## KNOWLEDGE_FILE\n\n" + self._knowledge_file_text(),
            "## STRESS_TEST_LIBRARY\n\n" + stress_tests,
            "## RULE_ENGINE_RESULTS\n\n" + engine_results,
        ]
        return "\n\n---\n\n".join(parts)

    def _engine_ground_truth(self, stress_tests: str) -> str:
        """Score every stress case through the deterministic RuleEngine.

        The validator compares the system prompt's scoring logic against these
        authoritative results instead of computing scores itself — LLMs are
        unreliable at the arithmetic the machine block already fixes.
        """
        try:
            spec = yaml.safe_load(stress_tests)
        except yaml.YAMLError:
            spec = None

        if not isinstance(spec, dict) or not isinstance(spec.get("cases"), list):
            return (
                "Rule engine ground truth unavailable — no parseable stress-test cases "
                "were supplied. Trace the system prompt's scoring logic manually for the "
                "stress-test dimension."
            )

        engine = RuleEngine(self._kf_path)
        lines = [
            "Authoritative, deterministic results computed by the RadRules rule engine "
            "directly from the machine block. Treat these as ground truth for the "
            "stress-test and clinical-accuracy dimensions: verify that the system prompt's "
            "scoring instructions reproduce these values. Do NOT recompute scores yourself.",
            "",
            "| Case | Points | Category | FNA | Special Rules | Flags |",
            "|------|--------|----------|-----|---------------|-------|",
        ]
        for case in spec["cases"]:
            cid = case.get("id", "?")
            try:
                r = engine.classify(
                    case.get("features", {}),
                    nodule_size_mm=case.get("nodule_size_mm"),
                    ambiguous_features=case.get("ambiguous_features"),
                )
            except Exception as exc:  # engine should degrade gracefully, but never crash the gate
                lines.append(f"| {cid} | ERROR | — | — | — | {exc} |")
                continue
            fna = "—" if r.fna_recommended is None else str(r.fna_recommended)
            rules = "; ".join(r.special_rules_applied) or "—"
            flags = "; ".join(r.flags) or "—"
            lines.append(
                f"| {cid} | {r.total_points} | {r.category} | {fna} | {rules} | {flags} |"
            )
        return "\n".join(lines)

    @staticmethod
    def _split_agent3_output(raw: str) -> tuple[str, str]:
        """
        Agent 3 produces two labeled artifacts. Try to split on the
        artifact separator lines; fall back to splitting on 'ARTIFACT B'.
        """
        patterns = [
            re.compile(r"(.*?)(?=---\s*\nARTIFACT B\b|##\s*ARTIFACT B\b)", re.DOTALL | re.IGNORECASE),
            re.compile(r"(.*?)(?=\n#+\s*FEW[- ]SHOT)", re.DOTALL | re.IGNORECASE),
        ]
        for pat in patterns:
            m = pat.match(raw)
            if m and len(m.group(1).strip()) > 100:
                artifact_a = m.group(1).strip()
                artifact_b = raw[m.end():].strip()
                return artifact_a, artifact_b

        # Fallback: use full output as A, empty B
        return raw, ""

    def _load_stress_tests(self) -> str:
        """Load the stress test YAML if available, otherwise return a note."""
        if self._stress_test_path and self._stress_test_path.exists():
            return self._stress_test_path.read_text(encoding="utf-8")

        # Auto-discover by slug
        slug = self._state.slug
        default_path = Path(__file__).parent.parent / "tests" / "cases" / f"{slug}_cases.yaml"
        if default_path.exists():
            return default_path.read_text(encoding="utf-8")

        return (
            "No pre-existing stress test file found for this system. "
            "Use the SEED_TEST_CASES section from AGENT_1_OUTPUT as the stress test library."
        )

    # ------------------------------------------------------------------
    # Agent 5 — Formatter
    # ------------------------------------------------------------------

    def _run_agent5(self):
        print("\nAgent 5 — Formatter")
        self._runner5 = AgentRunner(self._client, "formatter", self._dry_run)

        user_msg = "\n\n---\n\n".join([
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
            "## AGENT_3_OUTPUT_A\n\n" + self._state.agent3_output_a,
            "## AGENT_3_OUTPUT_B\n\n" + self._state.agent3_output_b,
            "## AGENT_4_OUTPUT\n\n" + self._state.agent4_output,
        ])

        t0 = time.time()
        self._state.agent5_output = self._runner5.run(user_msg, "Agent 5")
        self._state.agent_timings["agent5"] = time.time() - t0

    # ------------------------------------------------------------------
    # Output saving
    # ------------------------------------------------------------------

    def _save_escalation_report(self):
        """Write the escalation report and debug intermediates to disk."""
        self._output_dir.mkdir(parents=True, exist_ok=True)
        report_path = self._output_dir / "ESCALATION_REPORT.md"
        report_path.write_text(self._state.agent4_output, encoding="utf-8")

        debug_dir = self._output_dir / "_debug"
        debug_dir.mkdir(exist_ok=True)
        for name, text in [
            ("agent1_output.md", self._state.agent1_output),
            ("agent2_output.md", self._state.agent2_output),
            ("agent3_output_a.md", self._state.agent3_output_a),
            ("agent3_output_b.md", self._state.agent3_output_b),
            ("agent4_escalation_report.md", self._state.agent4_output),
        ]:
            (debug_dir / name).write_text(text, encoding="utf-8")

    def _save_outputs(self):
        """Parse Agent 5's delimited artifacts and write to disk."""
        print(f"\nSaving artifacts to {self._output_dir}/")
        self._output_dir.mkdir(parents=True, exist_ok=True)

        artifacts = _extract_artifacts(self._state.agent5_output)

        if not artifacts:
            # Agent 5 output didn't match expected delimiters — save raw
            path = self._output_dir / "agent5_raw_output.md"
            path.write_text(self._state.agent5_output, encoding="utf-8")
            print(f"  WARNING: could not parse artifacts; saved raw output → {path.name}")
            return

        for filename, content in artifacts.items():
            path = self._output_dir / filename
            path.write_text(content, encoding="utf-8")
            self._state.output_paths[filename] = path
            print(f"  Saved: {filename}")

        # Always save intermediate outputs for debugging
        debug_dir = self._output_dir / "_debug"
        debug_dir.mkdir(exist_ok=True)
        for name, text in [
            ("agent1_output.md", self._state.agent1_output),
            ("agent2_output.md", self._state.agent2_output),
            ("agent3_output_a.md", self._state.agent3_output_a),
            ("agent3_output_b.md", self._state.agent3_output_b),
            ("agent4_validation_report.md", self._state.agent4_output),
        ]:
            (debug_dir / name).write_text(text, encoding="utf-8")

        print(f"  Debug outputs → {debug_dir.name}/")

    def _report_token_usage(self) -> str:
        """Build, print, and return the token usage report text."""
        runners = [
            ("Agent 1 (Intake)    ", getattr(self, "_runner1", None)),
            ("Agent 2 (Schema)    ", getattr(self, "_runner2", None)),
            ("Agent 3 (Prompt Eng)", getattr(self, "_runner3", None)),
            ("Agent 4 (Validator) ", getattr(self, "_runner4", None)),
            ("Agent 5 (Formatter) ", getattr(self, "_runner5", None)),
        ]

        lines: list[str] = ["", "Token Usage", "-" * 54]
        total_in = total_out = 0

        for label, runner in runners:
            if runner is None:
                continue
            u = runner.usage_summary()
            tin, tout = u["total_input"], u["total_output"]
            total_in += tin
            total_out += tout
            cycles = len(u["calls"])
            cycle_note = f"  [{cycles} calls]" if cycles > 1 else ""
            if tin == 0 and tout == 0:
                lines.append(f"  {label}:  (dry run){cycle_note}")
            else:
                lines.append(f"  {label}:  {tin:>8,} in / {tout:>7,} out{cycle_note}")

        lines.append("-" * 54)
        if total_in == 0 and total_out == 0:
            lines.append("  Total:                (dry run — no API calls)")
        else:
            cost_in  = total_in  / 1_000_000 * _INPUT_COST_PER_MTOK
            cost_out = total_out / 1_000_000 * _OUTPUT_COST_PER_MTOK
            cost_total = cost_in + cost_out
            lines.append(f"  Total:               {total_in:>8,} in / {total_out:>7,} out")
            lines.append(f"  Est. cost:           ${cost_in:.4f} in + ${cost_out:.4f} out = ${cost_total:.4f}")

        report = "\n".join(lines)
        print(report)
        return report
