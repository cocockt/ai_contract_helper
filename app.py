import json

import streamlit as st
from pathlib import Path

from diff_engine import detect_changes
from classify import classify_change

BASE_DIR = Path(__file__).parent
CONTRACTS_DIR = BASE_DIR / "dummy_contracts"
TEMPLATE = CONTRACTS_DIR / "template_mutual_nda.txt"
PLAYBOOK_PATH = BASE_DIR / "legal_playbook.json"
CONFIDENCE_ESCALATION_THRESHOLD = 70

st.set_page_config(page_title="AI Contract Helper", page_icon="📑")

st.title("AI Contract Helper")
st.write(
    "Pick a contract below and run it through the pipeline: a plain-text diff "
    "finds what changed, then a real AI call checks each change against the "
    "Legal Playbook."
)

contract_options = {
    "Contract A: standard, no changes": "contract_A_standard.txt",
    "Contract B: known changes (governing law, notice period)": "contract_B_known_changes.txt",
    "Contract C: novel change (new indemnity clause)": "contract_C_novel_change.txt",
}

selected_label = st.selectbox("Which contract do you want to review?", contract_options.keys())

run_clicked = st.button("Run Review")

if run_clicked:
    contract_filename = contract_options[selected_label]
    contract_path = CONTRACTS_DIR / contract_filename
    playbook = json.loads(PLAYBOOK_PATH.read_text())

    with st.spinner("Running the diff, then asking Claude to classify each change..."):
        changes = detect_changes(TEMPLATE, contract_path)

        rows = []
        for change in changes:
            classification = classify_change(change, playbook)
            needs_review = (
                classification["match"] == "new"
                or classification["confidence"] < CONFIDENCE_ESCALATION_THRESHOLD
            )
            rows.append({**change, **classification, "needs_human_review": needs_review})

    st.divider()

    if not changes:
        st.success(
            f"Fast-tracked: {contract_filename} matches the template exactly. "
            f"No human review needed."
        )
    else:
        for i, row in enumerate(rows, start=1):
            if row["needs_human_review"]:
                box = st.error
                label = "NEEDS HUMAN REVIEW"
            else:
                box = st.success
                label = f"KNOWN ({row['playbook_id']})"

            with st.container(border=True):
                box(f"Change {i}: {label}  ·  confidence {row['confidence']}%")
                st.markdown(f"- **Was:** {row['old_text']}")
                st.markdown(f"- **Now:** {row['new_text']}")
                if row["suggested_response"]:
                    st.markdown(f"- **Suggested response:** {row['suggested_response']}")
                st.caption(row["reasoning"])
