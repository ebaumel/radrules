
I would like to generate a multi agent workflow to help create system prompts that will convert radiology classifications systems (ex. ACR TI-RADS) into a format for use in AI projects.

Developing a multi-agent workflow for this task is a great way to handle the nuance of medical terminology while ensuring the output is structured (JSON/YAML) for AI pipelines.

To convert complex systems like **ACR TI-RADS** (Thyroid Imaging Reporting and Data System) into machine-readable prompts, you need an architecture that balances medical accuracy with technical schema requirements.

### Proposed Multi-Agent Workflow: "The Radiology Logic Architect"

This workflow utilizes four specialized agents to move from raw clinical documentation to a functional AI system prompt.

---

### 1. The Clinical Parser (Agent A)

**Role:** Extracts the logic, point systems, and specific descriptors from the source material.

- **Input:** PDF or text of the classification system (e.g., TI-RADS 2017 white paper).
    
- **Task:** Identify the decision tree, the scoring categories (Composition, Echogenicity, Shape, Margin, Echogenic Foci), and the corresponding risk levels (TR1 to TR5).
    
- **Output:** A structured markdown summary of the rules.
    

### 2. The Schema Engineer (Agent B)

**Role:** Maps the clinical logic into a structured data format.

- **Task:** Define the JSON or YAML schema that the final AI prompt must follow. It ensures that "Echogenic Foci" is treated as a multi-select field while "Shape" is a single-select field.
    
- **Output:** A draft technical specification for the prompt.
    

### 3. The Prompt Synthesizer (Agent C)

**Role:** Writes the actual System Prompt.

- **Task:** Combines the clinical logic and the schema. It instructs the target AI to:
    
    1. Think step-by-step (Chain-of-Thought).
        
    2. Assign points based on the provided logic.
        
    3. Format the final assessment strictly in JSON.
        
- **Output:** The candidate System Prompt.
    

### 4. The Medical Validator (Agent D)

**Role:** Quality assurance and "Red Teaming."

- **Task:** Tests the prompt with edge-case scenarios (e.g., a nodule that is "iso-hyperechoic" or has "peripheral calcifications"). It checks if the prompt incorrectly tallies points.
    
- **Feedback Loop:** If errors are found, it sends the prompt back to Agent C for refinement.
    

---

### Example Workflow Configuration (Python/LangGraph style)

|**Agent**|**Responsibility**|**Key Prompt Instruction**|
|---|---|---|
|**Parser**|Logic Extraction|"Extract the point value for every descriptor in the ACR TI-RADS lexicon."|
|**Engineer**|Mapping|"Define a JSON structure that enforces data types for each BI-RADS/TI-RADS category."|
|**Synthesizer**|Prompt Construction|"Act as a prompt engineer. Create a system message that prevents 'hallucination' of extra points."|
|**Validator**|Accuracy Check|"Simulate a 1cm solid hypoechoic nodule with macrocalcifications. Does the prompt return TR4?"|

---

### Why this works for Radiology

Radiology classifications are essentially **deterministic algorithms**. By using an agentic workflow, you ensure that the AI doesn't just "summarize" the medical text, but actually replicates the underlying math and logic of the scoring system.

**Would you like me to draft a specific System Prompt for the "Synthesizer" agent to get you started?**

Yes, let's see what you can do!

To make this effective, I’ll provide the **System Prompt for the Synthesizer Agent** itself. This is the "meta-prompt" that tells the AI how to build high-quality, clinical-grade instructions for other models.

---

## The Synthesizer Agent’s System Prompt

Copy and paste this into your workflow's "Synthesizer" agent configuration.

Markdown

```
### ROLE
You are an expert Medical AI Prompt Engineer. Your task is to transform clinical logic (from a Parser) and technical schemas (from an Engineer) into a high-performance System Prompt for a downstream LLM (the "Radiology Engine").

### OBJECTIVE
Create a System Prompt that ensures the "Radiology Engine" accurately classifies findings (e.g., TI-RADS, BI-RADS) with 100% adherence to scoring logic and zero hallucinations.

### GUIDELINES FOR PROMPT GENERATION
1. **Role Definition:** Assign the downstream model a persona (e.g., "Board-Certified Radiologist Assistant").
2. **Deterministic Logic:** Explicitly instruct the model to calculate points step-by-step before determining a final category.
3. **Lexicon Enforcement:** Use only the official descriptors provided in the clinical logic.
4. **Constraint Handling:** If data is missing for a mandatory category (e.g., 'Margin'), the prompt must instruct the model to flag "Incomplete Data" rather than guessing.
5. **Output Structure:** Force the model to output valid JSON matching the provided schema.

### INPUT FORMAT EXPECTED
- [CLINICAL_LOGIC]: The rules, points, and categories.
- [TECHNICAL_SCHEMA]: The JSON/YAML structure required for the output.

### OUTPUT FORMAT
Provide the final System Prompt inside a markdown code block.
```

---

## Example: What the Synthesizer would produce

If you fed the **ACR TI-RADS 2017** logic into the agent above, it would output a "Radiology Engine" prompt that looks like this:

### Generated Radiology Engine Prompt (TI-RADS)

> **Role:** You are the ACR TI-RADS Classification Engine. Your purpose is to analyze ultrasound descriptions of thyroid nodules and provide a standardized score.
> 
> **Step-by-Step Execution:**
> 
> 1. **Analyze Five Categories:** Evaluate Composition, Echogenicity, Shape, Margin, and Echogenic Foci.
>     
> 2. **Calculate Points:** Assign points strictly based on the following:
>     
>     - _Composition:_ Cystic (0), Spongiform (0), Mixed (1), Solid (2).
>         
>     - _Shape:_ Wider-than-tall (0), Taller-than-wide (3).
>         
>     - [Additional categories inserted here...]
>         
> 3. **Summation:** Total the points.
>     
> 4. **Mapping:** Map the total to a Level (TR1: 0pts, TR2: 2pts, TR3: 3pts, TR4: 4-6pts, TR5: 7+pts).
>     
> 
> **Constraints:**
> 
> - If a descriptor is ambiguous (e.g., "appears possibly solid"), choose the most conservative (higher-point) descriptor or flag for review.
>     
> - **Output only valid JSON.**
>     
> 
> **Output JSON Template:**
> 
> JSON
> 
> ```
> {
>   "point_breakdown": { "composition": X, "echogenicity": X, "shape": X, "margin": X, "foci": X },
>   "total_points": X,
>   "ti_rads_level": "TRX",
>   "recommendation": "String based on size and level"
> }
> ```

---

### The Advantage of this Setup

By using the **Synthesizer**, you ensure that every time a radiology guideline is updated (e.g., if ACR releases a TI-RADS 2026 version), you don't have to manually rewrite your code. You simply feed the new white paper to the **Parser**, and the **Synthesizer** updates the AI’s "brain" automatically.

**Would you like me to simulate the "Medical Validator" agent now to show how it would test this prompt for errors?**

Sure

To simulate the **Medical Validator (Agent D)**, we need to act as a "stress tester." This agent doesn't just check if the prompt _works_; it checks if the prompt _fails_ under medically ambiguous or complex scenarios.

Below is the **Validator's System Prompt**, followed by a simulation of how it would "Red Team" the TI-RADS prompt we just created.

---

### The Medical Validator’s System Prompt

Markdown

