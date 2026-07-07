---
title: RadRules Knowledge File Format Specification
type: specification
version: 1.0
created: 2026-03-29
intended_use:
  - knowledge file authoring
  - agent grounding
  - rule engine parsing
---

## Purpose

This document defines the **RadRules Knowledge File Format** — the Machine-Reasoning Format (MRF)
used to represent radiology classification systems as structured, AI-native Markdown files.

Every knowledge file in `knowledge/` must conform to this specification. Files written to this
standard can be consumed by the RadRules rule engine (deterministic scoring), the prompt compiler
(LLM system prompt generation), and AI agents (RAG retrieval and reasoning).

---

## Design Principles

1. **Dual Representation** — Each file contains both a human-readable explanation and a
   machine-parseable YAML block. Humans read the prose; agents parse the YAML.

2. **Source Provenance** — Every scoring rule is traceable to a specific published guideline.
   Version and year are required fields.

3. **Explicit over Implicit** — All special rules, exclusions, and overrides are stated explicitly
   in a dedicated section. Nothing is assumed.

4. **AI Usage Guidance** — Each file ends with a directive section telling LLMs exactly how to
   use and not use the knowledge within.

---

## File Location Convention

```
knowledge/
  {organ}/
    {system_slug}.md       # e.g. knowledge/thyroid/acr_tirads.md
```

---

## Required YAML Front Matter

```yaml
---
system:         # Full system name (e.g. "ACR TI-RADS")
slug:           # URL-safe identifier (e.g. "acr_tirads")
organ:          # Anatomy (e.g. "thyroid")
modality:       # Imaging modality (e.g. "ultrasound")
type:           # "classification" | "reporting" | "staging"
scoring_method: # "point_sum" | "highest_suspicion_wins" | "matrix_lookup"
version:        # Guideline version or year (e.g. 2017)
source_documents:
  - title:
    authors:
    year:
    journal:
    purpose:    # "lexicon_definition" | "scoring_and_management" | "both"
author:         # Knowledge file author
created:
updated:
tags:           []
intended_use:   []
confidence:     # "high" | "moderate" | "low"
---
```

---

## Required Document Sections

Sections must appear in this order. All sections are required unless marked optional.

### 1. Purpose

One paragraph stating what this classification system does and what the knowledge file is for.

```markdown
## Purpose

This document defines the [SYSTEM NAME] in a structured format suitable for:
- AI clinical reasoning and decision support
- Deterministic rule engine execution
- LLM system prompt generation
- Educational reference
```

### 2. Clinical Context

Background on when and why this system is used clinically.

### 3. Feature Categories

One subsection per scoring category. Each subsection must include:
- **Definition** — plain-language description of the feature
- **Options table** — all valid values with point assignments
- **Notes** — any important clinical distinctions, interobserver issues, or definitions

```markdown
### [Category Name]

**Definition:** [One sentence clinical definition]

| Option | Points |
|--------|--------|
| ...    | N      |

**Notes:** [Optional clarifications]
```

### 4. Scoring Algorithm

Step-by-step instructions for computing the total score. Must be numbered.
Include the cystic/spongiform exception and any override rules.

### 5. Classification Categories

Table mapping total point ranges to risk categories.

```markdown
| Category | Points  | Risk Level            | Malignancy Risk |
|----------|---------|-----------------------|-----------------|
| TR1      | 0       | Benign                | < 1%            |
...
```

### 6. Management Recommendations

FNA and follow-up thresholds per category.

```markdown
| Category | FNA Threshold | Follow-up Threshold |
|----------|---------------|---------------------|
...
```

### 7. Special Rules

Explicit listing of all overrides, exclusions, and edge-case logic. Each rule must be numbered
and stated in IF/THEN form.

```markdown
## Special Rules

1. **Spongiform Override** — IF composition is spongiform, THEN assign TR1 regardless of
   other features. Do not score remaining categories.

2. **Echogenic Foci Multi-Select** — Echogenic foci is the only multi-select category.
   IF multiple foci types are present, THEN sum the points of each type present.
   Do not select only the highest-scoring type.
```

### 8. Machine-Readable Block

A YAML code block parseable by the rule engine. Must be kept in sync with the tables above.
This block is the authoritative source for programmatic execution.

