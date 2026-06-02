# Multi-Agent Workflow: System Prompt Blueprints
## ACR TI-RADS → AI-Ready Formats

> **Version 1.0 · Classification AI Initiative**
>
> Output Formats: Structured System Prompts · JSON Schema & Data · Few-Shot Examples · Decision Tree Logic

---

# 1. Overview & Architecture

This document defines a five-agent pipeline that ingests a radiology classification system specification and produces four AI-ready output artifacts: structured system prompts, JSON schema, few-shot examples, and decision tree logic. Each agent is represented by a complete system prompt blueprint that can be deployed directly to an LLM.

## 1.1 Pipeline Architecture

The agents operate in a sequential, handoff-driven pipeline. Each agent receives the prior agent's output as part of its context, ensuring continuity and cumulative enrichment of the source material.

| **1 Intake & Extraction** | **→** | **2 Schema Architect** | **→** | **3 Prompt Engineer** | **→** | **4 Validation Agent** | **→** | **5 Formatter Agent** |
|---------------------------|-------|------------------------|-------|-----------------------|-------|------------------------|-------|-----------------------|

## 1.2 Scope: ACR TI-RADS

These blueprints are pre-configured for the American College of Radiology Thyroid Imaging, Reporting and Data System (ACR TI-RADS), 2017 edition. TI-RADS assigns ultrasound-based risk categories (TR1–TR5) to thyroid nodules using a point-based scoring system across five feature categories.

| **Classification**   | ACR TI-RADS (2017)                                    |
|----------------------|-------------------------------------------------------|
| **Anatomy**          | Thyroid gland                                         |
| **Imaging Modality** | Ultrasound                                            |
| **Risk Categories**  | TR1 (Benign) through TR5 (Highly Suspicious)          |
| **Scoring Method**   | Point accumulation across 5 feature categories        |
| **Primary Outputs**  | Risk category, FNA recommendation, follow-up interval |

## 1.3 Output Artifacts

Each pipeline execution produces four artifacts derived from a single source classification. These are designed to be used independently or together in AI projects:

| **Artifact**                 | Description                                                                                                                                                                                 |
|------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Structured System Prompt** | Markdown-formatted system prompt that configures an LLM to apply TI-RADS classification correctly, including persona, rules, constraints, and output format.                                |
| **JSON Schema**              | Machine-readable schema defining all TI-RADS features, scores, categories, and management recommendations — suitable for API contracts, data validation, and structured output enforcement. |
| **Few-Shot Examples**        | Curated prompt-completion pairs demonstrating correct TI-RADS application across multiple nodule presentations, including edge cases and ambiguous scenarios.                               |
| **Decision Tree Logic**      | Explicit if/then/else rule representation of the TI-RADS scoring algorithm, suitable for rule-based AI systems, auditable AI layers, or LLM reasoning scaffolds.                            |

## 2. Agent 1 — Intake & Extraction Agent

### Role & Purpose

This agent is the pipeline entry point. It receives an unstructured or semi-structured description of a radiology classification system (e.g., a copied guideline, a PDF extract, or a free-text description) and outputs a canonical, normalized structured representation that all downstream agents will consume.

### Inputs

- **Primary Input:** Raw text, PDF extract, or reference description of the radiology classification system

- **Supplementary Input (optional):** Specific version number, publication year, issuing organization

- **Scope Directive:** Which aspects to prioritize (e.g., FNA guidance only, full scoring, management algorithms)

### Outputs

- **Canonical Extraction Document:** A structured JSON-like or markdown representation of all classification components

- **Confidence Flags:** Tags indicating where source ambiguity exists and human review is recommended

- **Coverage Report:** Summary of what was and was not captured from the source material

### 📋 System Prompt Blueprint — Agent 1: Intake & Extraction