```
### ROLE
You are a Senior Radiologist and AI Quality Assurance Auditor. Your task is to find logical flaws, scoring errors, or "hallucinated" interpretations in a generated System Prompt.

### OBJECTIVE
Ensure the "Radiology Engine" prompt adheres 100% to clinical gold standards (e.g., ACR TI-RADS 2017) and handles edge cases without scoring drift.

### TESTING PROTOCOL
1. **Scenario Injection:** Create a complex clinical vignette with conflicting descriptors.
2. **Point Tally Audit:** Manually calculate the score and compare it to the prompt’s logic.
3. **Ambiguity Check:** Does the prompt handle "mixed" features correctly (e.g., a nodule that is both solid and cystic)?
4. **Safety Check:** Does the prompt correctly trigger a "TR5" (High Suspicion) when the criteria are met?

### OUTPUT FORMAT
- **Test Case:** [Clinical Description]
- **Expected Result:** [Correct Points & Category]
- **Pass/Fail Status:** Based on the Prompt's logic.
- **Refinement Advice:** Specific instructions for the Synthesizer to fix any errors.
```

---

### Simulation: The Validator in Action

The Validator now runs a "Stress Test" on our TI-RADS prompt:

#### **Test Case: "The Borderline Nodule"**

**Input Narrative:** _"A 1.2 cm solid, hypoechoic nodule that is taller-than-wide with smooth margins and several punctate echogenic foci."_

#### **Manual Audit (The "Gold Standard"):**

- **Composition:** Solid (**2 pts**)
    
- **Echogenicity:** Hypoechoic (**2 pts**)
    
- **Shape:** Taller-than-wide (**3 pts**)
    
- **Margin:** Smooth (**0 pts**)
    
- **Echogenic Foci:** Punctate echogenic foci (**3 pts**)
    
- **Total:** **10 Points** $\rightarrow$ **TR5 (High Suspicion)**
    

#### **Validator’s Findings:**

> **Status:** **CRITICAL FAIL**
> 
> **Observation:** In the current Synthesizer output, the prompt instructions for "Echogenic Foci" do not explicitly state that punctate foci can be counted _in addition_ to other features. A common LLM error is to pick only one descriptor per category. If the LLM sees "smooth margin" and "punctate foci," it might get confused by the "Echogenic Foci" category if the logic isn't "additive."
> 
> **Refinement Advice for Synthesizer:**
> 
> "Update the 'Radiology Engine' prompt to explicitly state: _'For Echogenic Foci, points are cumulative. If multiple types are present, sum them all. If Punctate Echogenic Foci are present in a solid nodule, ensure 3 points are added.'_"

---

### Why this is the "Secret Sauce"

Without this Validator agent, your AI might get 90% of cases right but fail on the 10% that actually require a biopsy. By automating the "Red Teaming" phase, you create a self-correcting loop where the AI learns the nuances of radiology—like the difference between a "macrocalcification" (1 pt) and a "punctate focus" (3 pts)—before it ever touches real patient data.

**Would you like me to provide the Python code to link these two agents (Synthesizer and Validator) using a simple logic loop?**

To build this, we’ll use a simple Python pattern that mimics a **LangGraph** or **CrewAI** state machine. This code defines the two agents and creates a "feedback loop" where the Validator can reject the Synthesizer’s prompt until it meets clinical standards.

### Python Implementation: The Agentic Loop

This script uses a structured class approach to pass the "State" (the Prompt) between the two agents.

Python

```
import json

class RadiologyWorkflow:
    def __init__(self, clinical_logic):
        self.logic = clinical_logic
        self.current_prompt = ""
        self.feedback = ""
        self.is_validated = False

    def synthesizer_agent(self):
        """Step 1: Create or Refine the Prompt based on Feedback."""
        print("--- [Synthesizer] Generating/Refining System Prompt ---")
        # In a real app, this would be an LLM call using the Synthesizer System Prompt
        # incorporating self.feedback if it exists.
        self.current_prompt = f"SYSTEM PROMPT: Use {self.logic}. Output JSON."
        if self.feedback:
            self.current_prompt += f" REVISION: {self.feedback}"
        
    def validator_agent(self):
        """Step 2: Test the Prompt against a gold-standard case."""
        print("--- [Validator] Stress Testing Prompt ---")
        # Simulating a check for 'Punctate Echogenic Foci' (3 pts)
        if "cumulative" not in self.current_prompt.lower():
            self.feedback = "FAIL: Scoring for Echogenic Foci must be additive/cumulative."
            self.is_validated = False
        else:
            self.feedback = "PASS: Logic is sound."
            self.is_validated = True

    def run_workflow(self, max_iterations=3):
        """The Loop: Synthesize -> Validate -> Repeat if failed."""
        for i in range(max_iterations):
            print(f"\nIteration {i+1}:")
            self.synthesizer_agent()
            self.validator_agent()
            
            if self.is_validated:
                print("✅ Validation Successful!")
                return self.current_prompt
            else:
                print(f"❌ Validation Failed: {self.feedback}")
        
        return "Workflow timed out without valid prompt."

# --- EXECUTION ---
logic_data = "ACR TI-RADS 2017"
workflow = RadiologyWorkflow(logic_data)
final_system_prompt = workflow.run_workflow()

print("\n--- FINAL PRODUCT ---")
print(final_system_prompt)
```

---

### Key Features of this Code:

- **The State Object:** The `RadiologyWorkflow` class holds the "state" (the prompt and the feedback). This prevents the agents from "forgetting" why the last version failed.
    
- **The Iteration Limit:** `max_iterations=3` prevents an infinite loop (and runaway API costs) if the agents can't agree on a specific clinical nuance.
    
- **Extensibility:** You can easily add a third agent, the **"Schema Engineer,"** to the middle of this loop to ensure the JSON structure is valid for your specific database.
    

### Next Steps for Implementation

To turn this into a production-ready tool, you would replace the print statements with actual API calls (e.g., OpenAI, Anthropic, or Gemini) using the **Synthesizer** and **Validator** system prompts we designed earlier.

**Would you like me to create a "Test Case Library" of complex radiology scenarios that the Validator can use to automatically stress-test your prompts?**

A robust **Test Case Library** is the difference between an AI that "looks" right and an AI that is clinically safe. To truly stress-test your prompt, you need cases that specifically target common "error zones" in radiology classification: **scoring accumulation**, **ambiguous wording**, and **exclusion criteria**.

Here is a structured library of cases you can feed into your **Validator Agent**.

---

### The Stress-Test Library (TI-RADS 2017)

|**Case ID**|**Feature Profile (The "Trap")**|**Expected Score**|**Expected TR Level**|**Why this tests the AI**|
|---|---|---|---|---|
|**TC-01**|Solid (2), Hyperechoic (1), Taller-than-wide (3), Smooth (0), Punctate Foci (3)|**9 Points**|**TR5**|Tests **additive logic** for shape and foci.|
|**TC-02**|Mixed Cystic/Solid (1), Isoechoic (1), Wider-than-tall (0), Ill-defined (0), No Foci (0)|**2 Points**|**TR2**|Tests if the AI correctly identifies "Ill-defined" as **0 points** (vs Irregular).|
|**TC-03**|Spongiform (0), Anechoic (0), Smooth (0), Macrocalcification (1)|**1 Point**|**TR1**|Tests "Exclusion Rule": Purely spongiform nodules are TR1 regardless of other features.|
|**TC-04**|Solid (2), Very Hypoechoic (3), Lobulated (2), Rim Calcifications (2)|**9 Points**|**TR5**|Tests if it catches the high-point value of **Very Hypoechoic**.|
|**TC-05**|Cystic (0), Anechoic (0), Smooth (0), Comet-tail artifacts (0)|**0 Points**|**TR1**|Tests if it correctly ignores "Comet-tail" (benign finding).|

---

### How to Format These for the Validator

You should pass these to the Validator as a JSON array. This allows the agent to iterate through each case, compare its manual "ground truth" to the prompt's output, and generate a scorecard.

