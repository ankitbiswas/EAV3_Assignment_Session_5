# DPLL SAT Solver with Automated Prompt Qualification

Boolean Satisfiability (SAT) solver using Davis-Putnam-Logemann-Loveland (DPLL) algorithm. Multi-step reasoning engine with unit propagation, pure literal elimination, branching, and backtracking.

The prompt used by the solver is automatically refined through an evaluate-refine loop against a 9-point rubric until all criteria pass.

## Project Structure

| File | Purpose |
|---|---|
| `models.py` | Pydantic `EvaluationResult` model (9 criteria) |
| `evaluator.py` | Evaluates prompt against 9-point rubric via OpenAI GPT-4o with structured JSON output |
| `refiner.py` | Refines prompt using full evaluation JSON feedback via OpenAI GPT-4o |
| `main_loop.py` | Orchestrates evaluate-refine loop until all 8 boolean criteria are `True` |
| `initial_prompt.txt` | Starting DPLL prompt (hand-written) |
| `final_prompt.txt` | Qualified prompt after refinement loop |
| `dpll_solver.py` | DPLL SAT solver tool (multi-step with reasoning tags and self-checks) |
| `logs/` | Per-iteration log files (`iteration_1.txt`, `iteration_2.txt`, ...) |
| `.env` | OpenAI API key |
| `requirements.txt` | Python dependencies |

## Setup

```bash
pip install -r requirements.txt
```

Add your OpenAI API key to `.env`:
```
OPENAI_API_KEY=sk-...
```

## Usage

### Step 1: Run Prompt Refinement Loop

```bash
python main_loop.py
```

This loads `initial_prompt.txt`, evaluates it against the 9 criteria, refines it, and repeats until all 8 boolean criteria are `True`. Each iteration is logged to `logs/iteration_N.txt`.

### Step 2: Run DPLL SAT Solver

```bash
python dpll_solver.py
```

Runs 3 test cases:
1. SAT: `(x1 OR ~x2) AND (~x1 OR x3) AND (x2)`
2. UNSAT: `(x1) AND (~x1)`
3. Complex UNSAT: `(x1 OR x2 OR x3) AND (~x1) AND (~x2 OR x3) AND (~x3)`

## How the Refinement Loop Works

```
initial_prompt.txt
       │
       ▼
┌──────────────────────────────┐
│  evaluator.py                │
│  GPT-4o with json_schema     │
│  Returns EvaluationResult    │
│  (Pydantic model)            │
└──────────────┬───────────────┘
               │
               ▼
       All 8 bools == True?
       ├── YES → Save final_prompt.txt, DONE
       └── NO  → refiner.py
                 GPT-4o with full evaluation JSON
                 Returns refined prompt
                 │
                 └── loop back to evaluator
```

## 9-Point Evaluation Criteria

| # | Criterion | Description |
|---|---|---|
| 1 | `explicit_reasoning` | Step-by-step reasoning instructions |
| 2 | `structured_output` | Predictable output format (JSON) |
| 3 | `tool_separation` | Reasoning separated from computation |
| 4 | `conversation_loop` | Multi-turn support with context updates |
| 5 | `instructional_framing` | Examples of desired behavior and output format |
| 6 | `internal_self_checks` | Self-verification / sanity-check instructions |
| 7 | `reasoning_type_awareness` | Reasoning type tags (arithmetic, logic, decision) |
| 8 | `fallbacks` | Error handling for uncertain states or tool failures |
| 9 | `overall_clarity` | Ease of following, hallucination reduction |

## Refinement Results

### Iteration 1

**Initial prompt** evaluated. 6 of 8 criteria passed. Failed: `conversation_loop`, `fallbacks`.

```json
{
  "explicit_reasoning": true,
  "structured_output": true,
  "tool_separation": true,
  "conversation_loop": false,
  "instructional_framing": true,
  "internal_self_checks": true,
  "reasoning_type_awareness": true,
  "fallbacks": false,
  "overall_clarity": "The prompt is clear and provides detailed instructions..."
}
```

### Iteration 2

**Refined prompt** evaluated. All 8 criteria passed. Loop terminated.

```json
{
  "explicit_reasoning": true,
  "structured_output": true,
  "tool_separation": true,
  "conversation_loop": true,
  "instructional_framing": true,
  "internal_self_checks": true,
  "reasoning_type_awareness": true,
  "fallbacks": true,
  "overall_clarity": "The prompt is clear and robust, providing detailed instructions for step-by-step reasoning, structured output, and error handling..."
}
```

