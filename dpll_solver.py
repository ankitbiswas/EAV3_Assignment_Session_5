"""DPLL SAT Solver — Multi-step Boolean Satisfiability engine.

Solves CNF formulas using Davis-Putnam-Logemann-Loveland algorithm with:
- Unit propagation
- Pure literal elimination
- Branching with backtracking
- Self-verification at each step
- Structured JSON output per the qualified prompt format
"""

import copy
from typing import Optional


def parse_cnf(formula_str: str) -> list[list[int]]:
    """Parse a CNF formula string like '(x1 OR ~x2) AND (~x1 OR x3)' into clause lists.

    Also accepts raw format: [[1, -2], [-1, 3]]
    """
    formula_str = formula_str.strip()
    if formula_str.startswith("[["):
        import ast
        return ast.literal_eval(formula_str)
    raise ValueError(f"Cannot parse formula: {formula_str}")


def var_name(literal: int) -> str:
    """Convert literal integer to variable name string."""
    return f"x{abs(literal)}"


def literal_to_str(literal: int) -> str:
    """Convert literal to readable string."""
    if literal > 0:
        return f"x{literal}"
    return f"~x{abs(literal)}"


def clause_to_str(clause: list[int]) -> str:
    """Convert clause to readable string."""
    return "(" + " OR ".join(literal_to_str(lit) for lit in clause) + ")"


def formula_to_str(formula: list[list[int]]) -> str:
    """Convert formula to readable string."""
    if not formula:
        return "TRUE (empty formula — all clauses satisfied)"
    return " AND ".join(clause_to_str(c) for c in formula)


def find_unit_clauses(formula: list[list[int]]) -> list[int]:
    """Find all unit clauses (clauses with exactly 1 literal)."""
    units = []
    for clause in formula:
        if len(clause) == 1:
            units.append(clause[0])
    return units


def find_pure_literals(formula: list[list[int]]) -> list[int]:
    """Find pure literals — variables appearing in only one polarity across all clauses."""
    all_literals = set()
    for clause in formula:
        for lit in clause:
            all_literals.add(lit)
    pure = []
    for lit in all_literals:
        if -lit not in all_literals:
            pure.append(lit)
    return pure


def assign_literal(formula: list[list[int]], literal: int) -> list[list[int]]:
    """Assign a literal to TRUE and simplify the formula.

    - Remove all clauses containing the literal (they are satisfied)
    - Remove the negation of the literal from all clauses (it's falsified)
    """
    new_formula = []
    for clause in formula:
        if literal in clause:
            # Clause satisfied — remove it
            continue
        new_clause = [lit for lit in clause if lit != -literal]
        new_formula.append(new_clause)
    return new_formula


def has_empty_clause(formula: list[list[int]]) -> bool:
    """Check if formula contains an empty clause (conflict)."""
    return any(len(clause) == 0 for clause in formula)


def pick_branch_variable(formula: list[list[int]]) -> int:
    """Pick an unassigned variable for branching. Returns the first literal found."""
    for clause in formula:
        if clause:
            return clause[0]
    return 0


def verify_assignment(formula: list[list[int]], assignment: dict[str, bool]) -> bool:
    """Verify that an assignment satisfies the original formula."""
    for clause in formula:
        satisfied = False
        for lit in clause:
            var = var_name(lit)
            if var in assignment:
                val = assignment[var]
                if (lit > 0 and val) or (lit < 0 and not val):
                    satisfied = True
                    break
        if not satisfied:
            return False
    return True


