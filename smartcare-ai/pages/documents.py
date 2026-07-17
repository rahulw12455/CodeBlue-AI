"""Documents — upload and manage member health records.

Supported types: Medical Bill, Discharge Summary, Insurance Card,
Prescription. Files are stored on disk and indexed in documents.csv;
the upload history is shown with download and delete actions.
"""
from __future__ import annotations

import streamlit as st

from backend.repositories.document_repository import DOC_TYPES, DocumentRepository
from utils.ui import page_header, require_member, status_badge

member_id = require_member()
repo = DocumentRepository()

page_header("Documents", "Upload and manage your health records.", "📁")

ALLOWED_TYPES = ["pdf", "png", "jpg", "jpeg"]
TYPE_ICON = {
    "Medical Bill": "🧾",
    "Discharge Summary": "🏥",
    "Insurance Card": "💳",
    "Prescription": "💊",
}


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB"):
        if size < 1024 or unit == "MB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} MB"


docs = repo.list_for_member(member_id)

# --- Summary metrics -------------------------------------------------------
m = st.columns(4)
for col, dtype in zip(m, DOC_TYPES):
    count = int((docs["doc_type"] == dtype).sum()) if not docs.empty else 0
    with col:
        with st.container(border=True):
            st.metric(f"{TYPE_ICON[dtype]} {dtype}", count)

tab_upload, tab_history = st.tabs(
    ["⬆️ Upload", f"🗂️ Document History ({len(docs)})"]
)

# ==========================================================================
# UPLOAD
# ==========================================================================
with tab_upload:
    st.subheader("Upload a document")
    with st.form("upload_form", clear_on_submit=True):
        doc_type = st.selectbox("Document type", DOC_TYPES)
        files = st.file_uploader(
            "Choose file(s)",
            type=ALLOWED_TYPES,
            accept_multiple_files=True,
            help="Accepted formats: PDF, PNG, JPG.",
        )
        submitted = st.form_submit_button("Upload")

    if submitted:
        if not files:
            st.warning("Please choose at least one file to upload.")
        else:
            for f in files:
                repo.save(
                    member_id=member_id,
                    doc_type=doc_type,
                    file_name=f.name,
                    data=f.getvalue(),
                    content_type=f.type or "",
                )
            st.success(f"Uploaded {len(files)} {doc_type.lower()} document(s).")
            st.toast("Upload complete.", icon="✅")
            st.rerun()

# ==========================================================================
# HISTORY
# ==========================================================================
with tab_history:
    if docs.empty:
        st.info("No documents uploaded yet. Use the **Upload** tab to add one.", icon="📁")
    else:
        for _, row in docs.iterrows():
            with st.container(border=True):
                head = st.columns([3, 1])
                icon = TYPE_ICON.get(row["doc_type"], "📄")
                head[0].markdown(f"**{icon} {row['file_name']}**")
                head[1].markdown(
                    f'<div style="text-align:right;">{status_badge(row["doc_type"])}</div>',
                    unsafe_allow_html=True,
                )
                try:
                    size_txt = human_size(int(row["file_size"]))
                except (ValueError, TypeError):
                    size_txt = "—"
                st.caption(
                    f"🆔 {row['document_id']}  ·  📅 Uploaded {row['upload_date']}  ·  "
                    f"📦 {size_txt}"
                )

                actions = st.columns([1, 1, 4])
                try:
                    actions[0].download_button(
                        "Download",
                        data=repo.read_bytes(row),
                        file_name=row["file_name"],
                        mime=row["content_type"] or "application/octet-stream",
                        key=f"dl_{row['document_id']}",
                    )
                except FileNotFoundError:
                    actions[0].caption("File missing")
                if actions[1].button("Delete", key=f"del_{row['document_id']}"):
                    repo.delete(row["document_id"])
                    st.toast(f"{row['document_id']} deleted.", icon="🗑️")
                    st.rerun()
