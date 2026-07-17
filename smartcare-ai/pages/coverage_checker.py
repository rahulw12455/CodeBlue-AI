"""Insurance Coverage Checker.

Search the coverage catalog (coverage_rules.csv) by Procedure Name or
CPT Code and display the coverage determination as dashboard cards:
coverage status, coverage %, prior-authorization requirement, estimated
copay, estimated coinsurance, required documents and limitations.
"""
from __future__ import annotations

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import page_header, status_badge

repo = HealthcareRepository()

page_header(
    "Coverage Checker",
    "Search a procedure or CPT code to see how it's covered.",
    "✅",
)

catalog = repo.get_coverage_catalog()
if catalog.empty:
    st.error("The coverage catalog is unavailable.")
    st.stop()

# --- Search controls -------------------------------------------------------
mode = st.radio(
    "Search by",
    ["Procedure Name", "CPT Code"],
    horizontal=True,
)

if mode == "Procedure Name":
    query = st.selectbox(
        "Procedure name",
        options=[""] + sorted(catalog["procedure_name"].tolist()),
        format_func=lambda v: "— Select or type to search —" if v == "" else v,
    )
else:
    query = st.text_input("CPT code", placeholder="e.g. 73721 or 997")

results = repo.find_coverage(query, by=mode) if query else catalog.iloc[0:0]

if not query:
    st.info("Enter a procedure name or CPT code above to check coverage.", icon="🔎")
    with st.expander("Browse all covered services"):
        st.dataframe(
            catalog[["cpt_code", "procedure_name", "service_category", "is_covered"]]
            .rename(
                columns={
                    "cpt_code": "CPT",
                    "procedure_name": "Procedure",
                    "service_category": "Category",
                    "is_covered": "Covered",
                }
            ),
            hide_index=True,
            width="stretch",
        )
    st.stop()

if results.empty:
    st.warning(f"No coverage rule found for **{query}**. Try a different term.", icon="⚠️")
    st.stop()

# Multiple matches (common with partial CPT search) -> let the user pick one.
if len(results) > 1:
    labels = {
        f"{row['cpt_code']} — {row['procedure_name']}": idx
        for idx, row in results.iterrows()
    }
    picked = st.selectbox(f"{len(results)} matches — choose one", list(labels.keys()))
    rule = results.loc[labels[picked]]
else:
    rule = results.iloc[0]

st.divider()

# --- Result header ---------------------------------------------------------
covered = str(rule["is_covered"]).strip().lower() == "yes"
head = st.columns([3, 1])
with head[0]:
    st.markdown(f"### {rule['procedure_name']}")
    st.caption(f"CPT {rule['cpt_code']}  ·  {rule['service_category']}")
with head[1]:
    badge = status_badge("Covered" if covered else "Not Covered")
    st.markdown(f'<div style="text-align:right;">{badge}</div>', unsafe_allow_html=True)

if not covered:
    st.error("This service is not covered under the medical plan.", icon="🚫")
    with st.container(border=True):
        st.markdown("**Limitations**")
        st.write(rule["limitations"])
    st.stop()

# --- Coverage metric cards -------------------------------------------------
preauth = str(rule["requires_preauth"]).strip().lower() == "yes"
c1, c2, c3, c4 = st.columns(4)
with c1:
    with st.container(border=True):
        st.metric("Coverage", f"{float(rule['coverage_percentage']):.0f}%")
with c2:
    with st.container(border=True):
        st.metric("Prior Authorization", "Required" if preauth else "Not Required")
with c3:
    with st.container(border=True):
        st.metric("Estimated Copay", f"${float(rule['estimated_copay']):,.0f}")
with c4:
    with st.container(border=True):
        st.metric("Estimated Coinsurance", f"{float(rule['estimated_coinsurance']):.0f}%")

if preauth:
    st.warning(
        "Prior authorization is required before this service is performed.",
        icon="📝",
    )

# --- Required documents + limitations -------------------------------------
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**📄 Required Documents**")
        docs_raw = str(rule["required_documents"]).strip()
        if not docs_raw or docs_raw.lower() in {"none", "none required"}:
            st.write("No additional documents required.")
        else:
            for doc in [d.strip() for d in docs_raw.split(";") if d.strip()]:
                st.markdown(f"- {doc}")

with right:
    with st.container(border=True):
        st.markdown("**⚠️ Limitations**")
        st.write(rule["limitations"] or "No specific limitations.")
        st.caption(f"Annual limit: {rule['annual_limit']}")

# --- Optional cost estimate ------------------------------------------------
with st.expander("💵 Estimate your out-of-pocket cost"):
    billed = st.number_input(
        "Estimated billed amount ($)", min_value=0.0, value=250.0, step=25.0
    )
    coverage_pct = float(rule["coverage_percentage"])
    copay = float(rule["estimated_copay"])
    plan_pays = billed * coverage_pct / 100.0
    you_pay = max(billed - plan_pays, 0.0) + copay
    e1, e2, e3 = st.columns(3)
    e1.metric("Plan pays (est.)", f"${plan_pays:,.2f}")
    e2.metric("Copay", f"${copay:,.2f}")
    e3.metric("You pay (est.)", f"${you_pay:,.2f}")
    st.caption(
        "Illustrative only — actual cost depends on your deductible and "
        "out-of-pocket progress."
    )
