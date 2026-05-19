"""Prompt Refinement Loop.

Loads initial prompt → evaluates against 9 criteria → refines using feedback → repeats
until all 8 boolean criteria are True.
"""

import os
import json
from datetime import datetime

from dotenv import load_dotenv

from models import EvaluationResult
from evaluator import evaluate_prompt
from refiner import refine_prompt

load_dotenv()

MAX_ITERATIONS = 10
INITIAL_PROMPT_PATH = "initial_prompt.txt"
FINAL_PROMPT_PATH = "final_prompt.txt"
LOGS_DIR = "logs"


def all_criteria_met(result: EvaluationResult) -> bool:
    return (
        result.explicit_reasoning
        and result.structured_output
        and result.tool_separation
        and result.conversation_loop
        and result.instructional_framing
        and result.internal_self_checks
        and result.reasoning_type_awareness
        and result.fallbacks
    )


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not set in .env file")
        return

    # Create logs directory
    os.makedirs(LOGS_DIR, exist_ok=True)

    # Load initial prompt
    with open(INITIAL_PROMPT_PATH, "r", encoding="utf-8") as f:
        current_prompt = f.read()

    print(f"=== Prompt Refinement Loop ===")
    print(f"Initial prompt loaded from: {INITIAL_PROMPT_PATH}")
    print(f"Max iterations: {MAX_ITERATIONS}")
    print()

    iteration = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1
        print(f"--- Iteration {iteration} ---")

        # Evaluate
        print("  Evaluating...")
        result = evaluate_prompt(current_prompt, api_key)
        print(f"  Result: {result.model_dump_json(indent=2)}")

        # Build log entry
        log_entry = {
            "iteration": iteration,
            "timestamp": datetime.now().isoformat(),
            "prompt": current_prompt,
            "evaluation": result.model_dump(),
        }

        # Write iteration log to logs/iteration_N.txt
        log_path = os.path.join(LOGS_DIR, f"iteration_{iteration}.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"Iteration: {iteration}\n")
            f.write(f"Timestamp: {log_entry['timestamp']}\n")
            f.write(f"{'=' * 60}\n")
            f.write("PROMPT:\n")
            f.write(f"{'=' * 60}\n")
            f.write(current_prompt + "\n\n")
            f.write(f"{'=' * 60}\n")
            f.write("EVALUATION:\n")
            f.write(f"{'=' * 60}\n")
            f.write(json.dumps(log_entry["evaluation"], indent=2, ensure_ascii=False) + "\n")
        print(f"  Log saved to: {log_path}")

        # Check termination
        if all_criteria_met(result):
            print()
            print(f"ALL CRITERIA MET at iteration {iteration}!")
            print(f"Overall clarity: {result.overall_clarity}")
            break

        # Refine
        print("  Refining...")
        current_prompt = refine_prompt(current_prompt, result, api_key)
        print(f"  Refined prompt length: {len(current_prompt)} chars")
        print()

    else:
        print(f"WARNING: Reached max iterations ({MAX_ITERATIONS}) without meeting all criteria.")

    # Save final prompt
    with open(FINAL_PROMPT_PATH, "w", encoding="utf-8") as f:
        f.write(current_prompt)
    print(f"Final prompt saved to: {FINAL_PROMPT_PATH}")


if __name__ == "__main__":
    main()
