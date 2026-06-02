# RadRules — Architecture & Design Decisions

### 001 · Machine block is authoritative over prose tables
**Date:** 2026-06-02
**Status:** Finalized

**Decision:** When the machine block YAML and the prose tables in a knowledge file
disagree, the machine block wins for all downstream processing. Mismatches are
flagged for human resolution but do not halt the pipeline.

**Rationale:** The machine block is what the rule engine executes. Silent resolution
in favor of prose would introduce a divergence between what humans read and what
code runs. Surfacing mismatches as MAJOR findings ensures the knowledge file author
must fix the source before output is considered authoritative.

**Rejected alternatives:**
- Prose tables as authoritative — would require the rule engine to re-parse prose,
  losing the machine block's precision and structure
- Halt on any mismatch — too aggressive; blocks the pipeline for non-critical typos

---

### 002 · Score gap rule preserves raw total in output
**Date:** 2026-06-02
**Status:** Finalized

**Decision:** When the score gap rule fires (raw score = 1 → TR2), `total_points`
in the result is reported as 1 (the raw computed score), not 2 (the effective score
used for category mapping). A separate `effective_total` variable is used internally.

**Rationale:** The raw score is what the examiner's feature selections produced.
Reporting 2 would be misleading — the clinician scored 1 point, and the rule gap
is an explicit override documented in `special_rules_applied`.

**Rejected alternatives:**
- Report effective_total (2) — hides the actual feature score from the output consumer

---

### 003 · Ambiguity default resolves before the None guard
**Date:** 2026-06-02
**Status:** Finalized

**Decision:** In the feature scoring loop, `ambiguous_features` resolution runs
before the `value is None` check, allowing a feature to be absent from `features`
and still be scored via `ambiguous_features`.

**Rationale:** A clinician uncertain between two echogenicity options may omit the
feature from the definitive input and supply the candidates in `ambiguous_features`
instead. Placing the check after None would silently score such features as 0 and
flag them as missing rather than applying the ambiguity default.

**Rejected alternatives:**
- Require the feature to be in `features` even when ambiguous — forces callers to
  pick an arbitrary value just to pass validation

---

### 004 · Agent 4 criticality derived dynamically from Agent 1 output
**Date:** 2026-06-02
**Status:** Finalized

**Decision:** Agent 4's stress test criticality classification (CRITICAL vs. MAJOR
failure) is derived from the STRESS_TEST_LIBRARY case structure and Agent 1's
extracted SPECIAL_RULES — not from hardcoded TI-RADS case IDs (TC-03, TC-06, TC-07).

**Rationale:** The pipeline is designed to handle any RadRules-format classification
system, not just TI-RADS. Hardcoded case IDs would silently pass for non-TI-RADS
systems because those cases wouldn't exist in the stress test library.

**Rejected alternatives:**
- Keep hardcoded IDs, document as TI-RADS-only — acceptable short term but creates
  a silent correctness gap for every new system added

---

### 005 · Escalation skips Agent 5 entirely
**Date:** 2026-06-02
**Status:** Finalized

**Decision:** When max revision cycles are exhausted without APPROVED status, the
orchestrator writes an ESCALATION_REPORT and exits without invoking Agent 5.

**Rationale:** Agent 5 produces deployment-ready artifacts. Formatting and packaging
unvalidated artifacts would create a false impression of pipeline completion and could
result in clinically unreliable outputs being mistaken for approved ones.

**Rejected alternatives:**
- Run Agent 5 with a warning header — still produces consumable artifacts from
  invalid input; the warning could be overlooked
