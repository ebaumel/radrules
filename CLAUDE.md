# RadRules Project

## Overview
RadRules is an open-source framework that converts published radiology classification
systems (e.g. ACR TI-RADS, BI-RADS, LI-RADS) into structured, AI-native knowledge
files, then uses a 5-agent pipeline to compile them into production-ready LLM system
prompts.

## Current Phase
**Phase 2 — Core engine complete, pipeline wired, second flaw-fix pass done.**
The rule engine, prompt compiler, and 5-agent orchestrator are all functional.
Second audit-fix pass resolved 4 issues: valid model ID (claude-opus-4-8),
APPROVED_WITH_REVISIONS now applies revisions before shipping, the validator
scores stress cases through the deterministic RuleEngine instead of by hand, and
the prompt compiler is now system-agnostic (special-rule steps driven by a `phase`
field in the machine block). Remaining known items tracked in DECISIONS.md / audit:
engine↔pipeline redundancy, _map_to_category TR5 fallback, regex-fragile approval
parsing, deterministic prose↔machine-block cross-check, management-table schema coupling.

## Immediate Next Step
Obtain an Anthropic API key and run the pipeline for real against
`knowledge/thyroid/acr_tirads.md` to validate end-to-end agent output quality.
The APPROVED_WITH_REVISIONS revision loop and RULE_ENGINE_RESULTS validation path
can only be exercised against the live API — dry-run stubs a clean APPROVED.

## Project Structure
```
knowledge/          # Classification system knowledge files (MRF format)
  thyroid/
    acr_tirads.md   # ACR TI-RADS 2017 — complete, validated
  breast/           # Placeholder — contributions welcome
engine/
  rule_engine.py    # Deterministic scorer (no LLM)
compiler/
  prompt_compiler.py  # Programmatic knowledge file → system prompt
pipeline/
  orchestrator.py   # 5-agent pipeline orchestrator
  run_pipeline.py   # CLI entry point (supports --dry-run)
  agents/           # Per-agent system prompt specs (01–05)
  output/           # Generated artifacts
docs/
  guideline_format.md  # MRF knowledge file authoring spec
tests/
  run_tests.py      # Test runner (validates points, category, breakdown, flags)
  cases/
    tirads_cases.yaml  # 12 stress-test cases for ACR TI-RADS
examples/
  classify_nodule.py
  generate_prompt.py
```

## Architecture — Three Layers
1. **Rule Engine** — deterministic, no LLM, parses machine block YAML
2. **Prompt Compiler** — programmatic, converts knowledge file to system prompt
3. **Agent Pipeline** — 5-agent LLM workflow (intake → schema → prompt → validate → format)

## Running the Project
```bash
# Test suite (no API key needed)
python tests/run_tests.py

# Dry-run the full pipeline (no API key needed)
python pipeline/run_pipeline.py --input knowledge/thyroid/acr_tirads.md --dry-run

# Full pipeline (requires ANTHROPIC_API_KEY)
python pipeline/run_pipeline.py \
  --input knowledge/thyroid/acr_tirads.md \
  --stress-tests tests/cases/tirads_cases.yaml
```

## AI Chat Sources
- `chats/chatgpt-radrules.md` — ChatGPT conversation history
- `chats/claude-radrules.md` — Claude conversation history
- `chats/gemini-radrules.md` — Gemini conversation history