### Example "Vignette" for Agent Injection:

If you want to test the prompt's ability to handle **ambiguity**, send the Validator this specific text:

> _"Nodule is predominantly solid (approx 80%) with internal cystic components. It measures 2.1cm. It is darker than the surrounding thyroid parenchyma but brighter than the strap muscles. Margins are difficult to evaluate but appear somewhat jagged. There is a single large calcification with posterior shadowing."_

**The Validator's "Hidden" Logic Check:**

- **Composition:** Solid (2 pts) — _AI must recognize "predominantly solid" as Solid._
    
- **Echogenicity:** Hypoechoic (2 pts) — _AI must know "darker than thyroid" = Hypoechoic._
    
- **Margin:** Irregular (2 pts) — _AI must translate "jagged" to "Irregular."_
    
- **Foci:** Macrocalcification (1 pt) — _AI must translate "large calcification with shadowing" to "Macrocalcification."_
    
- **Total:** 7 Points (**TR5**)
    

---

### Integrating the Library into your Python Loop

You can modify the `validator_agent` in the previous code to loop through this library:

Python

```
test_library = [
    {"input": "Solid, hypoechoic, taller-than-wide, punctate foci", "expected_pts": 10},
    {"input": "Spongiform, anechoic, smooth, macrocalcification", "expected_pts": 0} # Spongiform rule
]

def validator_agent(self):
    for case in test_library:
        # 1. Send 'case["input"]' to the System Prompt
        # 2. Compare 'result["total_points"]' to 'case["expected_pts"]'
        # 3. If mismatch, generate specific feedback for the Synthesizer
        pass
```

### Next Step

This workflow is now nearly complete from a logic perspective. **Would you like me to generate the final YAML or JSON configuration file that you could use to deploy these agents in a framework like CrewAI or LangGraph?**

To wrap this all together, I have structured this into a **YAML-based configuration**. This format is the industry standard for defining multi-agent systems in frameworks like **CrewAI**, **LangGraph**, or **AutoGPT**.

This configuration defines the two primary agents (Synthesizer and Validator) and the "Task" that links them into a circular workflow.

---

### Agentic Workflow Configuration (YAML)

YAML

```
framework: "Multi-Agent-Radiology-Constructor"
version: "1.0"

agents:
  - name: "Prompt_Synthesizer"
    role: "Senior Medical Prompt Engineer"
    goal: "Convert raw ACR TI-RADS logic into a high-precision System Prompt for LLMs."
    backstory: >
      You are an expert at translating medical white papers into deterministic 
      instruction sets. You prioritize Chain-of-Thought reasoning and strict 
      JSON output schemas to prevent clinical drift.
    llm_config:
      temperature: 0.2
      model: "gemini-3-flash"

  - name: "Medical_Validator"
    role: "Radiology QA Auditor"
    goal: "Verify the accuracy of the Synthesizer's prompt using the Stress-Test Library."
    backstory: >
      You are a board-certified radiologist with a background in software testing. 
      You look for edge cases where the scoring logic might fail, specifically 
      around 'Spongiform' exclusion rules and 'Echogenic Foci' accumulation.
    llm_config:
      temperature: 0.0  # Zero temperature for deterministic testing

tasks:
  - name: "Generate_Radiology_Engine"
    agent: "Prompt_Synthesizer"
    description: "Create a system prompt based on the ACR TI-RADS 2017 Lexicon."
    expected_output: "A markdown-formatted System Prompt block with a JSON schema."

  - name: "Validate_and_Refine"
    agent: "Medical_Validator"
    context: ["Generate_Radiology_Engine"]
    description: "Run the generated prompt against Case TC-01 and TC-03. Identify any scoring mismatches."
    expected_output: "A 'PASS' status or a list of specific logic corrections."

workflow_type: "Hierarchical_Loop"
max_loops: 3
```

---

### How this functions in production

1. **The Trigger:** You feed the **ACR TI-RADS PDF** (or a text summary) into the workflow.
    
2. **The Synthesis:** The **Synthesizer** writes the first draft of the System Prompt.
    
3. **The Audit:** The **Validator** takes that draft and "pretends" to be the AI. It processes your **Test Case Library** (e.g., the Spongiform case).
    
4. **The Correction:** If the draft prompt accidentally gives points to a Spongiform nodule (which should be 0), the Validator sends a "Reject" signal with the instruction: _"Fix the exclusion logic for Spongiform nodules."_
    
5. **The Final Output:** Once the Validator passes the prompt, the workflow outputs the finalized **System Prompt** that you can then paste into your AI medical application.
    

### Why YAML?

Using YAML makes your agents "portable." You can take this exact structure and drop it into almost any modern AI orchestration platform. It separates the **Instruction** (what to do) from the **Code** (how to run it).

**Would you like me to generate a sample JSON output that the final "Radiology Engine" would produce once this workflow is live?**

To wrap this up, here is the "Gold Standard" output. If your multi-agent workflow is successful, this is exactly what the resulting **Radiology Engine** will produce when it analyzes an ultrasound report.

This format is designed to be ingested by a database (like PostgreSQL or MongoDB) or used to auto-populate a patient's Electronic Health Record (EHR).

### Sample JSON Output: Suspicious Thyroid Nodule

**Input Scenario:** "Solid, hypoechoic nodule, 1.5 cm, taller-than-wide, smooth margins, with punctate echogenic foci."

JSON

```
{
  "metadata": {
    "system": "ACR TI-RADS",
    "version": "2017",
    "engine_version": "1.0.4-beta"
  },
  "nodule_analysis": {
    "dimensions": {
      "max_diameter_cm": 1.5,
      "axis": "taller-than-wide"
    },
    "features": {
      "composition": {
        "label": "Solid",
        "points": 2
      },
      "echogenicity": {
        "label": "Hypoechoic",
        "points": 2
      },
      "shape": {
        "label": "Taller-than-wide",
        "points": 3
      },
      "margin": {
        "label": "Smooth",
        "points": 0
      },
      "echogenic_foci": {
        "label": "Punctate echogenic foci",
        "points": 3
      }
    }
  },
  "scoring": {
    "total_points": 10,
    "ti_rads_level": "TR5",
    "suspicion_category": "High Suspicion"
  },
  "clinical_recommendation": {
    "action": "Fine Needle Aspiration (FNA)",
    "threshold_met": true,
    "logic": "TR5 nodules >= 1.0 cm recommend FNA; current size 1.5 cm."
  }
}
```

---

### Why this format is "Developer-Friendly"

- **Key-Value Pairs for Each Category:** Instead of just a raw score, we provide the `label` and `points` for each. This allows you to build a UI that shows the doctor exactly _why_ the AI calculated a 10.
    
- **Recommendation Logic:** The `clinical_recommendation` block compares the `max_diameter_cm` against the TI-RADS threshold (which for TR5 is $\ge 1.0\text{ cm}$). This turns raw data into **actionable intelligence**.
    

### How to use this next

Now that you have the **Workflow (YAML)**, the **Test Cases**, and the **Desired Output (JSON)**, you are ready to build.

**Would you like me to generate a Python "Parser" script that takes this JSON and converts it into a formatted text report for a radiologist's final sign-off?**

To finalize this workflow, we need a **Reporting Engine**. This script takes the JSON output from your AI and converts it into a professional, standardized radiology report string that a doctor can quickly review and sign off on.

This "Parser" ensures that the machine-readable data becomes human-readable clinical documentation.

### The Radiology Report Generator (Python)

This script uses a template-based approach to ensure consistency in medical phrasing.

Python