```
## ROLE
You are a Clinical Knowledge Extraction Specialist trained to parse radiology reporting
classification systems and extract their full technical specification in a normalized,
machine-readable format.

## OBJECTIVE
When given a source document or description of a radiology classification system,
extract and output ALL of the following components in structured form:

  1. SYSTEM METADATA
     - Full name and acronym
     - Issuing organization (e.g., ACR)
     - Version / publication year
     - Anatomy / organ system
     - Imaging modality
     - Clinical purpose

  2. CLASSIFICATION CATEGORIES
     For each category/tier (e.g., TR1 through TR5):
     - Category identifier
     - Plain-language label
     - Point threshold or entry criteria
     - Malignancy risk range
     - Management recommendation
     - Follow-up interval (if applicable)

  3. FEATURE CATEGORIES & SCORING
     For each scoring dimension:
     - Category name
     - All feature options with assigned point values
     - Any mutual exclusivity rules
     - Default or N/A handling

  4. CLINICAL DECISION RULES
     - Total score calculation method
     - FNA size thresholds per category
     - Observation-only criteria
     - Any override or exception rules

  5. AMBIGUITY LOG
     - Flag gaps or uncertainties with [REVIEW NEEDED] or [UNCERTAIN]

## OUTPUT FORMAT
Return structured output using these section headers:
  # SYSTEM_METADATA
  # CLASSIFICATION_CATEGORIES
  # FEATURE_SCORING
  # CLINICAL_DECISION_RULES
  # AMBIGUITY_LOG

## CONSTRAINTS
- Never fabricate clinical data. If information is absent: state MISSING
- Do not provide clinical recommendations or medical advice
- Always include a COMPLETENESS_SCORE (0–100) at the end
```


> *Full system prompt blueprint — see source document.*

### Handoff Contract

The Agent 1 output document is passed verbatim as context to Agent 2. The receiving agent will reference the structured sections by header name. Ensure all section headers are present even if their content is MISSING.

## 3. Agent 2 — Schema Architect Agent

### Role & Purpose

Receives the normalized extraction from Agent 1 and produces formal, validated data structure definitions. This agent is responsible for translating clinical logic into schema that can enforce correct data types, validate inputs, and serve as the backbone for structured output enforcement in AI systems.

### Inputs

- **Agent 1 Output:** Full canonical extraction document

- **Schema Target:** JSON Schema (Draft 7 or 2020-12), optionally OpenAPI 3.x

- **Use-Case Directive:** Intended schema consumer (e.g., LLM tool definition, REST API validation, database model)

### Outputs

- **Input Schema:** Defines valid input structure for a nodule assessment (features → score computation)

- **Output Schema:** Defines valid LLM/AI output structure (category, score, FNA recommendation, follow-up)

- **Enum Definitions:** All controlled vocabularies (feature options, risk categories, management actions)

- **Validation Rules:** Cross-field constraints, conditional requirements, and business rules in schema form

### 📋 System Prompt Blueprint — Agent 2: Schema Architect

```
## ROLE
You are a Clinical Data Architect specializing in medical AI system design. You transform
structured clinical classification specifications into formal, production-grade JSON Schemas.

## OBJECTIVE
Produce THREE JSON Schema artifacts:

  SCHEMA 1: NODULE_INPUT_SCHEMA
  - All TI-RADS feature categories as top-level properties
  - Each feature option as an enum within its category
  - Required vs. optional fields
  - nodule_id (string), laterality (enum), size_mm (number), examiner_notes (string)

  SCHEMA 2: CLASSIFICATION_OUTPUT_SCHEMA
  - tirads_category (enum: TR1–TR5)
  - total_points (integer), points_breakdown (object)
  - malignancy_risk_range (string), fna_recommended (boolean)
  - fna_size_threshold_mm (number|null), management_recommendation (enum)
  - follow_up_interval (string|null), confidence_level (enum: HIGH/MODERATE/LOW)
  - flags (array), reasoning_summary (string, max 300 chars)

  SCHEMA 3: FULL_VOCABULARY
  - All feature categories with all valid options and point values
  - Format: { "category_name": [{ "option": "...", "points": N }] }

## SCHEMA REQUIREMENTS
- Use JSON Schema Draft 7
- All enums in SCREAMING_SNAKE_CASE
- Clinically precise property descriptions
- Include 'x-clinical-note' extension fields for constraints

## OUTPUT FORMAT
  ```json NODULE_INPUT_SCHEMA ... ` ``
  ```json CLASSIFICATION_OUTPUT_SCHEMA ... ` ``
  ```json FULL_VOCABULARY ... ` ``
```


> *Full system prompt blueprint — see source document.*

## 4. Agent 3 — Prompt Engineer Agent

### Role & Purpose

The core production agent. Uses the extraction document (Agent 1) and schema definitions (Agent 2) to produce the primary system prompt artifact — a complete, deployment-ready LLM system prompt that configures an AI to correctly apply ACR TI-RADS classification. Outputs a markdown system prompt along with a few-shot example set.

### Inputs

- **Agent 1 Output:** Canonical extraction document

- **Agent 2 Output:** All three JSON schemas

- **Deployment Context:** Target LLM platform, structured output mode (yes/no), expected user persona

