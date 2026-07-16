#!/usr/bin/env python3
"""
Plain-text diff engine. No AI involved anywhere in this file.

This is the "cannot hallucinate" safety layer from the design: it uses Python's
standard-library difflib to do a deterministic, byte-level comparison between a
contract and the standard template. It reports exactly what changed and nothing
else. The output of this module is what gets handed to the classification step.
"""

import difflib
import sys
from pathlib import Path


def load_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def detect_changes(template_path: Path, contract_path: Path) -> list[dict]:
    """
    Compare contract_path against template_path line by line and return a list
    of changed segments. Each segment records the old text (from the template)
    and the new text (from the contract) plus the line numbers involved.
    """
    template_lines = load_lines(template_path)
    contract_lines = load_lines(contract_path)

    matcher = difflib.SequenceMatcher(a=template_lines, b=contract_lines, autojunk=False)
    changes = []

    for tag, a_start, a_end, b_start, b_end in matcher.get_opcodes():
        if tag == "equal":
            continue
        changes.append({
            "type": tag,  # "replace", "delete", "insert"
            "template_lines": f"{a_start + 1}-{a_end}" if a_end > a_start else f"{a_start + 1}",
            "contract_lines": f"{b_start + 1}-{b_end}" if b_end > b_start else f"{b_start + 1}",
            "old_text": "\n".join(template_lines[a_start:a_end]).strip(),
            "new_text": "\n".join(contract_lines[b_start:b_end]).strip(),
        })

    return changes


def main():
    if len(sys.argv) != 3:
        print("Usage: diff_engine.py <template.txt> <contract.txt>", file=sys.stderr)
        sys.exit(1)

    template_path = Path(sys.argv[1])
    contract_path = Path(sys.argv[2])
    changes = detect_changes(template_path, contract_path)

    if not changes:
        print(f"No changes detected. {contract_path.name} matches the template exactly.")
    else:
        print(f"{len(changes)} change(s) detected in {contract_path.name}:\n")
        for i, c in enumerate(changes, 1):
            print(f"--- Change {i} ({c['type']}, template line {c['template_lines']} / contract line {c['contract_lines']}) ---")
            print(f"  WAS: {c['old_text']}")
            print(f"  NOW: {c['new_text']}")
            print()


if __name__ == "__main__":
    main()