````markdown
```yaml
# radrules:machine_block
system: acr_tirads
scoring_method: point_sum
features:
  composition:
    type: single_select
    options:
      cystic_or_almost_cystic: 0
      spongiform: 0
      mixed_cystic_and_solid: 1
      solid_or_almost_solid: 2
    special_rule: "if spongiform, override total to TR1"
  echogenic_foci:
    type: multi_select   # SUM all present types
    options:
      none_or_comet_tail: 0
      macrocalcifications: 1
      peripheral_calcifications: 2
      punctate_echogenic_foci: 3
categories:
  TR1: {min: 0, max: 0}
  TR2: {min: 2, max: 2}
  TR3: {min: 3, max: 3}
  TR4: {min: 4, max: 6}
  TR5: {min: 7, max: null}
management:
  TR1: {fna_mm: null, followup_mm: null}
  TR2: {fna_mm: null, followup_mm: null}
  TR3: {fna_mm: 25, followup_mm: 15}
  TR4: {fna_mm: 15, followup_mm: 10}
  TR5: {fna_mm: 10, followup_mm: 5}
special_rules:
  spongiform_override:
    trigger: "composition == spongiform"
    action: "assign TR1; skip remaining scoring"
    phase: override      # pre-scoring short-circuit (skip remaining features)
  score_gap:
    trigger: "total_points == 1"
    action: "classify as TR2"
    phase: post_sum      # adjust the total after summation, before category mapping
  ambiguity_default:
    trigger: "feature_value is ambiguous"
    action: "select higher point option; flag uncertainty"
    phase: scoring       # policy applied while scoring individual features
```
````

Each rule's `phase` tells the prompt compiler where to place its step in the generated
scoring algorithm. This keeps the compiler system-agnostic — it never hardcodes rule
names or triggers. Valid values: `override`, `post_sum` (default), `scoring`.

### 9. Examples (minimum 3)

Each example must include: clinical description, per-feature scoring walkthrough,
total points, classification, and management recommendation.

```markdown
## Examples

### Example 1: [Descriptive Title]

**Clinical description:** [Prose description of the nodule]

**Scoring:**
| Feature          | Value             | Points |
|------------------|-------------------|--------|
| Composition      | Solid             | 2      |
...
| **Total**        |                   | **N**  |

**Classification:** TRN — [Risk level]
**Recommendation:** [FNA/Follow-up/No action] [with size qualifier if applicable]
**Teaching point:** [What makes this case instructive]
```

### 10. Edge Cases

Explicit handling of ambiguous or boundary scenarios. Reference Special Rules by number.

### 11. Ambiguity Handling

One dedicated entry:

> **Default rule:** When a feature is ambiguous or the examiner is uncertain between two
> options, select the option with the higher point value (conservative approach).
> Flag the uncertainty in the output.

### 12. References

Numbered citation list in standard journal format.

### 13. AI Usage Guidance

Mandatory final section to reduce hallucinations.

```markdown
## AI Usage Guidance

This document is intended as a reference knowledge source for AI reasoning.

- DO apply the scoring algorithm exactly as specified in the Feature Categories and
  Scoring Algorithm sections above.
- DO use the Machine-Readable Block as the authoritative source for point values.
- DO enumerate all echogenic foci types separately (multi-select).
- DO NOT infer recommendations beyond the management thresholds specified.
- DO NOT apply this system to non-thyroid nodules.
- DO NOT replace physician judgment. All outputs are decision-support only.
- CITE the source documents listed in the front matter when referencing this system.
```

---

## Versioning

When a guideline is updated (e.g. ACR releases a new TI-RADS version):
1. Update `version` and `updated` in front matter
2. Add the new source document to `source_documents`
3. Add a `## Changelog` section at the bottom of the file noting what changed

---

## Validation Checklist

Before adding a knowledge file to the repository:

- [ ] All required YAML front matter fields populated
- [ ] All required sections present and in order
- [ ] Machine-Readable Block validated against tables (values match exactly)
- [ ] Minimum 3 examples present; each verified against a known clinical standard
- [ ] Special rules enumerated explicitly in IF/THEN form
- [ ] At least one edge case example covering an exclusion or override rule
- [ ] AI Usage Guidance section present
- [ ] References include at least the primary source document