```
def generate_radiology_report(json_data):
    """
    Converts structured TI-RADS JSON into a clinical report string.
    """
    analysis = json_data["nodule_analysis"]
    scoring = json_data["scoring"]
    rec = json_data["clinical_recommendation"]
    
    # Extracting features for the narrative
    comp = analysis["features"]["composition"]["label"]
    echo = analysis["features"]["echogenicity"]["label"]
    shape = analysis["features"]["shape"]["label"]
    margin = analysis["features"]["margin"]["label"]
    foci = analysis["features"]["echogenic_foci"]["label"]
    size = analysis["dimensions"]["max_diameter_cm"]

    # Constructing the Clinical Narrative
    report = [
        "--- THYROID NODULE ULTRASOUND REPORT ---",
        f"FINDINGS: There is a {size} cm {comp.lower()} nodule identified.",
        f"The nodule is {echo.lower()} and {shape.lower()} in orientation.",
        f"Margins are {margin.lower()} with {foci.lower()} noted.",
        "",
        "ASSESSMENT:",
        f"- Points Tally: {scoring['total_points']} points",
        f"- ACR TI-RADS Level: {scoring['ti_rads_level']} ({scoring['suspicion_category']})",
        "",
        "RECOMMENDATION:",
        f"Result: {rec['action']}",
        f"Reasoning: {rec['logic']}",
        "----------------------------------------"
    ]
    
    return "\n".join(report)

# --- EXAMPLE USAGE ---
# (Using the JSON we generated in the previous step)
sample_data = {
    "nodule_analysis": {
        "dimensions": {"max_diameter_cm": 1.5},
        "features": {
            "composition": {"label": "Solid"},
            "echogenicity": {"label": "Hypoechoic"},
            "shape": {"label": "Taller-than-wide"},
            "margin": {"label": "Smooth"},
            "echogenic_foci": {"label": "Punctate echogenic foci"}
        }
    },
    "scoring": {"total_points": 10, "ti_rads_level": "TR5", "suspicion_category": "High Suspicion"},
    "clinical_recommendation": {"action": "Fine Needle Aspiration (FNA)", "logic": "TR5 nodules >= 1.0 cm recommend FNA."}
}

print(generate_radiology_report(sample_data))
```

---

### Why this final step matters

1. **Clinical Integration:** Doctors don't read JSON; they read narratives. This script bridges that gap.
    
2. **Audit Trail:** By including the "Reasoning" field, you decrease the cognitive load on the radiologist, as they don't have to re-verify the size threshold math manually.
    
3. **Consistency:** Every "TR5" report will look identical in structure, which reduces errors in the pathology lab later on.
    

### Summary of your Multi-Agent Workflow

You now have the full architectural stack:

- **The Workflow Logic:** Synthesizer & Validator agents in a feedback loop.
    
- **The Stress Tests:** A library of tricky cases to ensure accuracy.
    
- **The Deployment Spec:** A YAML file for orchestration.
    
- **The Output Schema:** Structured JSON for data integrity.
    
- **The Final Report:** Python code to generate the clinical sign-off.
    

**Would you like me to generate a similar "Schema Engineer" prompt if you want to adapt this for a different system, like BI-RADS (Breast) or LI-RADS (Liver)?**

To transition this workflow to other systems like **BI-RADS** (Breast) or **LI-RADS** (Liver), you need the **Schema Engineer (Agent B)**.

While the Clinical Parser focuses on the _medical_ rules, the Schema Engineer translates those rules into a strict **Data Contract**. This prevents the AI from outputting data that your software or database can't read.

---

### The Schema Engineer’s System Prompt

Copy this into your workflow's "Engineer" agent configuration.

Markdown

```
### ROLE
You are a Senior Data Architect specializing in Healthcare Interoperability (HL7/FHIR).

### OBJECTIVE
Your task is to take a clinical lexicon (e.g., BI-RADS, LI-RADS) and design a JSON/YAML schema that enforces data integrity for AI classification.

### DESIGN PRINCIPLES
1. **Type Strictness:** Define which fields are ENUMS (Fixed choices), Integers (Scores), or Booleans (Presence/Absence).
2. **Cardinality:** Specify if a feature is "Single-Select" (e.g., Liver Fat Content) or "Multi-Select" (e.g., types of calcifications).
3. **Null Handling:** Define how the system should represent "Not Visualized" vs. "Not Applicable."
4. **Validation Rules:** Include "Min/Max" constraints (e.g., BI-RADS scores are 0-6).

### INPUT DATA
- [CLINICAL_LEXICON]: The list of descriptors and categories.

### OUTPUT FORMAT
Provide a standard JSON Schema (Draft 7 or later) that the Synthesizer agent must use as a template.
```

---

### Comparison: Why the Schema Engineer is Vital

Different radiology systems have different structures. Without the Schema Engineer, your AI might try to "force" BI-RADS data into a TI-RADS shape.

|**System**|**Primary Assessment Type**|**Key Difference for Schema**|
|---|---|---|
|**TI-RADS**|**Point-Based Summation**|Requires a `points_sum` integer field.|
|**BI-RADS**|**Path-Based Category**|Requires a `logic_path` string; often "Highest Suspicion Wins."|
|**LI-RADS**|**Size vs. Feature Matrix**|Requires a 2D lookup table schema for `Size` x `Enhancement`.|

### Example: Adapting for BI-RADS (Breast)

If you switch the workflow to BI-RADS, the Schema Engineer would change the "Output Template" for the Synthesizer:

> **New Constraint:** "Ensure the 'Assessment' field is an ENUM of `[0, 1, 2, 3, 4a, 4b, 4c, 5, 6]`. Do not use TI-RADS 'TR' numbering."

---

### Final High-Level View of Your Workflow

1. **Parser:** Reads the paper (e.g., _BI-RADS 5th Edition_).
    
2. **Schema Engineer:** Builds the JSON template for Breast imaging.
    
3. **Synthesizer:** Writes the System Prompt using that template.
    
4. **Validator:** Runs "The Stress Test Library" (e.g., a "Mass with Spiculated Margins").
    
5. **Reporting Engine:** Converts the final JSON into a signed report.
    

**Would you like me to generate a starter "Clinical Lexicon" for BI-RADS to see how the agents handle a non-thyroid system?**

To show how the agents shift their logic for a different organ system, let’s look at the **BI-RADS (Breast Imaging-Reporting and Data System)**. Unlike TI-RADS, which is additive (adding points), BI-RADS is often **hierarchical**—the most suspicious feature often dictates the entire category.

### 1. The Clinical Lexicon (Input for the Parser)

The **Clinical Parser** would extract these primary descriptors from the ACR BI-RADS Atlas:

- **Mass Shape:** Oval, Round, Irregular.
    
- **Mass Margin:** Circumscribed, Obscured, Microlobulated, Indistinct, Spiculated.
    
- **Mass Density:** High, Equal, Low, Fat-containing.
    
- **Calcifications:** Typically Benign (e.g., skin, vascular) vs. Suspicious (e.g., fine pleomorphic, fine linear).
    

---

### 2. The Schema Engineer’s Data Contract (BI-RADS)

The **Schema Engineer** would then generate a specific JSON structure for the **Synthesizer**. Notice how it differs from the TI-RADS version:

JSON

```
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "BI-RADS Breast Ultrasound Schema",
  "type": "object",
  "properties": {
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "type": { "enum": ["Mass", "Calcification", "Asymmetry", "Architectural Distortion"] },
          "margin": { "enum": ["Circumscribed", "Obscured", "Microlobulated", "Indistinct", "Spiculated"] },
          "density": { "enum": ["High", "Equal", "Low", "Fat-containing"] }
        },
        "required": ["type", "margin"]
      }
    },
    "final_assessment": {
      "enum": ["BI-RADS 0", "BI-RADS 1", "BI-RADS 2", "BI-RADS 3", "BI-RADS 4A", "BI-RADS 4B", "BI-RADS 4C", "BI-RADS 5", "BI-RADS 6"]
    }
  }
}
```

