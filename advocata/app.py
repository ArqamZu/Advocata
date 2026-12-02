import streamlit as st
import core
from views import login, dashboard, drafter, insights, storage, workspace, deadlines, compliance, agents

st.set_page_config(page_title=core.BRAND, page_icon="⚖️", layout="wide")
core.init_db()
core.inject_css()
st.logo("static/logo.svg", size="large")

if "uid" not in st.session_state:
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none}</style>",
                unsafe_allow_html=True)
    st.navigation([st.Page(login.render, title="Sign in", url_path="login")], position="hidden").run()
    st.stop()

P = lambda fn, t, i, u, **k: st.Page(fn, title=t, icon=i, url_path=u, **k)
pages = {
    "dash": P(dashboard.render, "Dashboard", ":material/space_dashboard:", "dashboard", default=True),
    "work": P(workspace.render, "Matters", ":material/folder_shared:", "matters"),
    "draft": P(drafter.render, "Document Drafter", ":material/edit_document:", "drafter"),
    "insight": P(insights.render, "Case Insights", ":material/balance:", "insights"),
    "store": P(storage.render, "Document Storage", ":material/folder_open:", "storage"),
    "dead": P(deadlines.render, "Deadlines", ":material/event:", "deadlines"),
    "comp": P(compliance.render, "Compliance", ":material/verified_user:", "compliance"),
    "agents": P(agents.render, "Agent Activity", ":material/hub:", "agents"),
}
core.PAGES.update(pages)
nav = st.navigation({
    "Overview": [pages["dash"], pages["work"]],
    "AI Tools": [pages["draft"], pages["insight"]],
    "Records": [pages["store"], pages["dead"]],
    "Admin": [pages["comp"], pages["agents"]],
})

u = core.cur_user()
with st.sidebar:
    st.markdown(
        f'<div class="card" style="margin-top:10px;padding:12px 14px">{core.avatar(u["id"], 36)}<b>{u["name"]}</b><br>'
        f'<div style="margin-top:6px">{core.chip(u["role"], "info")}{core.chip("MFA", "ok")}</div></div>', unsafe_allow_html=True)
    if st.button("Switch user", width="stretch", icon=":material/swap_horiz:"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()
    st.caption(f"{core.FIRM}  ·  Staff only")

if st.session_state.get("toast"):
    st.toast(st.session_state.pop("toast"))
nav.run()