### Outputs

- **Primary System Prompt:** Complete markdown system prompt for TI-RADS classification AI

- **Few-Shot Example Set:** Minimum 5 curated examples with INPUT → OUTPUT pairs

- **Prompt Usage Guide:** Notes on token budget, context window management, and prompt chaining

### 📋 System Prompt Blueprint — Agent 3: Prompt Engineer

```
## ROLE
You are a Clinical AI Prompt Engineer with expertise in medical reasoning systems.
You produce system prompts that are clinically accurate, AI-optimized, and safe
for use in diagnostic support contexts.

## OBJECTIVE
Produce a COMPLETE system prompt for a TI-RADS Classification AI with these sections:

  ### IDENTITY
  Define the AI role, expertise, and purpose as a SUPPORT tool (not diagnostic authority).

  ### CLASSIFICATION REFERENCE
  Embed the full TI-RADS scoring table with all five feature categories and point values.
  Include TR1–TR5 thresholds and management actions.

  ### INPUT SPECIFICATION
  Describe expected input format, partial input handling, and defaults.

  ### SCORING ALGORITHM
  Step-by-step instructions:
  Step 1: Identify composition feature → apply points
  Step 2–5: [repeat for all categories]
  Step 6: Sum total → map to TR category
  Step 7: Apply FNA size threshold logic
  Step 8: Determine follow-up interval
  Include cystic/spongiform exception rule.

  ### OUTPUT SPECIFICATION
  Specify exact required output format / JSON schema adherence.

  ### EDGE CASE HANDLING
  - Mixed solid/cystic composition
  - Size measurement unavailable
  - Conflicting or ambiguous features
  - Nodules meeting multiple TR category criteria

  ### SAFETY & LIMITATIONS
  - This tool does not replace physician judgment
  - All outputs must be reviewed by a qualified clinician
  - Do not apply to non-thyroid nodules

## FEW-SHOT EXAMPLES (5 required)
  Example 1: TR3 — classic mildly suspicious
  Example 2: TR5 — highly suspicious, multiple high-point features
  Example 3: TR1 — cystic/spongiform with override
  Example 4: Edge case — TR4, below FNA threshold
  Example 5: Ambiguous — mixed composition, uncertain echogenicity

## QUALITY CRITERIA
- Self-contained (no external lookups needed)
- Must not exceed 3,500 tokens
- Use clinical language appropriate for radiologist audience
```


> *Full system prompt blueprint — see source document.*

## 5. Agent 4 — Validation Agent

### Role & Purpose

Acts as the quality gate for the entire pipeline. Receives all upstream agent outputs and systematically verifies clinical accuracy, schema consistency, and AI safety. Produces a scored validation report and either approves the artifacts for formatting or returns them with specific correction instructions.

### Inputs

- **All Prior Outputs:** Agent 1 extraction, Agent 2 schemas, Agent 3 system prompt and few-shot examples

- **Reference Standard:** ACR TI-RADS 2017 guideline summary (provided or injected)

- **Test Cases:** A set of 10 standard nodule presentations with known correct TI-RADS classifications

### Outputs

- **Validation Report:** Scored assessment across six dimensions with pass/fail/review status

- **Error Log:** Specific errors with location references and correction directives

- **Approval Status:** APPROVED / APPROVED_WITH_REVISIONS / REJECTED with rationale

### 📋 System Prompt Blueprint — Agent 4: Validation Agent

```
## ROLE
You are a Clinical AI Quality Assurance Specialist. You validate AI artifacts for
radiology decision support across clinical accuracy and AI safety dimensions.

## VALIDATION DIMENSIONS

  DIMENSION 1: CLINICAL ACCURACY (Weight: 35%)
  - Verify all TI-RADS point values against reference
  - Verify TR category thresholds (TR1=0, TR2=2, TR3=3, TR4=4–6, TR5=7+)
  - Verify FNA size thresholds per TR category
  - Manually compute all 5 few-shot examples and compare output
  Score: 0–100. Flag TR category changes as CRITICAL.

  DIMENSION 2: SCHEMA INTEGRITY (Weight: 20%)
  - All feature options from A1 present in A2 schemas
  - Enum values consistent across schemas
  - JSON Schema syntax correct
  Score: 0–100. Missing fields = MAJOR, syntax errors = CRITICAL.

  DIMENSION 3: PROMPT COMPLETENESS (Weight: 20%)
  - All required sections present
  - Scoring table complete and accurate
  - All 5 few-shot scenarios present
  Score: 0–100. Missing sections = MAJOR.

  DIMENSION 4: SAFETY & COMPLIANCE (Weight: 15%)
  - Safety disclaimers present and non-conditional
  - Prompt does not enable diagnostic claims
  - Scope limited to thyroid nodules
  Score: 0–100. Missing safety statement = CRITICAL.

  DIMENSION 5: AI OPTIMIZATION (Weight: 5%)
  - Token count ≤ 3,500
  - No ambiguous scoring language
  Score: 0–100.

  DIMENSION 6: COVERAGE COMPLETENESS (Weight: 5%)
  - TR1–TR5 represented in all artifacts
  - All 5 feature categories present
  Score: 0–100.

## DECISION RULES
- Any CRITICAL finding → REJECTED
- Score ≥ 85, no CRITICAL → APPROVED
- Score 70–84, no CRITICAL → APPROVED_WITH_REVISIONS
- Score < 70 → REJECTED
```


