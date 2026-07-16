# AI Contract Helper - Comparison Table Output

Run: 2026-07-16 20:36:49 UTC

### contract_A_standard.txt

**Fast-tracked.** Zero changes detected against the standard template. No human review needed, this is the Track 1 zero-touch path.

### contract_B_known_changes.txt

| # | Change | Known / New | Playbook source | Suggested response | Confidence | Needs human review |
|---|--------|--------------|------------------|---------------------|------------|---------------------|
| 1 | by, and construed in accordance with, the laws of England and Wales, and the Par...  ->  by, and construed in accordance with, the laws of the State of New York, and the... | KNOWN | PB-01 | Accept New York or Delaware law as an alternative if the counterparty is a US entity with no UK presence. Otherwise counter-propose England and Wales, or as a fallback, offer a neutral jurisdiction such as Ireland. | 90 | no |
| 2 | Either Party may terminate this Agreement upon thirty (30) days' written notice ...  ->  Either Party may terminate this Agreement upon sixty (60) days' written notice t... | KNOWN | PB-02 | Accept up to 90 days' notice. Notice period changes alone carry no material risk and can be approved without escalation. | 97 | no |

**Overall: all changes are known playbook items.**  Still routed to Legal to click Approve, nothing auto-sends.

### contract_C_novel_change.txt

| # | Change | Known / New | Playbook source | Suggested response | Confidence | Needs human review |
|---|--------|--------------|------------------|---------------------|------------|---------------------|
| 1 | 10. ENTIRE AGREEMENT...  ->  10. INDEMNITY Notwithstanding any other provision of this Agreement, NorthGate s... | NEW | - | - | 3 | YES |

**Overall: sent to Legal for human review** (at least one row is new or low-confidence).
