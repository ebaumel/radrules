---
system: ACR TI-RADS
slug: acr_tirads
organ: thyroid
modality: ultrasound
type: classification
scoring_method: point_sum
version: 2017
source_documents:
  - title: "Thyroid Ultrasound Reporting Lexicon: White Paper of the ACR TIRADS Committee"
    authors: "Grant EG, Tessler FN, Hoang JK, et al."
    year: 2015
    journal: "J Am Coll Radiol"
    doi: "10.1016/j.jacr.2015.07.011"
    purpose: lexicon_definition
  - title: "ACR TI-RADS: White Paper of the ACR TI-RADS Committee"
    authors: "Tessler FN, Middleton WD, Grant EG, et al."
    year: 2017
    journal: "J Am Coll Radiol"
    purpose: scoring_and_management
author: RadRules Project
created: 2026-03-29
updated: 2026-03-29
tags:
  - radiology
  - thyroid
  - ultrasound
  - classification
  - ACR
  - TI-RADS
  - nodule
intended_use:
  - AI clinical decision support
  - deterministic rule engine execution
  - LLM system prompt generation
  - educational reference
confidence: high
---

## Purpose

This document defines the American College of Radiology Thyroid Imaging, Reporting and Data
System (ACR TI-RADS) in a structured format suitable for:

- AI clinical reasoning and decision support
- Deterministic rule engine execution
- LLM system prompt generation and grounding
- Educational reference for radiology trainees

It is grounded in two source documents: the 2015 ACR lexicon white paper (Grant et al.), which
defines all terminology, and the 2017 ACR TI-RADS scoring white paper (Tessler et al.), which
defines point values, risk categories, and management recommendations.

---

## Clinical Context

ACR TI-RADS stratifies thyroid nodules detected on ultrasound by their risk of malignancy.
The system assigns points to five ultrasound feature categories and sums them to determine a
TR category (TR1–TR5). Each category maps to a malignancy risk level and a management
recommendation based on nodule size.

The system is intended for use by radiologists and clinicians evaluating thyroid nodules on
ultrasound. It does not replace physician judgment and should not be applied to non-thyroid
structures.

Key background facts:
- Thyroid nodules are present in ~60% of adults on ultrasound
- Malignancy rate in detected nodules: approximately 1.6–12%
- Most thyroid cancers are papillary carcinoma, which is typically indolent
- Nodule size alone is not a reliable predictor of malignancy

---

## Feature Categories

### 1. Composition

**Definition:** Describes the proportion of solid tissue versus fluid within the nodule.

| Option                          | Points |
|---------------------------------|--------|
| Cystic or almost completely cystic | 0   |
| Spongiform                      | 0      |
| Mixed cystic and solid          | 1      |
| Solid or almost completely solid | 2     |

**Notes:**
- **Spongiform** = composed predominantly of tiny cystic spaces (>50% of volume). All 210
  spongiform nodules in one series were benign on FNA biopsy (Bonavita et al., AJR 2009).
  Triggers Special Rule 1 (see below).
- **Mixed cystic and solid**: when evaluating, assess the solid component specifically —
  its echogenicity, margins, and echogenic foci should be scored, not the cystic component.
- The 2015 lexicon uses five composition terms (Solid / Predominantly solid / Predominantly
  cystic / Cystic / Spongiform). The 2017 scoring paper maps these to four scoring groups.
  "Predominantly solid" → Solid (2 pts); "Predominantly cystic" → Mixed (1 pt).

---

### 2. Echogenicity