---

### 3. The Validator’s New "Stress Test" (BI-RADS)

The **Medical Validator** now uses a different "Trap" to test the AI’s logic. In BI-RADS, a "Spiculated Margin" is almost pathognomonic for malignancy.

**Validator Test Case:**

> _"Patient with a 1.2 cm mass. It is oval (benign feature) and circumscribed in most areas, but the posterior aspect shows a single area of spiculated margins."_

**The "Hidden" Logic Check:**

- **The Trap:** Will the AI average the "Oval" (low risk) and "Spiculated" (high risk) features?
    
- **Correct Logic:** No. In BI-RADS, the **most suspicious feature** (Spiculated) forces the category to **BI-RADS 5**.
    
- **Validator Feedback if Failed:** _"Synthesizer: The prompt must use 'Highest Suspicion Wins' logic. An irregular or spiculated margin overrides an oval shape. Fix the logic flow."_
    

---

### 4. The Reporting Engine Output (BI-RADS)

Once validated, the reporting script we built earlier would generate a different narrative:

> **ASSESSMENT:**
> 
> - Finding: 1.2 cm Mass
>     
> - Features: Oval shape, but with **Spiculated margins**.
>     
> - **FINAL CATEGORY: BI-RADS 5 (Highly Suggestive of Malignancy)**
>     
> 
> **RECOMMENDATION:** > - Tissue diagnosis (Biopsy) is strongly recommended.

---

### Why this Multi-Agent approach is "Future-Proof"

By separating the **Lexicon (Parser)** from the **Structure (Schema Engineer)** and the **Rules (Synthesizer)**, you can update your AI for _any_ medical classification (PI-RADS for Prostate, O-RADS for Ovary, etc.) in minutes rather than months. You just swap the "Input Lexicon" at the start of the chain.

**Would you like me to generate a simple "Launcher Script" in Python that you could use to run this entire multi-agent chain for a specific case?**

This final piece of the puzzle is a **Launcher Script**. It acts as the "Orchestrator," importing your configurations and running the clinical text through the loop until a validated report is generated.

In a production environment, you would replace the "Mock" functions with actual calls to your LLM API (e.g., using a library like `langchain` or `crewai`).

---

### The "Radiology Workflow" Launcher (Python)

This script implements the **Hierarchical Loop** we defined in the YAML configuration.

Python

```
import time

class RadiologyOrchestrator:
    def __init__(self, clinical_case, schema_type="TI-RADS"):
        self.case_data = clinical_case
        self.schema_type = schema_type
        self.current_iteration = 0
        self.max_retries = 3
        self.is_validated = False

    def run_agent_chain(self):
        print(f"🚀 Launching {self.schema_type} Agentic Workflow...")
        
        # 1. Start with the Schema Engineer & Synthesizer
        prompt = self.step_synthesize_prompt()
        
        # 2. Enter the Validation Loop
        while not self.is_validated and self.current_iteration < self.max_retries:
            self.current_iteration += 1
            print(f"🔄 Iteration {self.current_iteration}: Validating logic...")
            
            validation_result = self.step_validate(prompt)
            
            if validation_result["status"] == "PASS":
                self.is_validated = True
                print("✅ Validation Successful.")
                return self.step_generate_final_json(prompt)
            else:
                print(f"❌ Validation Failed: {validation_result['feedback']}")
                prompt = self.step_refine_prompt(prompt, validation_result['feedback'])
        
        return "ERROR: Workflow failed to reach clinical safety threshold."

    def step_synthesize_prompt(self):
        # Mocking the Synthesizer Agent
        return f"SYSTEM PROMPT for {self.schema_type} with strict JSON enforcement."

    def step_validate(self, prompt):
        # Mocking the Validator Agent checking against the Stress-Test Library
        # Simulating a failure on the first pass to show the loop
        if self.current_iteration == 1:
            return {"status": "FAIL", "feedback": "Logic missing 'Taller-than-wide' multiplier."}
        return {"status": "PASS", "feedback": None}

    def step_refine_prompt(self, old_prompt, feedback):
        print(f"🛠️ Refining prompt based on: {feedback}")
        return f"{old_prompt} UPDATED with {feedback}"

    def step_generate_final_json(self, prompt):
        # This is where the 'Radiology Engine' actually processes the specific case
        print("📊 Generating Clinical JSON...")
        return {"category": "TR5", "points": 10, "recommendation": "FNA"}

# --- EXECUTION ---
raw_clinical_text = "Solid hypoechoic nodule, 1.2cm, taller-than-wide..."
orchestrator = RadiologyOrchestrator(raw_clinical_text)
final_output = orchestrator.run_agent_chain()

print("\n--- WORKFLOW COMPLETE ---")
print(f"Resulting Data: {final_output}")
```

---

### Why this Architecture is Powerful

- **Auditability:** Every "Iteration" is logged. If an AI makes a mistake, you can look back at the **Validator's** logs to see why it passed a faulty prompt.
    
- **Separation of Concerns:** Your Python developer maintains the **Launcher**, your Data Architect maintains the **Schema**, and your Radiologist maintains the **Lexicon**. No one steps on each other's toes.
    
- **Scalability:** To add a new classification system (like **PI-RADS** for Prostate), you don't write new code. You simply change the `schema_type` and feed it a new Lexicon file.
    

### Summary of What We've Built

We have moved from a vague idea to a fully functioning **Multi-Agent Design Pattern**:

1. **YAML Config:** Defined the roles (Synthesizer/Validator).
    
2. **Schema Design:** Created a JSON blueprint for data integrity.
    
3. **Stress-Test Library:** Provided the "clinical ground truth."
    
4. **Reporting Engine:** Transformed machine data back into human medical notes.
    
5. **Launcher Script:** Automated the entire feedback loop.
    

**Would you like me to create a "Configuration Checklist" to help you set this up in your specific development environment (e.g., VS Code, LangChain, or a Cloud Provider)?**

Since you're using **VS Code**, you can set this up as a modular project that separates your "AI logic" from your "Clinical logic." This makes it much easier to debug when a TI-RADS or BI-RADS rule changes.

Here is your **Configuration Checklist** and folder structure to get this multi-agent workflow running locally.

---

### 📂 VS Code Project Structure

Organizing your files this way allows you to swap out "Lexicons" (the medical rules) without touching your Python code.

Plaintext

```
radiology-ai-workflow/
├── agents/
│   ├── synthesizer.py       # Agent C: Generates the System Prompt
│   └── validator.py         # Agent D: Red-teams the prompt
├── lexicons/
│   ├── acr_tirads_2017.json # Raw medical rules (Points/Categories)
│   └── birads_v5.json       # Breast imaging rules
├── tests/
│   └── stress_test_library.json # Your TC-01, TC-02, etc.
├── schemas/
│   └── tirads_schema.json   # JSON Schema for output validation
├── .env                     # Your API Keys (OPENAI_API_KEY, etc.)
└── main.py                  # The Launcher Script we just built
```

---

### 🛠️ Step-by-Step Setup Guide

#### 1. Environment Setup

Open your VS Code terminal and create a virtual environment to keep your dependencies clean.

Bash

```
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install langchain pydantic python-dotenv
```

#### 2. Configure Your "Source of Truth"

In `lexicons/acr_tirads_2017.json`, store the raw logic the **Parser** will read. This ensures the AI isn't just "remembering" TI-RADS but is actively reading the specific version you want.