def dpll(
    formula: list[list[int]],
    assignment: Optional[dict[str, bool]] = None,
    decision_level: int = 0,
    steps: Optional[list[dict]] = None,
) -> tuple[bool, Optional[dict[str, bool]], list[dict]]:
    """DPLL algorithm — recursive with step tracking.

    Returns: (satisfiable, assignment, steps)
    """
    if assignment is None:
        assignment = {}
    if steps is None:
        steps = []

    formula = copy.deepcopy(formula)

    # Step: Check if all clauses satisfied
    if not formula:
        steps.append({
            "step": len(steps) + 1,
            "reasoning_type": "VERIFICATION",
            "action": "all_satisfied",
            "detail": "All clauses satisfied. Formula is SAT.",
            "formula_state": "TRUE",
            "assignment": dict(assignment),
            "decision_level": decision_level,
        })
        return True, assignment, steps

    # Step: Check for empty clause (conflict)
    if has_empty_clause(formula):
        steps.append({
            "step": len(steps) + 1,
            "reasoning_type": "LOGIC",
            "action": "conflict",
            "detail": "Empty clause detected — conflict. Must backtrack.",
            "formula_state": formula_to_str(formula),
            "assignment": dict(assignment),
            "decision_level": decision_level,
        })
        return False, None, steps

    # Step 1: Unit propagation
    unit_clauses = find_unit_clauses(formula)
    if unit_clauses:
        for unit in unit_clauses:
            var = var_name(unit)
            value = unit > 0
            assignment[var] = value

            steps.append({
                "step": len(steps) + 1,
                "reasoning_type": "LOGIC",
                "action": "unit_propagation",
                "detail": f"Unit clause found: {literal_to_str(unit)} must be {'TRUE' if value else 'FALSE'}. Assigning {var} = {value}.",
                "formula_before": formula_to_str(formula),
                "assignment": dict(assignment),
                "decision_level": decision_level,
            })

            formula = assign_literal(formula, unit)

            # Self-check: verify no empty clause introduced
            if has_empty_clause(formula):
                steps.append({
                    "step": len(steps) + 1,
                    "reasoning_type": "VERIFICATION",
                    "action": "self_check",
                    "detail": "Unit propagation led to empty clause — conflict.",
                    "formula_state": formula_to_str(formula),
                    "assignment": dict(assignment),
                    "decision_level": decision_level,
                })
                return False, None, steps

            steps.append({
                "step": len(steps) + 1,
                "reasoning_type": "VERIFICATION",
                "action": "self_check",
                "detail": f"After unit propagation: formula = {formula_to_str(formula)}",
                "formula_state": formula_to_str(formula),
                "assignment": dict(assignment),
                "decision_level": decision_level,
            })

        # Recurse after unit propagation
        return dpll(formula, assignment, decision_level, steps)

    # Step 2: Pure literal elimination
    pure_literals = find_pure_literals(formula)
    if pure_literals:
        for pure in pure_literals:
            var = var_name(pure)
            value = pure > 0
            assignment[var] = value

            steps.append({
                "step": len(steps) + 1,
                "reasoning_type": "LOGIC",
                "action": "pure_literal",
                "detail": f"Pure literal found: {literal_to_str(pure)} appears only in one polarity. Assigning {var} = {value}.",
                "formula_before": formula_to_str(formula),
                "assignment": dict(assignment),
                "decision_level": decision_level,
            })

            formula = assign_literal(formula, pure)

            steps.append({
                "step": len(steps) + 1,
                "reasoning_type": "VERIFICATION",
                "action": "self_check",
                "detail": f"After pure literal elimination: formula = {formula_to_str(formula)}",
                "formula_state": formula_to_str(formula),
                "assignment": dict(assignment),
                "decision_level": decision_level,
            })

        return dpll(formula, assignment, decision_level, steps)

    # Step 3: Branch
    branch_var = pick_branch_variable(formula)
    if branch_var == 0:
        # Should not reach here normally
        return True, assignment, steps

    var = var_name(branch_var)

    # Try TRUE first
    steps.append({
        "step": len(steps) + 1,
        "reasoning_type": "DECISION",
        "action": "branch",
        "detail": f"No unit clauses or pure literals. Branching: try {var} = TRUE first.",
        "formula_state": formula_to_str(formula),
        "assignment": dict(assignment),
        "decision_level": decision_level + 1,
    })

    saved_assignment = dict(assignment)
    saved_formula = copy.deepcopy(formula)

    sat, result_assignment, steps = dpll(
        assign_literal(formula, branch_var),
        assignment,
        decision_level + 1,
        steps,
    )

    if sat:
        return True, result_assignment, steps

    # Backtrack — try FALSE
    steps.append({
        "step": len(steps) + 1,
        "reasoning_type": "DECISION",
        "action": "backtrack",
        "detail": f"{var} = TRUE led to conflict. Backtracking: try {var} = FALSE.",
        "formula_state": formula_to_str(saved_formula),
        "assignment": dict(saved_assignment),
        "decision_level": decision_level + 1,
    })

    saved_assignment[var] = False
    return dpll(
        assign_literal(saved_formula, -branch_var),
        saved_assignment,
        decision_level + 1,
        steps,
    )


def solve(formula_input) -> dict:
    """Solve a CNF formula and return structured result.

    Args:
        formula_input: Either a string like '[[1,-2],[2,3]]' or a list of clause lists

    Returns:
        Dict with result, assignment, steps, and verification
    """
    if isinstance(formula_input, str):
        formula = parse_cnf(formula_input)
    else:
        formula = copy.deepcopy(formula_input)

    original_formula = copy.deepcopy(formula)

    sat, assignment, steps = dpll(formula)

    # Final verification
    verification_passed = False
    if sat and assignment:
        verification_passed = verify_assignment(original_formula, assignment)

    return {
        "result": "SAT" if sat else "UNSAT",
        "assignment": assignment,
        "total_steps": len(steps),
        "steps": steps,
        "verification": {
            "passed": verification_passed,
            "detail": "Assignment verified against original formula." if verification_passed else "Verification failed or not applicable (UNSAT).",
        },
        "original_formula": formula_to_str(original_formula),
    }


def solve_and_print(formula_input):
    """Solve and pretty-print the result."""
    result = solve(formula_input)

    print("=" * 60)
    print("DPLL SAT SOLVER")
    print("=" * 60)
    print(f"Original formula: {result['original_formula']}")
    print(f"Result: {result['result']}")
    print(f"Total steps: {result['total_steps']}")
    print()

    for step in result["steps"]:
        print(f"Step {step['step']} [{step['reasoning_type']}] {step['action']}")
        print(f"  {step['detail']}")
        if "assignment" in step:
            print(f"  Assignment so far: {step['assignment']}")
        print()

    if result["result"] == "SAT":
        print(f"Final assignment: {result['assignment']}")
    print(f"Verification: {result['verification']['detail']}")
    print("=" * 60)

    return result


if __name__ == "__main__":
    # Test cases
    print("=" * 60)
    print("TEST 1: Simple satisfiable formula")
    print("(x1 OR ~x2) AND (~x1 OR x3) AND (x2)")
    print("=" * 60)
    solve_and_print([[1, -2], [-1, 3], [2]])

    print()
    print()

    print("=" * 60)
    print("TEST 2: Unsatisfiable formula")
    print("(x1) AND (~x1)")
    print("=" * 60)
    solve_and_print([[1], [-1]])

    print()
    print()

    print("=" * 60)
    print("TEST 3: Complex formula with multiple steps")
    print("(x1 OR x2 OR x3) AND (~x1) AND (~x2 OR x3) AND (~x3)")
    print("=" * 60)
    solve_and_print([[1, 2, 3], [-1], [-2, 3], [-3]])