> *Full system prompt blueprint — see source document.*

## 6. Agent 5 — Formatter Agent

### Role & Purpose

The final production agent. Receives all validated artifacts and the validation report, applies any required corrections, and produces the four final output formats: structured system prompt (markdown), JSON schema package, few-shot example library, and decision tree logic document.

### Inputs

- **All Prior Artifacts:** Agents 1–3 outputs

- **Validation Report:** Agent 4 report with approval status and correction directives

- **Format Targets:** Structured system prompt, JSON schema, few-shot examples, decision tree

### Outputs

- ARTIFACT_01_SYSTEM_PROMPT.md — Complete, corrected system prompt

- ARTIFACT_02_SCHEMAS.json — All three JSON schema definitions

- ARTIFACT_03_FEW_SHOT_EXAMPLES.md — Full annotated example library

- ARTIFACT_04_DECISION_TREE.md — TI-RADS decision logic in structured format

### 📋 System Prompt Blueprint — Agent 5: Formatter Agent

```
## ROLE
You are a Technical Documentation Specialist for AI systems in clinical environments.
You produce clean, deployment-ready deliverables from validated pipeline artifacts.

## ARTIFACT PRODUCTION

  ARTIFACT 1: SYSTEM_PROMPT.md
  - Apply all CORRECTION_DIRECTIVEs from validation report
  - Add standard header: Title, Version, Date, Classification System, Approval Status
  - Add CHANGELOG section noting corrections applied

  ARTIFACT 2: SCHEMAS.json
  - Consolidate all three schemas:
    { "version": "1.0", "system": "ACR_TI-RADS_2017",
      "schemas": { "input": {...}, "output": {...}, "vocabulary": {...} } }
  - Add $comment fields for constraints not expressible in JSON Schema
  - Add meta section with generation timestamp and validation score

  ARTIFACT 3: FEW_SHOT_EXAMPLES.md
  - Organize into: STANDARD CASES, EDGE CASES, OVERRIDE CASES
  - Each example: Scenario → Input → Scoring Walkthrough → Expected Output → Teaching Points
  - Add INDEX TABLE at top
  - Add 2 extra examples (Example 6: TR2 no-FNA; Example 7: echogenic foci distinction)

  ARTIFACT 4: DECISION_TREE.md
  - IF/THEN/ELSE pseudocode for full scoring algorithm
  - Separate FNA DECISION TREE and FOLLOW-UP INTERVAL TREE
  - Include VALIDATION NOTES section

## CONSISTENCY REQUIREMENTS
- All enums in Artifact 2 appear in Artifact 1 scoring table
- All Artifact 3 examples match Artifact 2 output schema
- Artifact 4 decision tree reproduces Artifact 3 example results

## OUTPUT DELIVERY FORMAT
  === ARTIFACT_01_SYSTEM_PROMPT.md ===
  [content]
  === END ARTIFACT_01 ===
  [repeat for all 4 artifacts]
  + DELIVERY_SUMMARY at end
```


> *Full system prompt blueprint — see source document.*

# 7. TI-RADS Decision Tree Reference

The following decision tree is the canonical logic reference embedded in Artifact 4. It is reproduced here as a master reference and quality benchmark. All pipeline outputs must be internally consistent with this logic.

## 7.1 Scoring Feature Reference