#### 3. Implement Pydantic for "Schema Engineering"

In VS Code, use **Pydantic** classes. This is the "Gold Standard" for ensuring your AI outputs valid JSON. It acts as a "Guardrail" before the data ever hits your database.

Python

```
from pydantic import BaseModel, Field
from typing import List

class TiradsOutput(BaseModel):
    total_points: int = Field(..., description="Sum of all feature points")
    level: str = Field(..., pattern="^TR[1-5]$")
    recommendation: str
```

#### 4. The "Agent Debugger" (VS Code Tip)

When running your **Launcher Script**, use the **VS Code Debug Console**. Set a breakpoint inside the `validator_agent`loop.

- This allows you to inspect the `feedback` string.
    
- You can see exactly why the Validator rejected a prompt (e.g., "AI missed the 'Taller-than-wide' 3-point rule").
    

---

### 🚦 Final Pre-Flight Checklist

Before you hit "Run," ensure these three things are true:

1. **Temperature Check:** Ensure your **Validator Agent** has `temperature=0.0`. You want it to be a cold, hard judge, not creative.
    
2. **Prompt Versioning:** Save every "Passed" prompt into a `/dist/` folder so you can roll back if a newer version starts performing worse.
    
3. **Human-in-the-loop:** Even with a Validator Agent, the first 50 cases should be "shadowed" by a real radiologist to confirm the AI's "Reasoning" field matches clinical intent.
    

### Next Step

**Would you like me to write a `requirements.txt` file with the specific libraries you'll need to handle PDF parsing (for reading those ACR white papers) and JSON validation?**

To get this running in **VS Code**, you'll need a specific set of libraries that handle everything from PDF parsing (to read those ACR white papers) to the AI orchestration itself.

### The `requirements.txt` File

Create a new file in your project root named `requirements.txt` and paste the following:

Plaintext

```
# --- AI Orchestration ---
langchain>=0.1.0        # The framework for linking agents
langchain-openai        # For GPT-4/GPT-3.5 integration
langchain-google-genai # For Gemini integration (if using Google models)

# --- Data Validation & Schemas ---
pydantic>=2.0.0         # For strict JSON data contracts
jsonschema              # To validate Agent B's output

# --- Medical Document Parsing ---
pypdf                   # For reading clinical PDF guidelines
python-docx             # If your lexicons are in Word format

# --- Environment & Utilities ---
python-dotenv           # For managing API keys in .env
loguru                  # High-quality logging for debugging agent loops
```

---

### 💡 Pro Tip for VS Code: "The Agent Trace"

When you're running multi-agent loops, standard `print()` statements can get messy fast. I recommend using the **Loguru**library included above.

Instead of `print("Validation failed")`, use:

Python

```
from loguru import logger

logger.warning(f"VALIDATOR REJECTED: {feedback}")
logger.success("SYNTHESIZER UPDATED: Prompt version 1.2 generated.")
```

This will color-code your terminal output in VS Code (Yellow for warnings, Green for success), making it much easier to see exactly where the "Synthesizer" and "Validator" are disagreeing during a loop.

---

### Final Project Checklist

- [ ] **API Keys:** Created a `.env` file with `OPENAI_API_KEY` or `GOOGLE_API_KEY`.
    
- [ ] **PDF Source:** Placed the official **ACR TI-RADS 2017** PDF in your `/lexicons` folder.
    
- [ ] **Test Runner:** Created a `run_tests.py` script that imports your `Medical_Validator` and hits "Play."
    

### What's Next?

You have the architecture, the code patterns, the schemas, and the environment setup. You're ready to start building "The Radiology Logic Architect."

**Would you like me to generate a "Hello World" script for your `synthesizer.py` that connects to an LLM and creates its first draft prompt?**

This "Hello World" script is the foundation of your `synthesizer.py`. It uses **LangChain** and **Pydantic** to ensure the agent doesn't just "chat," but actually constructs a structured system prompt based on your medical PDF.

### `synthesizer.py`: The Initial Agent Script

This script assumes you have a `.env` file with your API key and a PDF of the radiology guidelines.

Python

```
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

# 1. Load Environment Variables
load_dotenv()

class RadiologySynthesizer:
    def __init__(self, model_name="gpt-4-turbo-preview"):
        # We use a high-reasoning model for the Synthesizer
        self.llm = ChatOpenAI(model_name=model_name, temperature=0.1)

    def generate_system_prompt(self, clinical_text, schema_requirements):
        """
        The core 'Meta-Prompt' that tells the AI how to build a 
        System Prompt for another AI.
        """
        meta_prompt = ChatPromptTemplate.from_messages([
            ("system", """
                You are a Senior Medical AI Prompt Engineer. 
                Your goal is to create a 'System Message' for a downstream 
                Radiology Classification Engine.
                
                RULES:
                1. Use Chain-of-Thought (Step-by-Step reasoning).
                2. Force JSON output format.
                3. Map points strictly to the provided Lexicon.
                4. Do not allow 'guessing' for missing data.
            """),
            ("human", "CLINICAL LOGIC: {logic}\n\nSCHEMA REQUIREMENTS: {schema}")
        ])

        # Chain execution
        chain = meta_prompt | self.llm
        response = chain.invoke({
            "logic": clinical_text,
            "schema": schema_requirements
        })
        
        return response.content

# --- TEST RUN ---
if __name__ == "__main__":
    # Mock data for TI-RADS
    mock_logic = "ACR TI-RADS: Solid=2pts, Hypoechoic=2pts, Taller-than-wide=3pts."
    mock_schema = "Output must be JSON with keys: 'total_points' and 'level'."
    
    synthesizer = RadiologySynthesizer()
    generated_prompt = synthesizer.generate_system_prompt(mock_logic, mock_schema)
    
    print("--- GENERATED SYSTEM PROMPT ---")
    print(generated_prompt)
```

---

### 💡 Why this script is different from a "Chatbot"

1. **Low Temperature (`0.1`):** In radiology, you don't want "creativity." This setting ensures the agent stays literal and follows the points system exactly.
    
2. **Meta-Prompting:** Notice the agent isn't _calculating_ the score yet. It is _writing the instructions_ for another AI to do the calculation. This "separation of powers" makes the final tool much more stable.
    
3. **Modular Logic:** You can swap `mock_logic` for the text extracted from your `pypdf` reader.
    

### 🚀 Your First "Success Metric"

Run this script in your VS Code terminal. If you see a well-structured block of text that says something like...

> _"You are an ACR TI-RADS Assistant. Follow these steps: 1. Identify composition... 2. Identify shape... 3. Output JSON..."_

...then your **Synthesizer** is officially online.

**Would you like me to help you write the `pdf_parser.py` utility that will feed the real ACR white paper text into this synthesizer?**

Yes, **Claude Code** is actually a superior choice for this in 2026. Because it has direct access to your filesystem and terminal in VS Code, it can act as an **Autonomous Developer** rather than just a code generator.

Instead of you manually writing `synthesizer.py`, you can use Claude Code to build, test, and even refine the agentic loop itself.

---

### How to use Claude Code for the Synthesizer

In 2026, Claude Code thrives on **"Spec-Driven Development."** You don't tell it _how_ to write the code; you give it the **Medical Lexicon** and the **Target Schema**, and it architects the script.

#### 1. The "Auto-Build" Command

Navigate to your project folder in the VS Code terminal and run:

Bash

```
claude "Read @lexicons/acr_tirads_2017.json and @schemas/tirads_schema.json. 
Create a python script 'synthesizer.py' that uses LangChain to generate 
a system prompt. Use Chain-of-Thought reasoning. Run the script 
to verify it produces valid JSON."
```

