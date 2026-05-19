import json
import os
from openai import OpenAI
from models import EvaluationResult

REFINER_SYSTEM_PROMPT = """You are a Prompt Refinement Assistant.

You will receive:
1. A prompt that was evaluated against 9 criteria for structured reasoning
2. The evaluation results as a JSON object showing which criteria passed (true) and which failed (false)

Your job: Rewrite the prompt so that ALL 9 criteria become true. Keep the original purpose and domain of the prompt intact.

CRITICAL RULES for the refined prompt:
1. Explicit Reasoning Instructions: MUST tell the model to reason step-by-step. Include "explain your thinking" or "think before you answer".
2. Structured Output Format: MUST enforce a predictable output format (JSON). Output must be easy to parse.
3. Separation of Reasoning and Tools: MUST separate reasoning steps from computation/tool-use steps. Be clear when to calculate, when to verify, when to reason.
4. Conversation Loop Support: MUST support multi-turn interaction. Include a way to update context with results from previous steps.
5. Instructional Framing: MUST include examples of desired behavior. Define exactly how responses should look.
6. Internal Self-Checks: MUST instruct the model to self-verify or sanity-check intermediate steps.
7. Reasoning Type Awareness: MUST encourage the model to tag or identify the type of reasoning used (e.g., arithmetic, logic, lookup, decision).
8. Error Handling or Fallbacks: MUST specify what to do if an answer is uncertain, a tool fails, or the model is unsure.
9. Overall Clarity: MUST be easy to follow and likely to reduce hallucination and drift.

Return ONLY the refined prompt text. No markdown fences, no explanations, no JSON wrapper. Just the raw prompt text."""


def refine_prompt(current_prompt: str, evaluation: EvaluationResult, api_key: str | None = None) -> str:
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set in environment or .env file")

    client = OpenAI(api_key=api_key)

    # Unpack full Pydantic model as JSON for the refiner
    evaluation_json = evaluation.model_dump_json(indent=2)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": REFINER_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"CURRENT PROMPT:\n\n{current_prompt}\n\n"
                    f"EVALUATION RESULT (JSON):\n{evaluation_json}\n\n"
                    f"Refine this prompt to fix ALL failed criteria (those with value false). "
                    f"Return only the refined prompt text."
                ),
            },
        ],
        temperature=0.3,
    )

    refined = response.choices[0].message.content.strip()

    # Strip markdown fences if present
    if refined.startswith("```"):
        refined = refined.split("\n", 1)[1]
        if refined.endswith("```"):
            refined = refined[:-3]
        refined = refined.strip()

    return refined
