#!/usr/bin/env python3
"""
Orchestrator: runs the full Track 2 pipeline against every dummy contract and
produces the comparison table Legal would actually see.

Pipeline per contract:
  1. diff_engine.detect_changes()  -> plain-text diff, no AI, cannot hallucinate
  2. classify.classify_change()    -> one real Claude call per detected change
  3. build a comparison table: change | known/new | suggested response | confidence | source

Contracts with zero detected changes are fast-tracked (Track 1 behaviour: a
signed template with no redlines never needs a human to open it). Contracts
with any change go to the table, and any row that is "new" or low-confidence
forces the whole contract to require human review before anything is sent.

This script performs no external actions (no e-signature, no Slack, no email).
It only reads local files and prints/saves the resulting table, matching the
"a person always decides" safety rule from the design.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from diff_engine import detect_changes
from classify import classify_change

BASE_DIR = Path(__file__).parent
CONTRACTS_DIR = BASE_DIR / "dummy_contracts"
TEMPLATE = CONTRACTS_DIR / "template_mutual_nda.txt"
PLAYBOOK_PATH = BASE_DIR / "legal_playbook.json"
OUTPUT_DIR = BASE_DIR / "output"

CONFIDENCE_ESCALATION_THRESHOLD = 70


def run_contract(contract_path: Path, playbook: dict) -> dict:
    changes = detect_changes(TEMPLATE, contract_path)

    if not changes:
        return {
            "contract": contract_path.name,
            "fast_tracked": True,
            "rows": [],
            "needs_human_review": False,
        }

    rows = []
    for change in changes:
        classification = classify_change(change, playbook)
        needs_review = (
            classification["match"] == "new"
            or classification["confidence"] < CONFIDENCE_ESCALATION_THRESHOLD
        )
        rows.append({
            "change_summary": f"{change['old_text'][:80]}...  ->  {change['new_text'][:80]}...",
            "old_text": change["old_text"],
            "new_text": change["new_text"],
            "match": classification["match"],
            "playbook_source": classification["playbook_id"],
            "suggested_response": classification["suggested_response"],
            "confidence": classification["confidence"],
            "reasoning": classification["reasoning"],
            "needs_human_review": needs_review,
        })

    return {
        "contract": contract_path.name,
        "fast_tracked": False,
        "rows": rows,
        "needs_human_review": any(r["needs_human_review"] for r in rows),
    }


def render_markdown_table(result: dict) -> str:
    if result["fast_tracked"]:
        return (
            f"### {result['contract']}\n\n"
            f"**Fast-tracked.** Zero changes detected against the standard template. "
            f"No human review needed, this is the Track 1 zero-touch path.\n"
        )

    lines = [
        f"### {result['contract']}",
        "",
        "| # | Change | Known / New | Playbook source | Suggested response | Confidence | Needs human review |",
        "|---|--------|--------------|------------------|---------------------|------------|---------------------|",
    ]
    for i, row in enumerate(result["rows"], 1):
        change_display = row["change_summary"].replace("|", "\\|").replace("\n", " ")
        response_display = (row["suggested_response"] or "-").replace("|", "\\|")
        lines.append(
            f"| {i} | {change_display} | {row['match'].upper()} | {row['playbook_source'] or '-'} | "
            f"{response_display} | {row['confidence']} | {'YES' if row['needs_human_review'] else 'no'} |"
        )
    lines.append("")
    if result["needs_human_review"]:
        lines.append("**Overall: sent to Legal for human review** (at least one row is new or low-confidence).")
    else:
        lines.append("**Overall: all changes are known playbook items.**  Still routed to Legal to click Approve, nothing auto-sends.")
    lines.append("")
    return "\n".join(lines)


def main():
    playbook = json.loads(PLAYBOOK_PATH.read_text())
    OUTPUT_DIR.mkdir(exist_ok=True)

    contracts = sorted(CONTRACTS_DIR.glob("contract_*.txt"))
    if not contracts:
        print("No dummy contracts found.", file=sys.stderr)
        sys.exit(1)

    run_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"AI Contract Helper - Track 2 demo run\nStarted: {run_timestamp}\n")
    print(f"Template: {TEMPLATE.name}")
    print(f"Playbook: {PLAYBOOK_PATH.name} ({len(playbook['entries'])} entries)")
    print(f"Contracts to process: {[c.name for c in contracts]}\n")
    print("=" * 78)

    all_results = []
    for contract_path in contracts:
        print(f"\nProcessing {contract_path.name} ...")
        result = run_contract(contract_path, playbook)
        all_results.append(result)
        print(render_markdown_table(result))
        print("-" * 78)

    # Save machine-readable output
    (OUTPUT_DIR / "comparison_results.json").write_text(json.dumps(all_results, indent=2))

    # Save human-readable markdown report
    md_report = [f"# AI Contract Helper - Comparison Table Output\n", f"Run: {run_timestamp}\n"]
    for result in all_results:
        md_report.append(render_markdown_table(result))
    (OUTPUT_DIR / "comparison_table.md").write_text("\n".join(md_report))

    print(f"\nSaved: {OUTPUT_DIR / 'comparison_results.json'}")
    print(f"Saved: {OUTPUT_DIR / 'comparison_table.md'}")
    print(f"\nFinished: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")


if __name__ == "__main__":
    main()
