import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import core
from core import C

RULES = [("fir", "Evidence", "FIR, police report"), ("agreement", "Contract", "agreement, contract"),
         ("contract", "Contract", "agreement, contract"), ("notice", "Notice", "notice, correspondence"),
         ("plaint", "Pleading", "plaint, pleading"), ("petition", "Pleading", "petition, pleading"),
         ("application", "Pleading", "application, pleading"), ("order", "Order", "court order"),
         ("judgment", "Order", "judgment, precedent"), ("deed", "Evidence", "title, property")]

def classify(name):
    n = name.lower()
    for k, kind, tags in RULES:
        if k in n: return kind, tags
    return "General", "uncategorised"

def render():
    u = core.cur_user()
    core.header("Document Storage", "One searchable library for every matter.", "Records")
    ids = [m["id"] for m in core.visible_matters()]
    ph = ",".join("?" * len(ids)) or "''"
    docs = core.q(f"SELECT * FROM documents WHERE matter_id IN ({ph}) ORDER BY updated DESC", ids)
    df = pd.DataFrame(docs)
    f = st.columns([2, 1.2, 1.2, 1])
    text = f[0].text_input("Search", placeholder="Search names and tags", label_visibility="collapsed")
    kinds = sorted(df["kind"].unique()) if len(df) else []
    kind = f[1].multiselect("Type", kinds, placeholder="All types", label_visibility="collapsed")
    mfilter = f[2].selectbox("Matter", ["All matters"] + ids, label_visibility="collapsed")
    if f[3].button("Upload", type="primary", width="stretch", icon=":material/upload:"):
        upload_dialog(u, ids)
    if len(df):
        if text: df = df[df["name"].str.contains(text, case=False) | df["tags"].str.contains(text, case=False)]
        if kind: df = df[df["kind"].isin(kind)]
        if mfilter != "All matters": df = df[df["matter_id"] == mfilter]

    a, b = st.columns([1.4, 1])
    with a:
        with st.container(border=True):
            st.markdown('<div class="sect">Documents per matter</div>', unsafe_allow_html=True)
            g = df.groupby("matter_id").size().reindex(ids, fill_value=0) if len(df) else pd.Series(0, index=ids)
            fig = go.Figure(go.Bar(x=g.index, y=g.values, marker_color=C["navy"], text=g.values, textposition="outside"))
            fig.update_yaxes(visible=False, range=[0, max(list(g.values) + [1]) * 1.3])
            core.show(core.style_fig(fig, 230), "st_bar")
    with b:
        with st.container(border=True):
            st.markdown('<div class="sect">By type</div>', unsafe_allow_html=True)
            g = (df.groupby("kind").size() if len(df) else pd.Series(dtype=int)).sort_values()
            fig = go.Figure(go.Bar(y=list(g.index), x=list(g.values), orientation="h", marker_color=C["teal"],
                                   text=list(g.values), textposition="outside"))
            fig.update_xaxes(visible=False, range=[0, max(list(g.values) + [1]) * 1.25])
            core.show(core.style_fig(fig, 230), "st_pie")

    if not len(df):
        st.info("No documents match."); return
    view = df.assign(author=df["author"].map(core.uname), version=df["version"].map(lambda v: f"v{v}"),
                     size=df["size_kb"].map(lambda s: f"{s} KB"))[["name", "matter_id", "kind", "tags", "version", "author", "updated", "status", "size"]]
    ev = st.dataframe(view, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="doc_tbl",
                      column_config=dict(name="Name", matter_id="Matter", kind="Type", tags="Auto tags", version="Ver", author="Last edited by", updated="Updated", status="Status", size="Size"))
    sel = ev.selection.rows
    if sel:
        d = df.iloc[sel[0]]
        with st.container(border=True):
            st.markdown(f"**Version history: {d['name']}**")
            authors = [d["author"], "u2", "u1", "u3"]
            for v in range(d["version"], 0, -1):
                au = authors[(d["version"] - v) % len(authors)]
                st.markdown(f'<div class="feed">{core.avatar(au, 26)}<div><b>v{v}</b> {core.chip("Current", "ok") if v == d["version"] else ""}'
                            f'<br><span style="color:#6B7A90;font-size:12px">{core.uname(au)}  ·  {"edited" if v > 1 else "created"}</span></div></div>',
                            unsafe_allow_html=True)

@st.dialog("Upload documents")
def upload_dialog(u, ids):
    mid = st.selectbox("File into matter", ids, index=ids.index(st.session_state.get("cur_matter", ids[0])) if st.session_state.get("cur_matter") in ids else 0)
    files = st.file_uploader("Files", accept_multiple_files=True)
    if st.button("File with Document Manager", type="primary", disabled=not files):
        core.run_agents("Filing documents", [("Document Manager", f"Read {len(files)} file(s)"),
                                              ("Document Manager", "Classified and auto-tagged"),
                                              ("Document Manager", f"Filed into {mid} and versioned")], mid)
        for f in files:
            kind, tags = classify(f.name)
            core.upsert_doc(mid, f.name, kind, tags, u["id"], "Final", max(1, f.size // 1024))
        st.session_state["toast"] = f"{len(files)} document(s) filed into {mid}"
        st.rerun()
