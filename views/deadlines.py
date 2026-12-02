from datetime import date
import streamlit as st
import plotly.graph_objects as go
import core
from core import C

KC = dict(Hearing=C["navy"], Filing=C["amber"], Limitation=C["red"])

def render():
    core.header("Deadlines", "Hearings, filings and limitation periods in one view.", "Records")
    ids = [m["id"] for m in core.visible_matters()]
    ph = ",".join("?" * len(ids)) or "''"
    dl = sorted(core.q(f"SELECT * FROM deadlines WHERE matter_id IN ({ph})", ids), key=lambda d: d["due"])
    k = st.columns(4)
    with k[0]: core.kpi("Next 7 days", sum(1 for d in dl if 0 <= core.days_left(d["due"]) <= 7), "Needs attention", C["red"])
    with k[1]: core.kpi("Hearings", sum(1 for d in dl if d["kind"] == "Hearing"), "Scheduled", C["navy"])
    with k[2]: core.kpi("Filings", sum(1 for d in dl if d["kind"] == "Filing"), "Pending", C["amber"])
    with k[3]: core.kpi("Limitation clocks", sum(1 for d in dl if d["kind"] == "Limitation"), "Running", C["red"])
    st.write("")
    with st.container(border=True):
        st.markdown('<div class="sect">Timeline</div>', unsafe_allow_html=True)
        fig = go.Figure()
        for kind, col in KC.items():
            xs = [d for d in dl if d["kind"] == kind]
            fig.add_trace(go.Scatter(x=[d["due"] for d in xs], y=[d["matter_id"] for d in xs], mode="markers+text", name=kind,
                                     marker=dict(size=16, color=col), text=[f'{core.days_left(d["due"])}d' for d in xs],
                                     textposition="top center", hovertext=[d["label"] for d in xs]))
        fig.add_vline(x=date.today().isoformat(), line_dash="dash", line_color=C["grey"], annotation_text="Today")
        mids = sorted({d["matter_id"] for d in dl})
        fig.update_yaxes(categoryorder="array", categoryarray=mids, range=[len(mids) - 0.4, -0.8])
        core.show(core.style_fig(fig, 430), "tl")
    a, b = st.columns([1, 1.1], gap="large")
    with a:
        st.markdown('<div class="sect">Limitation periods</div>', unsafe_allow_html=True)
        for d in [x for x in dl if x["kind"] == "Limitation"]:
            left = core.days_left(d["due"]); pct = max(0.0, min(1.0, 1 - left / d["total_days"]))
            tone = "bad" if left <= 14 else "warn" if left <= 30 else "ok"
            with st.container(border=True):
                st.markdown(f'**{d["label"]}**  {core.chip(d["matter_id"], "grey")}{core.chip(f"{left} days left", tone)}', unsafe_allow_html=True)
                st.progress(pct, text=f"{round(pct * 100)}% of {d['total_days']} day period used")
    with b:
        st.markdown('<div class="sect">All deadlines</div>', unsafe_allow_html=True)
        for d in dl:
            left = core.days_left(d["due"])
            tone = "bad" if left <= 3 else "warn" if left <= 10 else "ok"
            st.markdown(f'<div class="card" style="padding:10px 16px"><span class="t">{d["label"]}</span> {core.chip(d["kind"], "info")}'
                        f'<span style="float:right">{core.chip(f"{left}d", tone)}</span>'
                        f'<div class="m">{d["matter_id"]}  ·  {d["due"]}</div></div>', unsafe_allow_html=True)
        st.markdown(core.chip("Reminders at 7, 3 and 1 day", "teal") + core.chip("Email + in-app", "teal"), unsafe_allow_html=True)