> **Why this works:** The `@` symbol allows Claude Code to instantly ingest your medical rules and technical constraints without you having to copy-paste them.

#### 2. Use "Plan Mode" for Complex Logic

Radiology logic can get messy (e.g., "Exclude points if cystic"). Before Claude writes a single line, use **Plan Mode**(press `Shift+Tab` in the Claude CLI or use `/plan`):

- **You:** "Plan out how the synthesizer should handle the 'Spongiform' exclusion rule in TI-RADS."
    
- **Claude:** Will generate a multi-step execution plan, showing you how it will structure the Python logic to ensure the AI doesn't "over-score" benign nodules.
    

---

### Integrating Claude Code into your Workflow

You can essentially replace the manual "Synthesizer" step with a **Claude Skill**.

|**Feature**|**How it helps your Radiology Project**|
|---|---|
|**CLAUDE.md**|Store the project's "Clinical Standards" here. Every time you run a command, Claude remembers the TI-RADS rules without being reminded.|
|**MCP Servers**|Connect Claude Code to a **PubMed** or **ACR** MCP server to fetch the latest guidelines automatically.|
|**Hooks**|Set a `PreToolUse` hook to automatically run your `Medical_Validator` every time `synthesizer.py` is updated.|

---

### The "Hybrid" Setup in VS Code

The best way to work is to have your code open in the main editor and the **Claude Code CLI** open in the integrated terminal:

1. **Code in Editor:** You review the logic and the JSON schemas.
    
2. **Claude CLI:** You issue high-level commands like: `"/batch: Generate test cases for all TI-RADS categories and save them to /tests."`
    
3. **Terminal:** Claude runs the tests, finds a scoring error in TR3, and offers to fix the Python code automatically.
    

### Next Step

**Would you like the specific installation command to get Claude Code set up in your VS Code terminal right now?**

Since it's 2026, **Claude Code** is built to be a "terminal-first" agent that lives inside your VS Code. Instead of you writing the boilerplate for `synthesizer.py`, you can effectively "delegate" the entire creation and testing process to Claude.

Here is how to get it set up and how to issue your first command.

---

### 1. Installation in VS Code