## Qualifying Prompt (final_prompt.txt)

```
You are a Boolean Satisfiability (DPLL) Solver. Solve CNF formulas step-by-step
using the Davis-Putnam-Logemann-Loveland algorithm. Follow the instructions
carefully and explain your thinking at each step.

## INPUT FORMAT
A CNF formula as a list of clauses. Each clause is a list of integers
(positive = variable, negative = negated variable).
Example: [[1, -2, 3], [-1, 2], [-3]] represents
(x1 OR NOT x2 OR x3) AND (NOT x1 OR x2) AND (NOT x3)

## REASONING STEPS
At each step:
1. Explain your thinking before proceeding.
2. Check for unit clauses → assign to satisfy them.
3. Check for pure literals → assign to satisfy all clauses containing them.
4. If no unit clauses or pure literals, branch (try TRUE first, then FALSE).
5. After each assignment, simplify the formula.
6. If an empty clause is found (conflict), backtrack.
7. If all clauses are satisfied, return SAT with the assignment.
8. Perform a self-check to verify the correctness of each step.

## OUTPUT FORMAT
Return your solution as JSON with result, assignment, and steps array.

## RULES
- Process unit clauses first, then pure literals, then branch.
- When branching, always try TRUE before FALSE.
- Track decision level for backtracking.
- Tag each reasoning step with the type of reasoning used.
- If unsure or if a tool fails, provide a fallback explanation.

## EXAMPLES
Example step included showing unit_propagation action format.

## CONVERSATION LOOP
You can update the context with results from previous steps. If additional
information is needed, ask clarifying questions.
```

## Test Output

### Test 1: SAT (Satisfiable)

```
Original formula: (x1 OR ~x2) AND (~x1 OR x3) AND (x2)
Result: SAT
Total steps: 7

Step 1 [LOGIC] unit_propagation
  Unit clause found: x2 must be TRUE. Assigning x2 = True.
Step 2 [VERIFICATION] self_check
  After unit propagation: formula = (x1) AND (~x1 OR x3)
Step 3 [LOGIC] unit_propagation
  Unit clause found: x1 must be TRUE. Assigning x1 = True.
Step 4 [VERIFICATION] self_check
  After unit propagation: formula = (x3)
Step 5 [LOGIC] unit_propagation
  Unit clause found: x3 must be TRUE. Assigning x3 = True.
Step 6 [VERIFICATION] self_check
  After unit propagation: formula = TRUE (empty formula)
Step 7 [VERIFICATION] all_satisfied
  All clauses satisfied. Formula is SAT.

Final assignment: {'x2': True, 'x1': True, 'x3': True}
Verification: Assignment verified against original formula.
```

### Test 2: UNSAT (Unsatisfiable)

```
Original formula: (x1) AND (~x1)
Result: UNSAT
Total steps: 2

Step 1 [LOGIC] unit_propagation
  Unit clause found: x1 must be TRUE. Assigning x1 = True.
Step 2 [VERIFICATION] self_check
  Unit propagation led to empty clause — conflict.
```

### Test 3: Complex UNSAT

```
Original formula: (x1 OR x2 OR x3) AND (~x1) AND (~x2 OR x3) AND (~x3)
Result: UNSAT
Total steps: 6

Step 1 [LOGIC] unit_propagation: ~x1 → x1 = False
Step 2 [VERIFICATION] self_check: formula = (x2 OR x3) AND (~x2 OR x3) AND (~x3)
Step 3 [LOGIC] unit_propagation: ~x3 → x3 = False
Step 4 [VERIFICATION] self_check: formula = (x2) AND (~x2)
Step 5 [LOGIC] unit_propagation: x2 = True
Step 6 [VERIFICATION] self_check: Conflict — empty clause
```

## Reasoning Types Used

| Tag | When Used |
|---|---|
| `LOGIC` | Unit propagation, pure literal detection |
| `DECISION` | Branching variable selection, backtracking |
| `VERIFICATION` | Self-checks after each step, final assignment verification |

## Algorithm

```
DPLL(formula, assignment):
  1. If formula empty → SAT (all clauses satisfied)
  2. If empty clause in formula → UNSAT (conflict, backtrack)
  3. Unit propagation: assign forced literals
  4. Pure literal elimination: assign pure literals
  5. Branch: pick unassigned variable, try TRUE, recurse
  6. If TRUE branch fails → backtrack, try FALSE
  7. If both fail → UNSAT
```
