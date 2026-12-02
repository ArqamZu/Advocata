import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import core
from core import C

def render():
    core.header("Agent Activity", "Six agents, one orchestrator, one shared record.", "Admin")
    names = list(core.AGENTS)
    pos = {"You": (0, 0), "Orchestrator": (1.2, 0), "Drafting Agent": (2.6, 2.4), "Research Agent": (2.6, 1.2),
           "Prediction Agent": (2.6, 0), "Critic Agent": (2.6, -1.2), "Document Manager": (2.6, -2.4), "Unified Storage": (4.0, 0)}
    edges = [("You", "Orchestrator")] + [("Orchestrator", n) for n in names[1:]] + \
            [("Drafting Agent", "Critic Agent"), ("Research Agent", "Prediction Agent"), ("Document Manager", "Unified Storage"), ("Drafting Agent", "Unified Storage")]
    fig = go.Figure()
    for a, b in edges:
        fig.add_trace(go.Scatter(x=[pos[a][0], pos[b][0]], y=[pos[a][1], pos[b][1]], mode="lines", line=dict(color="#C9D3E0", width=2), hoverinfo="skip", showlegend=False))
    col = {**{n: core.AGENTS[n][0] for n in names}, "You": C["ink"], "Unified Storage": C["green"]}
    fig.add_trace(go.Scatter(x=[p[0] for p in pos.values()], y=[p[1] for p in pos.values()], mode="markers+text", text=list(pos),
                             textposition=["bottom center" if n in ("You","Orchestrator","Unified Storage") else "middle right" for n in pos], showlegend=False,
                             marker=dict(size=34, color=[col[n] for n in pos], line=dict(color="#fff", width=3)),
                             hovertext=[core.AGENTS.get(n, ("", "Lawyer or paralegal" if n == "You" else "Matter-wise files, versions, index"))[1] for n in pos], hoverinfo="text"))
    fig.update_xaxes(visible=False, range=[-0.5, 4.8]); fig.update_yaxes(visible=False, range=[-3.2, 3.2])
    with st.container(border=True):
        core.show(core.style_fig(fig, 420), "net")
    log = pd.DataFrame(core.q("SELECT * FROM activity WHERE agent IS NOT NULL ORDER BY id DESC"))
    a, b = st.columns([1, 1.5], gap="large")
    with a:
        with st.container(border=True):
            st.markdown('<div class="sect">Runs per agent</div>', unsafe_allow_html=True)
            cnt = log.groupby("agent").size().reindex(names, fill_value=0)
            fig = go.Figure(go.Bar(y=cnt.index[::-1], x=cnt.values[::-1], orientation="h",
                                   marker_color=[core.AGENTS[n][0] for n in cnt.index[::-1]], text=cnt.values[::-1], textposition="outside"))
            fig.update_xaxes(visible=False)
            core.show(core.style_fig(fig, 300), "runs")
    with b:
        with st.container(border=True):
            st.markdown('<div class="sect">Latest runs</div>', unsafe_allow_html=True)
            for _, r in log.head(7).iterrows():
                st.markdown(f'<div class="feed">{core.agent_chip(r["agent"])}<div>{r["action"]}<br>'
                            f'<span style="color:#6B7A90;font-size:12px">{r["matter_id"] or ""}  ·  {r["ts"]}</span></div></div>', unsafe_allow_html=True)
