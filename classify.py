#!/usr/bin/env python3
"""
Real LLM classification step.

Takes a single change (already detected by diff_engine.py, which does NOT use
AI) and asks Claude whether it matches a known Legal Playbook entry. This is
the only AI step in the pipeline. It is deliberately scoped to one narrow
decision (known vs new, plus a confidence score) rather than being trusted to
draft or send anything.

This calls the Anthropic API directly (a genuine LLM call, not a hardcoded
rule or a stub), using an API key loaded from a local `.env` file (never
committed to git, see .gitignore) or, when deployed, from the hosting
platform's own secrets manager. If the API call fails, or the model's reply
cannot be parsed as the requested JSON shape, this always fails safe: the
change is marked "new" / escalate-to-human with confidence 0, never silently
marked as "known".
"""

import json
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()
client = Anthropic()  # reads the ANTHROPIC_API_KEY environment variable automatically
MODEL = "claude-sonnet-5"

CLASSIFY_INSTRUCTIONS = """You are checking a single change made to a legal contract against a company's \
Legal Playbook of pre-approved, previously-seen change types. A separate, non-AI plain-text diff tool has \
already found this exact change; your only job is to classify it.

CHANGE DETECTED:
- Original (template) text: {old_text!r}
- New (contract) text: {new_text!r}

LEGAL PLAYBOOK (JSON, the only entries you are allowed to match against):
{playbook_json}

Decide whether this change matches ONE playbook entry (a "known" ask) or does not clearly match any \
entry (a "new" ask that must be escalated to a human lawyer).

Respond with ONLY a single JSON object, no markdown code fences, no extra commentary, in exactly this shape:
{{"match": "known" or "new", "playbook_id": "<id from the playbook, or null>", "suggested_response": "<the playbook entry's standard_response, or null>", "confidence": <integer 0-100>, "reasoning": "<one short sentence>"}}

Rules:
- Bias toward caution: if you are not highly confident it matches a playbook entry, mark it "new" and keep confidence low. A false "known" is worse than an unnecessary escalation to a human.
- Only ever return a playbook_id that is actually listed above. Never invent one.
- A change that is the same category of thing as a playbook entry but goes further, or in the opposite direction (for example the playbook allows a liability cap but the change removes any cap), does NOT match and must be "new".
"""


def classify_change(change: dict, playbook: dict) -> dict:
    prompt = CLASSIFY_INSTRUCTIONS.format(
        old_text=change["old_text"],
        new_text=change["new_text"],
        playbook_json=json.dumps(playbook["entries"], indent=2),
    )

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        return _fail_safe(f"Anthropic API call failed: {e}")

    raw_answer = response.content[0].text.strip()

    # Strip markdown fences if the model added them despite instructions.
    if raw_answer.startswith("```"):
        raw_answer = raw_answer.strip("`")
        if raw_answer.lower().startswith("json"):
            raw_answer = raw_answer[4:]
        raw_answer = raw_answer.strip()

    try:
        parsed = json.loads(raw_answer)
        match = parsed.get("match")
        if match not in ("known", "new"):
            return _fail_safe(f"model returned unexpected match value: {parsed!r}")
        valid_ids = {e["id"] for e in playbook["entries"]}
        playbook_id = parsed.get("playbook_id")
        if match == "known" and playbook_id not in valid_ids:
            return _fail_safe(f"model claimed a known match to a nonexistent playbook id: {playbook_id!r}")
        return {
            "match": match,
            "playbook_id": playbook_id,
            "suggested_response": parsed.get("suggested_response"),
            "confidence": parsed.get("confidence", 0),
            "reasoning": parsed.get("reasoning", ""),
            "raw_model_output": raw_answer,
        }
    except json.JSONDecodeError as e:
        return _fail_safe(f"model reply was not valid JSON: {e}. Raw reply: {raw_answer[:300]}")


def _fail_safe(reason: str) -> dict:
    """Anything that goes wrong escalates to a human. Never guess 'known'."""
    return {
        "match": "new",
        "playbook_id": None,
        "suggested_response": None,
        "confidence": 0,
        "reasoning": f"ESCALATED (fail-safe): {reason}",
        "raw_model_output": None,
    }


def main():
    import sys
    if len(sys.argv) != 2:
        print("Usage: classify.py <path to a single-change JSON file>", file=sys.stderr)
        sys.exit(1)

    change = json.loads(Path(sys.argv[1]).read_text())
    playbook = json.loads(Path(__file__).parent.joinpath("legal_playbook.json").read_text())
    print(json.dumps(classify_change(change, playbook), indent=2))


if __name__ == "__main__":
    main()
