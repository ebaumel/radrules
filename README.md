# RadRules

**RadRules** is an open-source framework that converts published radiology classification systems (e.g., ACR TI-RADS, BI-RADS, LI-RADS) into structured, AI-native knowledge files — then uses a multi-agent pipeline to compile them into production-ready system prompts for use in clinical AI applications.

## What it does

Radiology classification systems exist as journal articles and PDF white papers. RadRules gives them a second life as machine-readable, LLM-consumable artifacts:

1. **Knowledge files** (`knowledge/`) — structured Markdown + YAML representing each classification system. Human-readable and machine-parseable simultaneously.
2. **Rule engine** (`engine/`) — deterministic scorer that applies classification logic from the knowledge file without an LLM.
3. **Prompt compiler** (`compiler/`) — converts a knowledge file into a structured LLM system prompt.
4. **Agent pipeline** (`pipeline/`) — five-agent workflow (intake → schema → prompt → validation → formatter) that produces a verified, deployment-ready system prompt.

The output is a system prompt you can drop into any LLM API call to give a model accurate, auditable knowledge of a specific radiology classification system.

### Example output: ACR TI-RADS system prompt

```
pipeline/output/acr_tirads/SYSTEM_PROMPT.md
```

---

## Project structure

```
knowledge/          # Classification system knowledge files (one per system)
  thyroid/
    acr_tirads.md
  breast/           # Placeholder — contributions welcome
engine/             # Deterministic rule engine (no LLM required)
compiler/           # Prompt compiler (knowledge file → system prompt)
pipeline/           # 5-agent orchestration workflow
  agents/           # Per-agent prompt specs
  output/           # Generated system prompts
docs/
  guideline_format.md   # Knowledge file authoring specification
examples/           # Runnable usage examples
tests/              # Test cases and test runner
```

---

## Quickstart

**Requirements:** Python 3.11+, an Anthropic API key (for the agent pipeline only)

```bash
git clone https://github.com/ebaumel/radrules.git
cd radrules
pip install -r requirements.txt
```

**Run the rule engine on a sample case:**
```bash
python examples/classify_nodule.py
```

**Generate a system prompt from a knowledge file:**
```bash
python examples/generate_prompt.py
```

**Run the full 5-agent pipeline:**
```bash
python pipeline/run_pipeline.py
```

**Run the test suite:**
```bash
python tests/run_tests.py
```

---

## Knowledge file format

Each classification system is encoded as a structured Markdown file with embedded YAML. The format is defined in [`docs/guideline_format.md`](docs/guideline_format.md) and includes:

- YAML front matter (system metadata, source provenance, confidence level)
- Human-readable feature categories, scoring algorithm, and management tables
- Machine-readable YAML block consumed by the rule engine
- Scored examples, edge cases, and AI usage guidance

---

## Contributing

Contributions from radiologists, informaticists, and developers are welcome and needed.

### What we need most

| Contribution type | Who | How |
|---|---|---|
| New knowledge files | Radiologists, radiology informaticists | See authoring guide below |
| Rule engine improvements | Developers | Issues + PRs |
| New classification systems | Anyone | Open an issue to propose |
| Test cases | Radiologists | Add YAML cases to `tests/cases/` |
| Pipeline agent tuning | AI/ML engineers | Improve agent specs in `pipeline/agents/` |

### Adding a new classification system

1. Read [`docs/guideline_format.md`](docs/guideline_format.md) — the complete knowledge file specification.
2. Create `knowledge/{organ}/{system_slug}.md` following the spec.
3. Validate your file against the checklist at the bottom of the spec.
4. Add test cases to `tests/cases/{system_slug}_cases.yaml`.
5. Open a pull request with the new knowledge file and test cases.

**Systems prioritized for contribution:**
- [ ] ACR BI-RADS (breast)
- [ ] ACR LI-RADS (liver)
- [ ] Lung-RADS (lung)
- [ ] PI-RADS (prostate)
- [ ] O-RADS (ovarian)
- [ ] ACR TI-RADS updates (2024+)

### For radiologists without coding experience

You don't need to write code to contribute. If you know a classification system well, you can:

- Author or review a knowledge file (it's structured Markdown, not code)
- Contribute scored test cases (YAML structured like a case report)
- Open an issue flagging an error in an existing knowledge file
- Review generated system prompts for clinical accuracy

Open an issue tagged `clinical-review` and describe what you want to contribute.

### Pull request guidelines

- Knowledge file PRs must pass the validation checklist in `docs/guideline_format.md`.
- Include at least 3 verified test cases with your knowledge file.
- Source provenance is required: every scoring rule must cite a published guideline.
- PRs that modify the rule engine or compiler must not break existing test cases.

---

## Design principles

- **Determinism first** — the rule engine produces the same output every time for the same input; no LLM randomness in classification logic.
- **Source provenance** — every rule traces to a published, peer-reviewed guideline.
- **Dual representation** — knowledge files are simultaneously human-readable and machine-parseable.
- **Decision support, not diagnosis** — all outputs are for qualified clinician review. Nothing in this project replaces physician judgment.

---

## License

MIT License. See [LICENSE](LICENSE).

---

## Author

[Eric M. Baumel, MD](https://github.com/ebaumel) — Diagnostic Radiologist & Software Developer  
Founder, [Softcode Systems](https://softcode.com) | [Coding4Docs](https://youtube.com/@coding4docs)
