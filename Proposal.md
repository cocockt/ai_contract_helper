# AI Contract Helper

A working prototype for the legal contract review process, built and run
against dummy data, not just described.

## Before We Start

I have not seen PortSwigger's actual contracts, playbook, or internal tools,
so the design below is a flexible skeleton and the playbook I built is
fictional. But this time, rather than only describing the idea, I built the
two riskiest pieces (the diff and the classification step) as real Python
code and ran them against three dummy contracts. The proof of that run,
terminal output, a generated comparison table, and the underlying JSON, is
in the `output/` folder alongside this document. `README.md` explains exactly
what is real and what is still simulated.

I also wrapped the same pipeline in a small web interface (`app.py`, built
with Streamlit) so it can actually be clicked through rather than only read
about, live at https://ai-contract-demo-coco.streamlit.app/. Pick a contract,
press Run Review, and watch the real diff and real AI classification happen
in front of you, with the same fail-safe behaviour described below. The
source code is also on GitHub at https://github.com/cocockt/ai_contract_helper.

## The Problem

Legal currently reads every contract by hand. Most are standard NDAs and
small order forms. About 80% of these are the same boilerplate. When
changes do come in, they are usually ones already seen before. The review
queue is often longer than a day, and it bottlenecks heavily at month-end
and quarter-end.

## The Core Idea

Automate the standard 80% and use AI to flag the known changes, so Legal
only spends time on the new and tricky 20%.

## How It Works (Two Tracks)

### Track 1: Auto-generate standard contracts

- Sales fills out a basic form (counterparty name, email, date).
- The system fills the pre-approved template and sends it for e-signature.
- Legal only approves the master template once. If the client signs without
  changes, a lawyer never opens the file.
- If the client requests any edits, the contract leaves this fast lane and
  moves to Track 2.

This track is not built in this submission, it is a straightforward form and
document-fill integration once the tools PortSwigger already uses (Slack,
Teams, DocuSign or similar) are confirmed. The demo instead proves the part
that actually carries risk: correctly telling standard from non-standard.

### Track 2: AI-assisted review for edited contracts, built and run in this submission

- **How it starts:** Sales drops the amended contract into a shared channel.
  No new software to learn.
- **Comparing the text:** A plain-text diff (`diff_engine.py`, using Python's
  standard `difflib`) compares the contract against the standard template.
  This step is not AI. It is a deterministic line comparison, so it cannot
  invent a change that is not there. I ran this against all three dummy
  contracts; the standard one produced zero changes, the edited ones
  produced exactly the changes I put in them.
- **Checking against the playbook:** For each change the diff finds, a real
  call to Claude (`classify.py`, via the `claude` CLI in non-interactive mode)
  checks it against a Legal Playbook of known asks and returns known-or-new,
  a suggested response, a confidence score, and its reasoning. This is a
  genuine LLM call each time, not a hardcoded keyword match, and it is
  logged in `output/comparison_results.json`.
- **What Legal sees:** a table of change, known or new, suggested response,
  confidence, and source playbook entry. `orchestrate.py` produces this table
  by actually running the pipeline, the version in `output/comparison_table.md`
  is that real output.
- **Why it worked in testing:** the governing-law change (England and Wales
  to New York) and the notice-period change (30 to 60 days) in the second
  dummy contract were both correctly matched to their playbook entries with
  92% and 97% confidence. The third dummy contract added a new, one-sided,
  uncapped indemnity clause that is not in the playbook. The model correctly
  refused to match it to the closest-looking entry (a mutual liability cap)
  because the two are effectively opposites, and escalated it for human
  review instead, exactly the fail-safe behaviour the design requires.

## Safety Rules

- A person always decides. The AI only classifies and suggests. Nothing is
  sent automatically. `classify.py` and `orchestrate.py` perform no external
  actions, they only read local files and produce a table.
- Bias toward caution. When the classification step is not confident, or the
  `claude` CLI call fails or returns something unparseable, the code always
  fails safe to "new, escalate to a human", never to "known". This is
  implemented, not just described, see `_fail_safe()` in `classify.py`.
- No guessing. Every "known" classification names the specific playbook entry
  it matched, and that entry's real text is what gets shown to Legal.
- The instant auto-path (Track 1) only ever activates on a byte-for-byte
  match to the template.

## Data Privacy

Contracts are highly confidential. A production build should only use AI
model access on a zero-data-retention basis. Since PortSwigger is a security
company, InfoSec should be involved from day one, and this proof-of-concept
deliberately used only fictional dummy data for that reason.

## Deliberately Left Out of This Demo

The web interface currently lets you pick from three prepared dummy contracts.
A real deployment would instead face a pile of incoming contracts, sometimes
one at a time, sometimes a batch at month-end, not a fixed dropdown. Two
extensions follow naturally from the same pipeline, and are left for the next
iteration rather than built here, because neither one changes whether the
core idea works, they only change how convenient it is to use:

- **Bulk upload:** let Sales or Legal upload one or many contracts at once
  (a simple file-upload widget rather than a dropdown), run the same diff and
  classification pipeline over all of them, and show a one-row-per-contract
  summary first (fast-tracked, known, or needs review) so Legal can triage
  a whole batch at a glance before opening the ones that actually need them,
  directly answering the "overwhelming at month-end" problem.
- **Automatic template matching:** detect what type of contract was uploaded
  (a mutual NDA vs a customer order form, say) and automatically pick the
  right standard template to diff against, rather than assuming every
  incoming file is the same contract type.

Both are natural next steps once the underlying classification accuracy is
trusted, which is exactly what this demo's three test cases start to show.

## Build Plan

**Phase 1 (this submission):** the diff and classification pipeline above,
run against dummy data, producing a real, working comparison table. Low risk,
easy to measure, and the part most likely to reveal whether the classification
approach is accurate enough to trust.

**Phase 2:** wire up Track 1 (the zero-redline fast lane) and add AI-drafted
response text for known playbook items, starting from the playbook's own
standard wording rather than free-form generation. A lawyer still approves
the final text before anything goes out.

**Phase 3:** once Phase 2 has run long enough to trust the numbers, introduce
lightweight automation for genuinely zero-risk fast-track cases, still with a
human sign-off step.

## Measuring Success

- Reduction in time spent per contract, before vs after.
- Queue clearance speed during month-end and quarter-end spikes.
- Percentage of contracts correctly routed through the zero-touch fast lane
  without a human needing to intervene.
- Classification accuracy on real historical contracts, before this touches
  anything live, the same way I tested it here on dummy ones.
