import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import core
from core import C

CAPS = ["View assigned matters", "View confidential matters", "View all matters", "Draft documents",
        "Approve and file", "Share matters", "View audit log"]
ROLE = {"Partner": [1, 1, 1, 1, 1, 1, 1], "Associate": [1, 1, 0, 1, 1, 1, 0], "Paralegal": [1, 0, 0, 1, 0, 0, 0]}

def render():
    core.header("Compliance", "Access control, confidentiality and audit trail.", "Admin")
    t = st.columns(5)
    items = [("Encryption", "At rest + in transit"), ("MFA", "Enforced"), ("Audit log", "Every action"),
             ("Retention", "7 year policy"), ("Data residency", "In-region")]
    for c, (a, b) in zip(t, items):
        with c: core.kpi(a, "On", b, C["green"])
    st.write("")
    a, b = st.columns([1.2, 1], gap="large")
    with a:
        with st.container(border=True):
            st.markdown('<div class="sect">Role permissions</div>', unsafe_allow_html=True)
            z = [ROLE[r] for r in ROLE]
            fig = go.Figure(go.Heatmap(z=z, x=CAPS, y=list(ROLE), colorscale=[[0, "#FBE0E0"], [1, "#DDF3E8"]], showscale=False,
                                       text=[["Yes" if v else "No" for v in row] for row in z], texttemplate="%{text}", xgap=3, ygap=3))
            fig.update_xaxes(tickangle=-30)
            core.show(core.style_fig(fig, 330), "heat")
    with b:
        with st.container(border=True):
            st.markdown('<div class="sect">Access simulator</div>', unsafe_allow_html=True)
            uid = st.selectbox("User", list(core.USERS), format_func=core.uname)
            ms = core.all_matters()
            mid = st.selectbox("Matter", [m["id"] for m in ms], format_func=lambda x: f'{x}  {next(m["title"] for m in ms if m["id"] == x)}')
            m = next(x for x in ms if x["id"] == mid)
            ok = core.can_see(core.USERS[uid], m)
            if ok: core.banner(f"Access granted to {core.uname(uid)}", "ok")
            else: core.banner(f"Access denied: {core.why_denied(core.USERS[uid], m)}", "bad")
            st.markdown(core.chip("Confidential", "bad") if m["confidential"] else core.chip("Standard", "grey"), unsafe_allow_html=True)
            st.caption("Team: " + ", ".join(core.uname(x) for x in m["team"].split(",")))
    c, d = st.columns([1.6, 1], gap="large")
    log = core.q("SELECT * FROM activity ORDER BY id DESC LIMIT 200")
    with c:
        with st.container(border=True):
            st.markdown('<div class="sect">Audit log</div>', unsafe_allow_html=True)
            who = st.multiselect("Filter by user", list(core.USERS), format_func=core.uname, placeholder="All users")
            df = pd.DataFrame(log)
            if who: df = df[df["user"].isin(who)]
            df = df.assign(user=df["user"].map(core.uname))[["ts", "user", "agent", "action", "matter_id"]].head(40)
            st.dataframe(df, hide_index=True, width="stretch", height=300,
                         column_config=dict(ts="Time", user="User", agent="Agent", action="Action", matter_id="Matter"))
    with d:
        with st.container(border=True):
            st.markdown('<div class="sect">Events per user</div>', unsafe_allow_html=True)
            cnt = pd.DataFrame(log).groupby("user").size()
            fig = go.Figure(go.Bar(x=[core.uname(i) for i in cnt.index], y=cnt.values, marker_color=C["navy"], text=cnt.values, textposition="outside"))
            fig.update_yaxes(visible=False)
            core.show(core.style_fig(fig, 300), "ev")
