# AI Contract Helper: working demo

**Read the proposal first: [Proposal.md](Proposal.md)**

Live app: https://ai-contract-demo-coco.streamlit.app/
Source: https://github.com/cocockt/ai_contract_helper

This is a small, real, end-to-end prototype of the two-track idea described in
[Proposal.md](Proposal.md): automate the standard NDA path, and for anything
with redlines, use a deterministic diff plus a real LLM call to sort known
changes from new ones, so Legal only spends their attention on the 20% that
actually needs it.

Everything in this folder was actually run. `output/run_log.txt` is the
unedited terminal output from the last execution, and `output/comparison_table.md`
/ `output/comparison_results.json` are the files that run produced, not typed
up by hand.

## What is real vs simulated

**Real:**
- The plain-text diff (`diff_engine.py`) is genuine Python `difflib`, run against
  the actual dummy contract files in this folder. It does not use AI, on purpose:
  this is the layer that decides *what* changed, and it must not be able to
  invent a change that isn't there.
- The classification step (`classify.py`) makes a genuine LLM call for every
  detected change, by shelling out to the `claude` CLI in non-interactive mode
  (`claude -p --output-format json`). It is not a hardcoded rule or keyword
  match. You can see this in `output/comparison_results.json`: for the
  New York governing law change it reasoned "matching PB-01's pattern", and for
  the added indemnity clause in Contract C it explicitly reasoned that this
  is *not* the same as the playbook's liability-cap entry (PB-05) because a
  liability cap and an uncapped one-sided indemnity are opposites, so it
  correctly refused to match it and escalated instead.
- The comparison table is generated from that real run, in both a
  human-readable Markdown table and a machine-readable JSON file.
- The fail-safe behaviour is real: `classify.py` always returns "new / escalate
  to human" if the `claude` CLI errors, times out, or replies with something
  that doesn't parse as valid JSON, rather than ever guessing "known".

**Simulated (clearly labelled, not claimed as built):**
- The Legal Playbook (`legal_playbook.json`) is fictional. A real deployment
  would need PortSwigger's actual in-house legal team to build this from their
  real precedent and risk appetite, not from my guesses.
- The three dummy contracts are ones I wrote, not real PortSwigger contracts,
  since I have never seen one.
- There is no Slack/Teams integration, no e-signature integration, and no file
  upload trigger. In the design, Sales dropping a file into a channel is the
  trigger; here, the trigger is just running the script against a file already
  in this folder. Wiring that up is genuinely a few hours of integration work
  once the real tools in use at PortSwigger are known, not a research problem.
- Nothing sends anything anywhere. The pipeline stops at "here is the table",
  which is the actual safety boundary in the design: a person always decides.

## What is in this folder

```
ai_contract_helper/
├── README.md                          this file
├── Proposal.md                        updated proposal / narrative
├── legal_playbook.json                the (fictional) playbook of known asks
├── diff_engine.py                     plain-text diff, no AI
├── classify.py                        the one AI step: known vs new, via `claude -p`
├── orchestrate.py                     runs the whole pipeline over all 3 contracts
├── app.py                             Streamlit web interface over the same pipeline
├── dummy_contracts/
│   ├── template_mutual_nda.txt        the standard, pre-approved template
│   ├── contract_A_standard.txt        identical to the template (0 changes -> fast track)
│   ├── contract_B_known_changes.txt   2 changes, both known playbook items
│   └── contract_C_novel_change.txt    1 change, a novel one-sided indemnity clause not in the playbook
└── output/
    ├── run_log.txt                    unedited terminal output from the actual run
    ├── comparison_table.md            the Markdown table Legal would see, as produced
    └── comparison_results.json        the same result as structured JSON
```

## How to run it

Requires Python 3.9+ and the `claude` CLI installed and authenticated (this
machine already has both).

```bash
cd ai_contract_helper
python3 orchestrate.py
```

This re-runs the diff and a fresh LLM classification call for every change in
every dummy contract, and rewrites `output/comparison_table.md` and
`output/comparison_results.json`. Confidence scores may vary slightly between
runs since it is a live LLM call each time, that is expected and is itself
part of why the confidence threshold and fail-safe behaviour exist.

You can also run the two steps individually:

```bash
# Just the deterministic diff, no AI, no network call
python3 diff_engine.py dummy_contracts/template_mutual_nda.txt dummy_contracts/contract_B_known_changes.txt

# Classify one change (reads a JSON file with old_text/new_text keys)
python3 classify.py path/to/a_single_change.json
```

## What Phase 2 and Phase 3 would add

This demo covers the read-only core of Track 2: detect, classify, present.
It deliberately stops there.

**Phase 2:** once Legal is happy with the classification accuracy, add
AI-drafted response text for known items (using the playbook's
`standard_response` as the starting draft, not free-form generation), with a
lawyer still reviewing and approving the exact wording before it goes out.
Also wire up Track 1 (the zero-redline fast lane): a short form for Sales,
fill the pre-approved template, send for e-signature, no lawyer opens the file.

**Phase 3:** once Phase 2 has run long enough to trust the numbers, look at
lightweight automation for the genuinely zero-risk fast-track cases (for
example, a template filled and returned completely unchanged), still with a
human sign-off step, never a fully automatic send.

At every phase, the two safety rules from the design stay fixed: a plain-text
diff (not AI) is what finds changes, so it cannot hallucinate a change that
isn't there; and a human always makes the final call on anything that isn't
a byte-for-byte match to the template, nothing sends automatically.

## A note on data privacy

This demo used dummy, fictional contracts only, and calls went through the
`claude` CLI on this machine using an existing authenticated session. A real
deployment handling actual PortSwigger and counterparty contracts would need
a proper Anthropic API integration on a zero-data-retention plan, and InfoSec
should be involved from day one given PortSwigger's own business.
