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

# ---------------------------------------------------------------------------
# Agent configuration (mirrors agent md front matter)
# ---------------------------------------------------------------------------

AGENTS_DIR = Path(__file__).parent / "agents"

AGENT_CONFIG = {
    "intake": {
        "md_file": "01_intake_agent.md",
        "temperature": 0.2,
        "model": "claude-opus-4-6",
        "max_tokens": 8192,
    },
    "schema": {
        "md_file": "02_schema_agent.md",
        "temperature": 0.0,
        "model": "claude-opus-4-6",
        "max_tokens": 8192,
    },
    "prompt_engineer": {
        "md_file": "03_prompt_agent.md",
        "temperature": 0.3,
        "model": "claude-opus-4-6",
        "max_tokens": 8192,
    },
    "validator": {
        "md_file": "04_validation_agent.md",
        "temperature": 0.0,  # deterministic judge
        "model": "claude-opus-4-6",
        "max_tokens": 8192,
    },
    "formatter": {
        "md_file": "05_formatter_agent.md",
        "temperature": 0.2,
        "model": "claude-opus-4-6",
        "max_tokens": 16384,
    },
}

MAX_FEEDBACK_CYCLES = 3

# Approval statuses that allow the pipeline to proceed
APPROVED_STATUSES = {"APPROVED", "APPROVED_WITH_REVISIONS"}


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

    def __init__(self, client: anthropic.Anthropic, agent_key: str):
        self._client = client
        self._key = agent_key
        cfg = AGENT_CONFIG[agent_key]
        self._system_prompt = _load_system_prompt(agent_key)
        self._temperature = cfg["temperature"]
        self._model = cfg["model"]
        self._max_tokens = cfg["max_tokens"]

    def run(self, user_content: str, label: str = "") -> str:
        """Call the API and return the text response."""
        tag = label or self._key
        print(f"  [{tag}] calling {self._model} (temp={self._temperature}) ...", end=" ", flush=True)
        t0 = time.time()

        response = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
            system=self._system_prompt,
            messages=[{"role": "user", "content": user_content}],
        )

        elapsed = time.time() - t0
        text = response.content[0].text
        tokens_in = response.usage.input_tokens
        tokens_out = response.usage.output_tokens
        print(f"done ({elapsed:.1f}s, {tokens_in}→{tokens_out} tokens)")
        return text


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
    ):
        self._kf_path = Path(knowledge_file)
        if not self._kf_path.exists():
            raise FileNotFoundError(f"Knowledge file not found: {self._kf_path}")

        self._stress_test_path = Path(stress_test_file) if stress_test_file else None

        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
        self._knowledge_text: str | None = None  # cached on first read

        # Derive slug from filename
        slug = self._kf_path.stem  # e.g. acr_tirads
        self._output_dir = Path(output_dir) if output_dir else (
            Path(__file__).parent / "output" / slug
        )

        self._state = PipelineState(knowledge_file=self._kf_path, slug=slug)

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
        self._run_agent5()
        self._save_outputs()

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
        runner = AgentRunner(self._client, "intake")

        knowledge_text = self._knowledge_file_text()
        user_msg = f"## KNOWLEDGE_FILE\n\n{knowledge_text}"

        t0 = time.time()
        self._state.agent1_output = runner.run(user_msg, "Agent 1")
        self._state.agent_timings["agent1"] = time.time() - t0

    # ------------------------------------------------------------------
    # Agent 2 — Schema Architect
    # ------------------------------------------------------------------

    def _run_agent2(self):
        print("\nAgent 2 — Schema Architect")
        runner = AgentRunner(self._client, "schema")

        user_msg = (
            "## AGENT_1_OUTPUT\n\n"
            + self._state.agent1_output
        )

        t0 = time.time()
        self._state.agent2_output = runner.run(user_msg, "Agent 2")
        self._state.agent_timings["agent2"] = time.time() - t0

    # ------------------------------------------------------------------
    # Agent 3 ↔ Agent 4 — Prompt Engineer + Validator feedback loop
    # ------------------------------------------------------------------

    def _run_agent3_4_loop(self):
        print("\nAgent 3/4 — Prompt Engineer ↔ Validator (max 3 cycles)")

        runner3 = AgentRunner(self._client, "prompt_engineer")
        runner4 = AgentRunner(self._client, "validator")

        stress_tests = self._load_stress_tests()

        feedback: Optional[str] = None

        for cycle in range(1, MAX_FEEDBACK_CYCLES + 1):
            self._state.feedback_cycles = cycle

            # --- Agent 3 ---
            user_msg3 = self._build_agent3_input(feedback)
            label3 = f"Agent 3 (cycle {cycle})"
            t0 = time.time()
            agent3_raw = runner3.run(user_msg3, label3)
            self._state.agent_timings[f"agent3_cycle{cycle}"] = time.time() - t0

            # Split Agent 3 output into Artifact A and Artifact B
            self._state.agent3_output_a, self._state.agent3_output_b = (
                self._split_agent3_output(agent3_raw)
            )

            # --- Agent 4 ---
            user_msg4 = self._build_agent4_input(stress_tests)
            label4 = f"Agent 4 (cycle {cycle})"
            t0 = time.time()
            self._state.agent4_output = runner4.run(user_msg4, label4)
            self._state.agent_timings[f"agent4_cycle{cycle}"] = time.time() - t0

            status, score = _parse_approval(self._state.agent4_output)
            self._state.approval_status = status
            self._state.validation_score = score

            print(f"    → {status} (score {score:.1f})")

            if status in APPROVED_STATUSES:
                break

            if cycle == MAX_FEEDBACK_CYCLES:
                print(f"    ⚠ Max cycles ({MAX_FEEDBACK_CYCLES}) reached — surfacing to human reviewer")
                break

            # REJECTED — send correction directives back to Agent 3
            feedback = self._state.agent4_output
            print(f"    → REJECTED — sending correction directives to Agent 3 (cycle {cycle + 1})")

    def _build_agent3_input(self, feedback: Optional[str]) -> str:
        parts = [
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
        ]
        if feedback:
            parts.append("## FEEDBACK\n\n" + feedback)
        return "\n\n---\n\n".join(parts)

    def _build_agent4_input(self, stress_tests: str) -> str:
        parts = [
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
            "## AGENT_3_OUTPUT_A\n\n" + self._state.agent3_output_a,
            "## AGENT_3_OUTPUT_B\n\n" + self._state.agent3_output_b,
            "## KNOWLEDGE_FILE\n\n" + self._knowledge_file_text(),
            "## STRESS_TEST_LIBRARY\n\n" + stress_tests,
        ]
        return "\n\n---\n\n".join(parts)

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
            "No stress test library found for this system. "
            "Derive test cases from the knowledge file and validate against them."
        )

    # ------------------------------------------------------------------
    # Agent 5 — Formatter
    # ------------------------------------------------------------------

    def _run_agent5(self):
        print("\nAgent 5 — Formatter")
        runner = AgentRunner(self._client, "formatter")

        user_msg = "\n\n---\n\n".join([
            "## AGENT_1_OUTPUT\n\n" + self._state.agent1_output,
            "## AGENT_2_OUTPUT\n\n" + self._state.agent2_output,
            "## AGENT_3_OUTPUT_A\n\n" + self._state.agent3_output_a,
            "## AGENT_3_OUTPUT_B\n\n" + self._state.agent3_output_b,
            "## AGENT_4_OUTPUT\n\n" + self._state.agent4_output,
        ])

        t0 = time.time()
        self._state.agent5_output = runner.run(user_msg, "Agent 5")
        self._state.agent_timings["agent5"] = time.time() - t0

    # ------------------------------------------------------------------
    # Output saving
    # ------------------------------------------------------------------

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