**Definition:** Level of echogenicity of the solid, non-calcified component of the nodule,
relative to surrounding thyroid tissue. In the setting of abnormal background thyroid
(e.g. Hashimoto's thyroiditis), compare to normal-appearing adjacent thyroid parenchyma.

| Option                    | Points |
|---------------------------|--------|
| Anechoic                  | 0      |
| Hyperechoic or isoechoic  | 1      |
| Hypoechoic                | 2      |
| Very hypoechoic           | 3      |

**Notes:**
- **Anechoic**: applies to cystic components; score 0.
- **Very hypoechoic**: echogenicity less than adjacent strap musculature. High specificity
  for malignancy but low sensitivity.
- If the nodule is of mixed echogenicity, score based on the predominant echogenicity.
- Doppler/vascularity is **excluded** from TI-RADS scoring due to inconsistent evidence
  (Grant et al., 2015). Do not assign points for vascularity.

---

### 3. Shape

**Definition:** Relationship of the anteroposterior diameter to the horizontal diameter,
measured in the transverse plane.

| Option          | Points |
|-----------------|--------|
| Wider-than-tall | 0      |
| Taller-than-wide | 3     |

**Notes:**
- Taller-than-wide = anteroposterior diameter > horizontal diameter in transverse plane.
- Seen in ~12% of thyroid nodules; sensitivity 40–68%, specificity 82–93% for malignancy.
- Thought to reflect decreased compressibility — a feature of aggressive growth.

---

### 4. Margin

**Definition:** The border or interface between the nodule and the adjacent thyroid
parenchyma or extrathyroidal structures.

| Option                     | Points |
|----------------------------|--------|
| Smooth                     | 0      |
| Ill-defined                | 0      |
| Lobulated or irregular     | 2      |
| Extrathyroidal extension   | 3      |

**Notes:**
- **Smooth**: uninterrupted, well-defined, curvilinear edge. 33–93% of malignancies may
  still have smooth borders, so smooth alone does not exclude malignancy.
- **Ill-defined**: border difficult to distinguish from thyroid parenchyma; no spiculation
  or lobulation. NOT associated with malignancy (0 pts). Common in benign hyperplastic
  nodules and thyroiditis.
- **Lobulated**: focal rounded soft tissue protrusions into parenchyma.
- **Irregular**: spiculated, jagged, or with sharp angles ± soft tissue protrusions.
- The 2015 lexicon distinguishes Lobulated and Irregular as separate terms; the 2017
  scoring paper combines them into "Lobulated or irregular" (2 pts).
- **Halo** is included in the 2015 lexicon as a margin descriptor but was not assigned
  a point value in the 2017 scoring system. Do not add points for halo alone.
- **Extrathyroidal extension**: nodule extends through the thyroid capsule — indicates
  invasive malignancy (3 pts).

---

### 5. Echogenic Foci

**Definition:** Focal regions of markedly increased echogenicity within a nodule relative
to surrounding tissue.

**⚠ MULTI-SELECT CATEGORY:** This is the only multi-select category in TI-RADS. If more
than one type of echogenic focus is present, each type must be documented and its points
summed. Do NOT select only the highest-scoring type.

| Option                              | Points |
|-------------------------------------|--------|
| None or large comet-tail artifacts  | 0      |
| Macrocalcifications                 | 1      |
| Peripheral (rim) calcifications     | 2      |
| Punctate echogenic foci             | 3      |

**Notes:**
- **None or large comet-tail artifacts**: large comet-tail artifacts in cystic or partially
  cystic nodules have a strong association with benignity. Score 0.
- **Small comet-tail artifacts**: a 2014 study (Malhi et al., AJR) found 15% malignancy
  prevalence with small comet-tail artifacts — these are NOT the same as large comet-tails.
  Score as punctate echogenic foci (3 pts) if small.
- **Macrocalcifications**: calcifications large enough to cause posterior acoustic shadowing.
  Associated with slightly more than double baseline malignancy risk.
- **Peripheral (rim) calcifications**: calcifications occupying the periphery/majority of
  the nodule margin. Studies are conflicting; assigned 2 pts.
- **Punctate echogenic foci**: "dot-like" foci <1 mm with no posterior acoustic artifacts.
  High specificity for malignancy in solid nodules. Note: the majority of such foci in
  the general population are found in benign nodules — "microcalcification" is a misnomer.
- **Multi-select example**: a nodule with both macrocalcifications (1 pt) and punctate
  echogenic foci (3 pts) scores 4 pts for this category.

---

## Scoring Algorithm

1. Identify the nodule's **composition** and assign points (0, 0, 1, or 2).
2. Identify the nodule's **echogenicity** and assign points (0, 1, 2, or 3).
   - For mixed-composition nodules, score the echogenicity of the solid component.
3. Identify the nodule's **shape** and assign points (0 or 3).
4. Identify the nodule's **margin** and assign points (0, 0, 2, or 3).
5. Identify **all echogenic foci types** present and sum their points.
   - Each type contributes independently. Sum all present types.
   - If none are present, score 0.
6. **Sum steps 1–5** to obtain the total point score.
7. **Apply Special Rule 1** (spongiform override) if applicable.
8. **Map total score** to TR category using the Classification Categories table.
9. **Apply management recommendation** based on TR category and nodule size.

---

## Classification Categories

| Category | Points | Risk Level            | Malignancy Risk |
|----------|--------|-----------------------|-----------------|
| TR1      | 0      | Benign                | < 1%            |
| TR2      | 2      | Not Suspicious        | < 1.5%          |
| TR3      | 3      | Mildly Suspicious     | ~5%             |
| TR4      | 4–6    | Moderately Suspicious | 5–20%           |
| TR5      | ≥ 7    | Highly Suspicious     | > 20%           |

**Note on score gap:** There is no TR category for a score of 1. In practice, a score of 1
is treated as TR2 (not suspicious). The 2017 paper uses 0=TR1, 2=TR2, 3=TR3, 4–6=TR4,
≥7=TR5. A raw score of 1 is categorized as TR2.

---

## Management Recommendations

FNA = Fine Needle Aspiration biopsy. Follow-up = ultrasound surveillance.

| Category | FNA if nodule ≥ | Follow-up (US) if nodule ≥ | No action if |
|----------|-----------------|---------------------------|--------------|
| TR1      | Never           | Never                     | Always       |
| TR2      | Never           | Never                     | Always       |
| TR3      | 25 mm           | 15 mm                     | < 15 mm      |
| TR4      | 15 mm           | 10 mm                     | < 10 mm      |
| TR5      | 10 mm           | 5 mm                      | < 5 mm       |

**Notes:**
- Size = maximum diameter across longitudinal, anteroposterior, and transverse measurements.
- Size is NOT part of the point-score calculation — it only determines action threshold.
- For TR3–TR5 nodules below the FNA threshold but above the follow-up threshold:
  follow with ultrasound (interval per institutional protocol, typically 1–2 years).

---

## Special Rules

The following rules override or modify standard scoring. All must be checked before
finalizing the TR category.

1. **Spongiform Override**
   IF composition is spongiform, THEN assign TR1 regardless of all other feature scores.
   Do not score remaining categories for a confirmed spongiform nodule.
   *Basis: Multiple series show spongiform nodules are essentially universally benign.*

2. **Echogenic Foci Multi-Select**
   IF multiple echogenic foci types are present in the same nodule, THEN sum the points
   of each type present independently. Do NOT choose only the highest-scoring type.
   *Basis: Grant et al. 2015 — "If more than one type of echogenic focus is present in a
   single nodule, each should be enumerated."*

3. **Score Gap Handling (score = 1)**
   IF total score = 1, THEN classify as TR2 (not suspicious). There is no TR category
   for a score of 1 in the ACR system.

4. **Ambiguity Default**
   IF a feature cannot be definitively assigned to one option (ambiguous descriptor),
   THEN select the option with the higher point value (conservative approach) AND flag
   the uncertainty in the output reasoning.

5. **Predominantly Cystic Solid Component Rule**
   IF nodule is predominantly cystic (Mixed cystic and solid, 1 pt), THEN echogenicity,
   margin, and echogenic foci should be evaluated and scored based on the solid component
   only, not the cystic component.

---

## Machine-Readable Block

```yaml
# radrules:machine_block
system: acr_tirads
version: 2017
scoring_method: point_sum

features:
  composition:
    type: single_select
    required: true
    options:
      cystic_or_almost_cystic: 0
      spongiform: 0
      mixed_cystic_and_solid: 1
      solid_or_almost_solid: 2
    special_rule: spongiform_override

  echogenicity:
    type: single_select
    required: true
    options:
      anechoic: 0
      hyperechoic_or_isoechoic: 1
      hypoechoic: 2
      very_hypoechoic: 3
    note: "score solid component only; doppler excluded"

  shape:
    type: single_select
    required: true
    options:
      wider_than_tall: 0
      taller_than_wide: 3

  margin:
    type: single_select
    required: true
    options:
      smooth: 0
      ill_defined: 0
      lobulated_or_irregular: 2
      extrathyroidal_extension: 3
    note: "halo has no assigned point value"

  echogenic_foci:
    type: multi_select
    required: false
    scoring: sum_all_present
    options:
      none_or_large_comet_tail: 0
      macrocalcifications: 1
      peripheral_calcifications: 2
      punctate_echogenic_foci: 3
    note: "enumerate and sum each type present independently"

special_rules:
  spongiform_override:
    trigger: "composition == spongiform"
    action: "assign TR1; skip remaining scoring"
    phase: override      # pre-scoring short-circuit
  score_gap:
    trigger: "total_points == 1"
    action: "classify as TR2"
    phase: post_sum      # adjust total after summation
  ambiguity_default:
    trigger: "feature_value is ambiguous"
    action: "select higher point option; flag uncertainty"
    phase: scoring       # policy applied while scoring features

categories:
  TR1: {min_points: 0, max_points: 0, risk: "benign", malignancy_risk: "< 1%"}
  TR2: {min_points: 2, max_points: 2, risk: "not_suspicious", malignancy_risk: "< 1.5%"}
  TR3: {min_points: 3, max_points: 3, risk: "mildly_suspicious", malignancy_risk: "~5%"}
  TR4: {min_points: 4, max_points: 6, risk: "moderately_suspicious", malignancy_risk: "5-20%"}
  TR5: {min_points: 7, max_points: null, risk: "highly_suspicious", malignancy_risk: "> 20%"}

management:
  TR1: {fna_mm: null, followup_mm: null}
  TR2: {fna_mm: null, followup_mm: null}
  TR3: {fna_mm: 25,    followup_mm: 15}
  TR4: {fna_mm: 15,    followup_mm: 10}
  TR5: {fna_mm: 10,    followup_mm: 5}
```

---

## Examples

### Example 1: TR5 — Highly Suspicious, Classic Presentation

**Clinical description:** 1.2 cm solid, hypoechoic nodule. Taller-than-wide orientation.
Smooth margins. Several punctate echogenic foci present.

**Scoring:**

| Feature          | Value                  | Points |
|------------------|------------------------|--------|
| Composition      | Solid                  | 2      |
| Echogenicity     | Hypoechoic             | 2      |
| Shape            | Taller-than-wide       | 3      |
| Margin           | Smooth                 | 0      |
| Echogenic Foci   | Punctate echogenic foci | 3     |
| **Total**        |                        | **10** |

**Classification:** TR5 — Highly Suspicious (>20% malignancy risk)
**Recommendation:** FNA recommended (nodule ≥ 10 mm threshold for TR5)
**Teaching point:** Shape alone (taller-than-wide, 3 pts) plus punctate foci (3 pts) are
high-weight features. Even with smooth margins (0 pts), total reaches TR5 easily.

---

### Example 2: TR1 — Spongiform Override

**Clinical description:** 2.2 cm nodule composed predominantly of tiny cystic spaces
(spongiform pattern). Single macrocalcification noted.

**Scoring:**

| Feature          | Value                  | Points |
|------------------|------------------------|--------|
| Composition      | Spongiform             | 0      |
| **Special Rule 1 applies — STOP SCORING** | | |
| All remaining features | Not scored        | —      |
| **Total**        |                        | **0**  |

**Classification:** TR1 — Benign (<1% malignancy risk) via spongiform override
**Recommendation:** No FNA, no follow-up required
**Teaching point:** Spongiform overrides all other features, including the macrocalcification
(which would have added 1 pt). The spongiform pattern is essentially universally benign.
Do not be misled by coincident calcifications.

---

### Example 3: TR4 — Below FNA Threshold

**Clinical description:** 0.8 cm mixed cystic and solid nodule. Hypoechoic solid component.
Wider-than-tall. Lobulated margins. No echogenic foci.

**Scoring:**

| Feature          | Value                  | Points |
|------------------|------------------------|--------|
| Composition      | Mixed cystic and solid | 1      |
| Echogenicity     | Hypoechoic             | 2      |
| Shape            | Wider-than-tall        | 0      |
| Margin           | Lobulated or irregular | 2      |
| Echogenic Foci   | None                   | 0      |
| **Total**        |                        | **5**  |

**Classification:** TR4 — Moderately Suspicious (5–20% malignancy risk)
**Recommendation:** No immediate action. TR4 thresholds are FNA ≥ 15 mm and follow-up
ultrasound ≥ 10 mm. At 0.8 cm (8 mm) the nodule falls below both, so neither FNA nor
surveillance is indicated under ACR TI-RADS 2017.
**Teaching point:** TR4 does not automatically mean biopsy. Size thresholds determine action:
an 8 mm TR4 nodule is below the 10 mm follow-up threshold and warrants no immediate action.
Confirm size precisely, since a nodule just above 10 mm would flip to surveillance.

---

### Example 4: TR5 — Multi-Type Echogenic Foci (Additive Scoring)

**Clinical description:** 1.8 cm predominantly solid nodule. Isoechoic. Wider-than-tall.
Smooth margins. Both macrocalcifications (1 pt) and punctate echogenic foci (3 pts) present.

**Scoring:**

| Feature          | Value                               | Points |
|------------------|-------------------------------------|--------|
| Composition      | Solid                               | 2      |
| Echogenicity     | Isoechoic (→ hyperechoic/isoechoic) | 1      |
| Shape            | Wider-than-tall                     | 0      |
| Margin           | Smooth                              | 0      |
| Echogenic Foci   | Macrocalcifications (1) + Punctate (3) = **4** | 4 |
| **Total**        |                                     | **7**  |

**Classification:** TR5 — Highly Suspicious
**Recommendation:** FNA recommended (≥10 mm; nodule is 18 mm)
**Teaching point:** Multi-select echogenic foci scoring changed the classification. If only
the highest-scoring type (punctate, 3 pts) had been taken, total = 6 pts → TR4. Correct
additive scoring (4 pts for foci) pushes to TR5. This is a critical distinction.

---

### Example 5: TR1 — Purely Cystic

**Clinical description:** 3.0 cm anechoic nodule. No solid component. Large comet-tail
artifacts present.

**Scoring:**

| Feature          | Value                          | Points |
|------------------|--------------------------------|--------|
| Composition      | Cystic or almost cystic        | 0      |
| Echogenicity     | Anechoic                       | 0      |
| Shape            | Wider-than-tall                | 0      |
| Margin           | Smooth                         | 0      |
| Echogenic Foci   | None / large comet-tail (0 pts) | 0     |
| **Total**        |                                | **0**  |

**Classification:** TR1 — Benign
**Recommendation:** No FNA, no follow-up required
**Teaching point:** Large comet-tail artifacts are a reassuring benign finding (strong
association with benignity in cystic nodules). Score 0 pts. Do not confuse with small
comet-tail artifacts, which may indicate punctate echogenic foci (3 pts).

---

### Example 6: TR3 — Ambiguity Default Applied

**Clinical description:** 1.6 cm nodule. Appears predominantly solid but examiner notes
uncertainty — could be spongiform pattern. Echogenicity uncertain between isoechoic and
hypoechoic. Wider-than-tall. Ill-defined margins. No echogenic foci.

**Scoring (applying ambiguity default — Special Rule 4):**

| Feature          | Ambiguous Between               | Higher-Point Choice | Points |
|------------------|---------------------------------|---------------------|--------|
| Composition      | Spongiform (0) vs. Solid (2)    | Solid               | 2      |
| Echogenicity     | Isoechoic (1) vs. Hypoechoic (2) | Hypoechoic         | 2      |
| Shape            | Wider-than-tall                 | —                   | 0      |
| Margin           | Ill-defined                     | —                   | 0      |
| Echogenic Foci   | None                            | —                   | 0      |
| **Total**        |                                 |                     | **4**  |

**Classification:** TR4 — Moderately Suspicious (conservatively scored)
**Flag:** Two features scored under ambiguity default. Examiner review recommended.
**Teaching point:** Conservative default prevents under-classification. If the composition
had been confirmed as spongiform, Special Rule 1 would apply instead and result would be TR1.
High-stakes distinction — examiner should clarify composition before finalizing.

---

## Edge Cases

- **Score = 1**: No TR category maps to 1 point. Classify as TR2 (Special Rule 3).
  This can occur for: mixed cystic/solid (1 pt) + all others 0. Example: 1 cm mixed
  cystic/solid, anechoic solid component, wider-than-tall, smooth, no foci = 1 pt → TR2.

- **Spongiform + other suspicious features**: Always TR1 regardless (Special Rule 1).
  Do not be misled by coincidental macrocalcifications, irregular shape, or other features.

- **Very hypoechoic + taller-than-wide + extrathyroidal extension**: Scores 3+3+3 = 9 pts
  from three categories before composition or foci. Always TR5.

- **Ill-defined margins**: Common source of error — ill-defined = 0 pts (not suspicious).
  Distinguished from lobulated (rounded protrusions, 2 pts) and irregular (spiculated, 2 pts).

- **Hashimoto's thyroiditis background**: Echogenicity must still be compared to adjacent
  normal-appearing thyroid parenchyma where possible, per 2015 lexicon guidance.

---

## Ambiguity Handling

**Default rule:** When a feature is ambiguous or the examiner is uncertain between two
options, select the option with the **higher point value** (conservative approach).
Flag the uncertainty in the output reasoning so that the reviewing clinician is aware.

This default is clinically appropriate because under-classification (missing a malignancy)
carries greater risk than over-classification (unnecessary follow-up).

---

## References

1. Grant EG, Tessler FN, Hoang JK, et al. Thyroid Ultrasound Reporting Lexicon: White Paper
   of the ACR TIRADS Committee. *J Am Coll Radiol.* 2015;12(12):1272–1279.
   doi:10.1016/j.jacr.2015.07.011

2. Tessler FN, Middleton WD, Grant EG, et al. ACR Thyroid Imaging, Reporting and Data System
   (TI-RADS): White Paper of the ACR TI-RADS Committee. *J Am Coll Radiol.* 2017;14(5):587–595.

3. Malhi H, Beland MD, Cen SY, et al. Echogenic Foci in Thyroid Nodules: Significance of
   Posterior Acoustic Artifacts. *AJR Am J Roentgenol.* 2014;203:1310–1316.

4. Bonavita JA, Mayo J, Babb J, et al. Pattern recognition of benign nodules at ultrasound
   of the thyroid: which nodules can be left alone? *AJR Am J Roentgenol.* 2009;193:207–213.

---

## AI Usage Guidance

This document is intended as a reference knowledge source for AI reasoning about thyroid
nodule classification using the ACR TI-RADS 2017 system.

- **DO** apply the scoring algorithm step-by-step as specified in the Scoring Algorithm section.
- **DO** use the Machine-Readable Block as the authoritative source for all point values.
- **DO** treat echogenic foci as multi-select: enumerate all types present and sum their points.
- **DO** apply all Special Rules before finalizing the TR category.
- **DO** apply the ambiguity default (higher point value) when features are uncertain.
- **DO NOT** score Doppler/vascularity — it is explicitly excluded from TI-RADS.
- **DO NOT** use nodule size in the point-score calculation — size only determines action threshold.
- **DO NOT** apply this system to non-thyroid nodules.
- **DO NOT** issue diagnostic conclusions — all outputs are decision-support for clinician review.
- **CITE** Tessler et al. 2017 (scoring) and Grant et al. 2015 (lexicon) when referencing this system.
