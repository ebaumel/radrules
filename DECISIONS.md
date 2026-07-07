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

---

### 006 · APPROVED_WITH_REVISIONS routes back to Agent 3, not straight to Agent 5
**Date:** 2026-07-07
**Status:** Finalized

**Decision:** An APPROVED_WITH_REVISIONS verdict feeds the validation report back to
Agent 3 to apply the corrections, then re-validates — the same path a REJECTED verdict
takes. Only a clean APPROVED ships immediately. If the cycle budget is exhausted while
still APPROVED_WITH_REVISIONS, the result is accepted (not escalated), since it is an
approving verdict whose corrections were applied that cycle.

**Rationale:** The previous loop broke on APPROVED_WITH_REVISIONS and went straight to
Agent 5, silently discarding the correction directives — "approved *with revisions*"
shipped without the revisions. Routing back to Agent 3 is what the Agent 3 and Agent 4
specs already describe.

**Rejected alternatives:**
- Let Agent 5 apply the outstanding corrections — makes the formatter edit clinical
  content it wasn't designed to reason about; corrections belong to the prompt engineer
- Escalate on any non-clean status at max cycles — wrongly fails an approving verdict

---

### 007 · Validator scores stress cases via the deterministic RuleEngine
**Date:** 2026-07-07
**Status:** Finalized

**Decision:** The orchestrator runs every stress case through RuleEngine.classify() and
injects the authoritative points/category/FNA/rules/flags into Agent 4's input as
RULE_ENGINE_RESULTS. Agent 4 verifies the system prompt reproduces those values rather
than computing expected scores itself. A stress-file expected_* value that disagrees
with the engine is a MAJOR finding.

**Rationale:** LLMs are unreliable at exactly the arithmetic the machine block exists to
eliminate. Asking Agent 4 to "manually trace" scoring reintroduced that error into the
quality gate. The engine is the trusted ground truth; the gate should compare against it.

**Rejected alternatives:**
- Keep manual tracing — the gate itself could approve wrong scoring or reject correct
  scoring
- Replace Agent 4's LLM trace entirely with an engine diff — loses the check that the
  *prompt's own instructions* lead to the right answer, which is the artifact under test

---

### 008 · Compiler scoring algorithm is driven by a rule `phase` field
**Date:** 2026-07-07
**Status:** Finalized

**Decision:** Each special rule in the machine block declares a `phase` —
`override` (pre-scoring short-circuit), `post_sum` (adjust total after summation), or
`scoring` (policy applied while scoring features, default `post_sum`). The prompt
compiler places each rule's algorithm step by phase instead of string-matching rule
content.

**Rationale:** The compiler previously hardcoded "spongiform", "score = 1", and "nodule
size", so it only worked for TI-RADS despite the framework's any-system premise. Driving
step placement from declared phase keeps the compiler system-agnostic. The `phase` key is
inert for the rule engine (which ignores unknown machine-block keys), so tests are
unaffected.

**Rejected alternatives:**
- Heuristically infer phase from trigger/action text — just relocates the hardcoding and
  is fragile against wording changes
- Generalize the management schema too (FNA/follow-up columns) in the same pass — larger
  change spanning engine + compiler + machine block; deferred until a non-thyroid system
  is authored
