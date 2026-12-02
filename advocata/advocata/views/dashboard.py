import streamlit as st
import plotly.graph_objects as go
import core
from core import C

KC = dict(Hearing=C["navy"], Filing=C["amber"], Limitation=C["red"])

def open_matter(mid):
    st.session_state["cur_matter"] = mid
    st.switch_page(core.PAGES["work"])

def render():
    u = core.cur_user()
    core.header(f"Good day, {u['name'].split()[0]}", f"{core.FIRM}  ·  {u['role']} view", "Dashboard")
    ms = core.visible_matters()
    ids = [m["id"] for m in ms]
    hidden = len(core.all_matters()) - len(ms)
    ph = ",".join("?" * len(ids)) or "''"
    docs = core.q(f"SELECT * FROM documents WHERE matter_id IN ({ph})", ids)
    dls = core.q(f"SELECT * FROM deadlines WHERE matter_id IN ({ph}) ORDER BY due", ids)
    soon = [d for d in dls if 0 <= core.days_left(d["due"]) <= 7]
    drafts = [d for d in docs if d["status"] == "Draft"]
    mt = {m["id"]: m for m in ms}

    k = st.columns(4)
    with k[0]: core.kpi("Active matters", len(ms), f"{hidden} hidden by access rules" if hidden else "All visible", C["navy"])
    with k[1]: core.kpi("Drafts to review", len(drafts), "Awaiting lawyer approval", C["amber"])
    with k[2]: core.kpi("Due in 7 days", len(soon), "Hearings, filings, limitation", C["red"])
    with k[3]: core.kpi("Documents", len(docs), "Unified storage", C["teal"])
    st.write("")

    a, b = st.columns([1.25, 1], gap="large")
    with a:
        with st.container(border=True):
            st.markdown('<div class="sect">Needs your attention</div>', unsafe_allow_html=True)
            rows = []
            for d in soon[:4]:
                n = core.days_left(d["due"])
                rows.append((KC[d["kind"]], d["label"], f'{d["matter_id"]}  ·  {mt[d["matter_id"]]["title"]}',
                             core.chip("Today" if n == 0 else f"{n} days", "bad" if n <= 3 else "warn")))
            for d in drafts[:2]:
                rows.append((C["brass"], f'Review {d["name"].replace(".docx", "")}', f'{d["matter_id"]}  ·  by {core.uname(d["author"])}', core.chip("Draft", "brass")))
            for tk in core.q(f"SELECT * FROM tasks WHERE assignee=? AND status!='Done' AND matter_id IN ({ph}) LIMIT 2", [u["id"]] + ids):
                rows.append((C["teal"], tk["title"], f'{tk["matter_id"]}  ·  your task', core.chip(tk["status"], "teal")))
            if rows:
                st.markdown("".join(f'<div class="todo"><span class="dot" style="background:{c}"></span><div class="tx">{t}<small>{s}</small></div>{r}</div>'
                                    for c, t, s, r in rows[:7]), unsafe_allow_html=True)
            else:
                core.empty_state("All clear", "Nothing needs attention today.")
    with b:
        with st.container(border=True):
            st.markdown('<div class="sect">This week</div>', unsafe_allow_html=True)
            st.markdown(core.week_strip(dls), unsafe_allow_html=True)
            st.markdown(core.chip("Hearing", "info") + core.chip("Filing", "warn") + core.chip("Limitation", "bad"), unsafe_allow_html=True)
            q1, q2 = st.columns(2)
            q1.page_link(core.PAGES["draft"], label="New draft", icon=":material/edit_document:")
            q2.page_link(core.PAGES["insight"], label="Case insights", icon=":material/balance:")
            tk = core.q(f"SELECT status, COUNT(*) n FROM tasks WHERE matter_id IN ({ph}) GROUP BY status", ids)
            cnt = {t["status"]: t["n"] for t in tk}
            order = ["To do", "In progress", "Done"]
            fig = go.Figure(go.Bar(x=[cnt.get(o, 0) for o in order], y=order, orientation="h",
                                   marker_color=[C["grey"], C["amber"], C["green"]], text=[cnt.get(o, 0) for o in order], textposition="outside"))
            fig.update_xaxes(visible=False); fig.update_yaxes(autorange="reversed")
            core.show(core.style_fig(fig, 150), "dash_tasks")

    st.markdown('<div class="sect" style="margin-top:14px">Your matters</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for i, m in enumerate(ms[:6]):
        with cols[i % 3]:
            with st.container(border=True):
                nxt = next((d for d in dls if d["matter_id"] == m["id"]), None)
                lock = core.chip("Confidential", "bad") if m["confidential"] else ""
                st.markdown(f'<div class="sub">{m["id"]}</div><div class="t" style="font-weight:700;font-size:16px">{m["title"]}</div>'
                            f'<div class="sub">{m["client"]}</div><div style="margin-top:6px">{core.chip(m["type"], "info")}{lock}</div>'
                            f'{core.stage_tracker(core.STAGE_OF.get(m["status"], 1))}'
                            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px">'
                            f'{core.avatars(m["team"].split(","), 26)}<span class="sub">{("Next: " + nxt["label"]) if nxt else ""}</span></div>', unsafe_allow_html=True)
                st.button("Open matter", key=f"om_{m['id']}", width="stretch", on_click=open_matter, args=(m["id"],))
    st.write("")
    c, d = st.columns([1, 1.3], gap="large")
    with c:
        with st.container(border=True):
            st.markdown('<div class="sect">Matters by type</div>', unsafe_allow_html=True)
            types = {}
            for m in ms: types[m["type"]] = types.get(m["type"], 0) + 1
            fig = go.Figure(go.Pie(labels=list(types), values=list(types.values()), hole=.62, sort=False,
                                   marker=dict(colors=[C["navy"], C["teal"], C["purple"], C["amber"], C["green"], C["brass"], C["grey"]]), textinfo="value"))
            core.show(core.style_fig(fig, 260), "dash_pie")
    with d:
        with st.container(border=True):
            st.markdown('<div class="sect">Live agent feed</div>', unsafe_allow_html=True)
            rows = core.q(f"SELECT * FROM activity WHERE agent IS NOT NULL AND (matter_id IN ({ph}) OR matter_id IS NULL) ORDER BY id DESC LIMIT 5", ids)
            for r in rows:
                st.markdown(f'<div class="feed">{core.avatar(r["user"], 26) if r["user"] in core.USERS else ""}'
                            f'<div>{core.agent_chip(r["agent"])} {r["action"]}<br><span class="sub">{r["matter_id"] or ""}  ·  {r["ts"]}</span></div></div>',
                            unsafe_allow_html=True)