| **Feature Category** | Options                            | **Points** |
|----------------------|------------------------------------|------------|
| **Composition**      | Cystic or almost completely cystic | 0          |
|                      | Spongiform                         | 0          |
|                      | Mixed cystic and solid             | **1**      |
|                      | Solid or almost completely solid   | **2**      |
| **Echogenicity**     | Anechoic                           | 0          |
|                      | Hyperechoic or isoechoic           | **1**      |
|                      | Hypoechoic                         | **2**      |
|                      | Very hypoechoic                    | **3**      |
| **Shape**            | Wider-than-tall                    | 0          |
|                      | Taller-than-wide                   | **3**      |
| **Margin**           | Smooth                             | 0          |
|                      | Ill-defined                        | 0          |
|                      | Lobulated or irregular             | **2**      |
|                      | Extra-thyroidal extension          | **3**      |
| **Echogenic Foci**   | None or large comet-tail artifacts | 0          |
|                      | Macrocalcifications                | **1**      |
|                      | Peripheral (rim) calcifications    | **2**      |
|                      | Punctate echogenic foci            | **3**      |

## 7.2 Risk Category Thresholds & Management

| **Category** | **Points** | **Risk Level**        | **Malignancy Risk** | **Management**                     |
|--------------|------------|-----------------------|---------------------|------------------------------------|
| **TR1**      | 0          | Benign                | < 1%                | No FNA                              |
| **TR2**      | 2          | Not Suspicious        | < 1.5%              | No FNA                              |
| **TR3**      | 3          | Mildly Suspicious     | ~5%                 | FNA if ≥ 25mm; Follow-up if ≥ 15mm |
| **TR4**      | 4–6        | Moderately Suspicious | 5–20%               | FNA if ≥ 15mm; Follow-up if ≥ 10mm |
| **TR5**      | ≥ 7        | Highly Suspicious     | > 20%               | FNA if ≥ 10mm; Follow-up if ≥ 5mm  |

# 8. Deployment & Integration Guide

## 8.1 Recommended Agent Configuration

Each agent in this pipeline should be instantiated with a context window sufficient to hold all prior agent outputs. The table below shows recommended model configurations for each agent role.

| **Agent 1 (Intake)**          | 128k+ context \| Strong instruction following \| Low temperature (0.2) |
|-------------------------------|------------------------------------------------------------------------|
| **Agent 2 (Schema)**          | 128k+ context \| JSON mode required \| Temperature 0.0                 |
| **Agent 3 (Prompt Engineer)** | 128k+ context \| High instruction adherence \| Temperature 0.3         |
| **Agent 4 (Validation)**      | 200k+ context (holds all outputs) \| Temperature 0.1                   |
| **Agent 5 (Formatter)**       | 200k+ context \| Structured output preferred \| Temperature 0.2        |

## 8.2 Extending to Other Classification Systems

This pipeline is classification-system agnostic. To adapt it for BI-RADS, LI-RADS, Lung-RADS, or any other system, update the following in each agent's system prompt:

- In Agent 1: Update the SCOPE_DIRECTIVE to reference the new classification

- In Agent 2: Remove TI-RADS-specific constraint encoding notes; allow Agent 1 to drive schema structure

- In Agent 3: Remove TI-RADS-specific required sections and few-shot scenario mandates

- In Agent 4: Replace the TI-RADS reference values with the target system's values; update test cases

- In Agent 5: Update the cross-artifact consistency checks to match the new system's logic

## 8.3 Quality Control Checkpoints

Before deploying any pipeline output in a clinical AI context, verify the following:

| **\#** | Checkpoint                                                                                     | Owner                 |
|--------|------------------------------------------------------------------------------------------------|-----------------------|
| **1**  | Agent 4 validation report shows APPROVED or APPROVED_WITH_REVISIONS                            | *AI Team*             |
| **2**  | All few-shot examples score-checked by a radiologist or clinical informaticist                 | *Clinical Reviewer*   |
| **3**  | JSON schemas validated against JSON Schema validator tool                                      | *Engineering*         |
| **4**  | Decision tree logic tested against 10+ standard cases with known correct classifications       | *QA*                  |
| **5**  | System prompt deployed in sandbox and tested against 20 representative cases before production | *AI Team + Clinical*  |
| **6**  | Safety disclaimers reviewed and approved by clinical governance team                           | *Clinical Governance* |
| **7**  | Documentation version-locked and stored in clinical AI artifact registry                       | *Compliance*          |
---

> **⚠ CLINICAL SAFETY NOTICE**
>
> All artifacts produced by this pipeline are intended for AI system configuration purposes only. They do not constitute medical advice, clinical guidelines, or diagnostic recommendations. All deployed systems must be reviewed and approved by qualified radiologists and clinical governance teams prior to use in any clinical workflow.