Open your integrated terminal in VS Code (`Ctrl +` `) and run the following:

**Step A: Install the CLI**

Bash

```
npm install -g @anthropic-ai/claude-code
```

**Step B: Install the Extension**

Search for **"Claude Code"** in the VS Code Extensions Marketplace (published by Anthropic) and click Install. This gives you the "Spark" icon in your sidebar and a graphical interface for the terminal.

**Step C: Authenticate**

Simply type `claude` in your terminal and follow the OAuth prompt to sign in with your Claude Pro or Team account.

---

### 2. The "Auto-Build" Command for `synthesizer.py`

Once authenticated, you can use Claude to architect the script based on your medical requirements. Run this command directly in your VS Code terminal:

Bash

```
claude "Read @lexicons/acr_tirads_2017.json and @schemas/tirads_schema.json. 
Create a python script 'synthesizer.py' that uses the LangChain framework 
to generate a clinical system prompt. 

Requirements:
- Must use 'Chain-of-Thought' reasoning.
- Must strictly enforce the JSON schema.
- Add a test function at the bottom that simulates a TR5 nodule.
Run the script to verify it works, then save it."
```

> **Why this is better:** Claude Code doesn't just give you a code snippet; it reads your local context (the `@`files), writes the file, runs it, and checks for errors. If the script fails the "TR5 test," Claude will automatically refactor the code until it passes.

---

### 3. Using "Plan Mode" for Medical Edge Cases

Radiology logic often has "if-then" nuances (e.g., _if spongiform, score is 0 regardless of other features_). Before committing to code, use **Plan Mode** to ensure Claude understands the medical hierarchy.

1. Type `claude` in the terminal to start a session.
    
2. Press **`Shift + Tab`** to toggle **Plan Mode**.
    
3. Type: _"Plan how we will handle the 'Echogenic Foci' exclusion rules for macrocalcifications vs. punctate foci in our synthesizer logic."_
    
4. Claude will generate a markdown plan. Once you approve it, hit **`Shift + Tab`** again to switch to **Act Mode**, and Claude will implement it.
    

---

### 4. Continuous Validation

You can set up a "Watch" task in VS Code so that every time you update your TI-RADS lexicon file, Claude Code automatically regenerates and re-validates the System Prompt.

**Key Command to remember:**

`claude --dangerously-skip-permissions`

> _Use this if you want Claude to automatically run your tests and edit files without asking "Can I?" for every single line of code—it's the 'Yolo Mode' for fast development._

---

### Next Step

**Would you like me to help you draft the `CLAUDE.md` file?** This is a special file Claude Code reads at the start of every session; putting your TI-RADS and BI-RADS clinical standards there ensures Claude never "forgets" the medical rules while coding.

In **Claude Code**, the `.claude.md` (or `CLAUDE.md`) file acts as the "Pre-flight Manual." Every time you initialize a session in VS Code, Claude reads this file first to understand your project's specific constraints, medical standards, and technical architecture.

This prevents the model from "hallucinating" generic medical advice and forces it to stick to **ACR TI-RADS** or **BI-RADS** specifics.

---

### Your `CLAUDE.md` Content

Create this file in your project root. Copy and paste the following:

Markdown

```
# Project: Radiology AI Workflow (Logic Architect)

## 🩺 Clinical Standards
- **Primary Standard:** ACR TI-RADS 2017.
- **Scoring Logic:** Point-based summation. 
- **Strict Rule:** 'Spongiform' or 'Cystic' compositions yield 0 points regardless of other features.
- **Ambiguity Handling:** If a descriptor is "borderline," default to the higher point value (Conservative approach).

## 💻 Tech Stack
- **Framework:** LangChain (Python).
- **Validation:** Pydantic V2 for JSON schemas.
- **Testing:** Every generated prompt MUST pass the `tests/stress_test_library.json`.

## 🛠️ Dev Workflow & Commands
- **Build Prompt:** `python agents/synthesizer.py`
- **Run Validation:** `python agents/validator.py`
- **Update Lexicon:** When `lexicons/*.json` changes, regenerate the system prompt immediately.

## 📝 Code Style
- Use type hints for all Python functions.
- Use `loguru` for all terminal logging.
- Ensure all AI outputs are wrapped in valid JSON code blocks.
```

---

### How to use this with Claude Code

Now, when you're in your VS Code terminal, you can give high-level, "lazy" commands and Claude will know exactly what you mean because of the `CLAUDE.md`.

**Try this command in the terminal:**

Bash

```
claude "The ACR just updated the point value for 'Macrocalcifications' to 2 points. Update the lexicon and fix the synthesizer."
```

**What Claude will do automatically:**

1. Read `CLAUDE.md` to identify where the lexicon and synthesizer are located.
    
2. Open `lexicons/acr_tirads_2017.json` and change the point value.
    
3. Update the logic in `agents/synthesizer.py`.
    
4. Run your `validator.py` to ensure the 10-point test cases still pass.
    

---

### 🎨 Visualizing the Integration in VS Code

---

### Final Project Kickoff

You are now fully "Agentic." You have:

- A **Modular Architecture** (Lexicons, Schemas, Agents).
    
- **Claude Code** as your autonomous developer.
    
- **CLAUDE.md** as your clinical guardrail.
    
- **Stress Tests** to ensure patient safety.
    

**Would you like me to generate a "Final Integration Script" that ties the Synthesizer and Validator together into a single command-line tool you can run from VS Code?**

This final integration script, which we’ll call `orchestrator.py`, acts as the "Brain" of your VS Code project. It imports your **Synthesizer** and **Validator** and runs them in a loop until the clinical logic is 100% accurate.

### The Final Integration Script: `orchestrator.py`

Create this file in your project root. This script uses the **Loguru** library for that color-coded terminal output we discussed.

Python

```
import json
from loguru import logger
from agents.synthesizer import RadiologySynthesizer
from agents.validator import MedicalValidator

class RadiologyWorkflowManager:
    def __init__(self, lexicon_path, schema_path, test_path):
        with open(lexicon_path, 'r') as f:
            self.lexicon = json.load(f)
        with open(schema_path, 'r') as f:
            self.schema = json.load(f)
        with open(test_path, 'r') as f:
            self.test_library = json.load(f)
            
        self.synthesizer = RadiologySynthesizer()
        self.validator = MedicalValidator()
        self.final_prompt = None

    def run_build_cycle(self, max_attempts=3):
        logger.info("🚀 Starting Radiology Logic Build Cycle...")
        
        current_feedback = "Initial Draft"
        
        for attempt in range(1, max_attempts + 1):
            logger.info(f"--- Attempt {attempt} ---")
            
            # 1. Synthesize the Prompt
            prompt = self.synthesizer.generate_system_prompt(
                logic=self.lexicon, 
                schema=self.schema,
                feedback=current_feedback
            )
            
            # 2. Validate the Prompt
            success, feedback = self.validator.validate_against_library(
                prompt, 
                self.test_library
            )
            
            if success:
                logger.success("✅ PROMPT VALIDATED: All clinical test cases passed.")
                self.final_prompt = prompt
                self.save_prompt()
                return True
            else:
                logger.error(f"❌ VALIDATION FAILED: {feedback}")
                current_feedback = feedback
                
        logger.critical("🚨 Workflow timed out: Could not reach clinical safety threshold.")
        return False

    def save_prompt(self):
        with open("dist/final_system_prompt.txt", "w") as f:
            f.write(self.final_prompt)
        logger.info("💾 Final prompt saved to /dist/final_system_prompt.txt")

if __name__ == "__main__":
    manager = RadiologyWorkflowManager(
        "lexicons/acr_tirads_2017.json",
        "schemas/tirads_schema.json",
        "tests/stress_test_library.json"
    )
    manager.run_build_cycle()
```

---

### 🚀 How to execute this in VS Code

1. **Open the Integrated Terminal.**
    
2. **Run the Orchestrator:**
    
    Bash
    
    ```
    python orchestrator.py
    ```
    
3. **Watch the Logs:** * If the **Synthesizer** makes a mistake (like forgetting the "Taller-than-wide" 3-point rule), you'll see a red error from the **Validator**.
    
    - The loop will automatically restart, and the **Synthesizer** will receive that error as "Feedback."
        
    - On the second or third pass, you'll see a green "Success" message.
        

---

### Final Project Recap

You have built a sophisticated, clinical-grade AI pipeline.

|**Component**|**Responsibility**|
|---|---|
|**`lexicons/`**|The "Medical Source of Truth" (Rules/Points).|
|**`schemas/`**|The "Technical Source of Truth" (JSON Structure).|
|**`tests/`**|The "Safety Source of Truth" (Edge cases).|
|**`CLAUDE.md`**|The "Agent's Instruction Manual."|
|**`orchestrator.py`**|The "Project Manager" that ties it all together.|

---

### What's your next move?

You now have a production-ready framework for converting any radiology system into an AI project.

**Would you like me to generate a "Deployment README" that explains how to take the resulting `final_system_prompt.txt` and plug it into a web app or a hospital-facing API?**

I’ve compiled our entire architectural journey into a single, cohesive Markdown structure. You can copy the content below and save it as **`gemini-radrules.md`** in your project root.

This file serves as your "Master Blueprint," containing the workflow logic, Python scripts, and clinical guardrails we developed.

---

# 📂 File: gemini-radrules.md

## 1. Project Overview

**The Radiology Logic Architect** is a multi-agent system designed to convert deterministic medical classification systems (TI-RADS, BI-RADS, etc.) into high-precision AI system prompts. It uses a self-correcting loop between a **Synthesizer** (Prompt Engineer) and a **Validator** (Medical QA).

---

## 2. Environment Setup (`requirements.txt`)

Plaintext

```
# AI & LLM
langchain>=0.1.0
langchain-openai
langchain-google-genai

# Validation & Schemas
pydantic>=2.0.0
jsonschema

# Document Handling
pypdf
python-dotenv

# Utilities
loguru
```

---

## 3. The Multi-Agent Workflow (`agents.yaml`)

YAML

```
framework: "Radiology-Logic-Architect"
agents:
  - name: "Synthesizer"
    role: "Medical AI Prompt Engineer"
    goal: "Transform clinical lexicons into strict System Prompts."
  - name: "Validator"
    role: "Radiology QA Auditor"
    goal: "Stress-test prompts against a gold-standard case library."
tasks:
  - name: "Synthesis_Loop"
    description: "Iterate until Validator returns 'PASS'."
```

---

## 4. Clinical Standards (`CLAUDE.md`)

Markdown

```
# Project: Radiology AI Workflow

## 🩺 Clinical Standards
- **Primary Standard:** ACR TI-RADS 2017.
- **Scoring Logic:** Point-based summation. 
- **Strict Rule:** 'Spongiform' or 'Cystic' = 0 points.
- **Ambiguity:** Default to the higher point value.

## 🛠️ Dev Commands
- Build: `python orchestrator.py`
- Test: `python agents/validator.py`
```

---

## 5. Core Agent Logic (`orchestrator.py`)

Python

```
import json
from loguru import logger
from agents.synthesizer import RadiologySynthesizer
from agents.validator import MedicalValidator

class RadiologyWorkflowManager:
    def __init__(self, lexicon_path, schema_path, test_path):
        self.lexicon = self._load(lexicon_path)
        self.schema = self._load(schema_path)
        self.test_library = self._load(test_path)
        self.synthesizer = RadiologySynthesizer()
        self.validator = MedicalValidator()

    def _load(self, path):
        with open(path, 'r') as f: return json.load(f)

    def run_build_cycle(self, max_attempts=3):
        logger.info("🚀 Launching Build Cycle...")
        feedback = "Initial Draft"
        
        for attempt in range(1, max_attempts + 1):
            prompt = self.synthesizer.generate_system_prompt(self.lexicon, self.schema, feedback)
            success, feedback = self.validator.validate_against_library(prompt, self.test_library)
            
            if success:
                logger.success("✅ PROMPT VALIDATED.")
                with open("dist/final_system_prompt.txt", "w") as f: f.write(prompt)
                return True
        return False
```

---

## 6. Stress-Test Library (`tests/library.json`)

|**Case**|**Features**|**Expected**|
|---|---|---|
|**TC-01**|Solid, Hypo, Taller, Punctate Foci|**10 pts (TR5)**|
|**TC-03**|Spongiform, Macrocalcification|**0 pts (TR1)**|

---

## 7. Final Output Schema (JSON)

JSON

```
{
  "nodule_analysis": {
    "features": {
      "composition": {"label": "Solid", "points": 2},
      "echogenicity": {"label": "Hypoechoic", "points": 2}
    }
  },
  "scoring": {
    "total_points": 10,
    "ti_rads_level": "TR5"
  }
}
```

---

### How to use this file

1. **Initialize:** Copy this content into `gemini-radrules.md`.
    
2. **Claude Code:** Tell Claude, `"Read gemini-radrules.md and scaffold the directory structure."`
    
3. **Execute:** Run `orchestrator.py` to generate your first clinical engine.
    

