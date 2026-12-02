import json
import streamlit as st
import core
from core import C

COLS = ["To do", "In progress", "Done"]

def render():
    u = core.cur_user()
    core.header("Matters", "Shared work, saved for everyone on the team.", "Overview")
    mid = core.matter_picker("Matter", "ws_matter")
    m = next(x for x in core.all_matters() if x["id"] == mid)
    team = m["team"].split(",")
    lock = core.chip("Confidential", "bad") if m["confidential"] else ""
    ndocs = len(core.q("SELECT id FROM documents WHERE matter_id=?", (mid,)))
    nxt = core.q("SELECT * FROM deadlines WHERE matter_id=? ORDER BY due LIMIT 1", (mid,))
    nxt_txt = f'{nxt[0]["label"]} in {core.days_left(nxt[0]["due"])}d' if nxt else "None scheduled"
    with st.container(border=True):
        x, y = st.columns([1.5, 1], gap="large")
        with x:
            st.markdown(f'<div class="sub">{mid}  ·  {m["client"]}</div><div class="ptitle" style="font-size:28px">{m["title"]}</div>'
                        f'<div style="margin-top:8px">{core.chip(m["type"], "info")}{core.chip(m["status"], "teal")}{lock}</div>'
                        f'<div class="sub" style="margin:8px 0 6px">{m["court"]}</div>', unsafe_allow_html=True)
        with y:
            st.markdown(core.stage_tracker(core.STAGE_OF.get(m["status"], 1)), unsafe_allow_html=True)
            st.markdown(f'<div style="display:flex;justify-content:space-between;margin-top:8px">{core.avatars(team, 30)}'
                        f'<span class="sub">{ndocs} documents  ·  {nxt_txt}</span></div>', unsafe_allow_html=True)

    h = st.columns([4, 1.2])
    if u["role"] != "Paralegal":
        with h[1].popover("Share matter", width="stretch", icon=":material/share:"):
            opts = [x for x in core.USERS if x not in team and not (m["confidential"] and core.USERS[x]["role"] == "Paralegal")]
            if opts:
                who = st.selectbox("Share with", opts, format_func=core.uname)
                if st.button("Share"):
                    core.ex("UPDATE matters SET team=? WHERE id=?", (m["team"] + "," + who, mid))
                    core.log(u["id"], "Orchestrator", f"Shared {mid} with {core.uname(who)}", mid)
                    st.toast(f"Shared with {core.uname(who)}"); st.rerun()
            else:
                st.caption("Everyone eligible already has access.")

    tabs = st.tabs(["Tasks", "Discussion", "Documents", "Activity"])
    with tabs[0]:
        tasks = core.q("SELECT * FROM tasks WHERE matter_id=? ORDER BY id", (mid,))
        cols = st.columns(3)
        for i, name in enumerate(COLS):
            with cols[i]:
                st.markdown(f'**{name}** {core.chip(sum(1 for t in tasks if t["status"] == name), "grey")}', unsafe_allow_html=True)
                for t in [t for t in tasks if t["status"] == name]:
                    with st.container(border=True):
                        st.markdown(f'{t["title"]}<br>{core.avatar(t["assignee"], 24)}<span style="font-size:12px;color:#6B7A90">{core.uname(t["assignee"])}</span>', unsafe_allow_html=True)
                        b = st.columns(2)
                        if i > 0 and b[0].button("←", key=f"l{t['id']}"):
                            core.ex("UPDATE tasks SET status=? WHERE id=?", (COLS[i - 1], t["id"])); st.rerun()
                        if i < 2 and b[1].button("→", key=f"r{t['id']}"):
                            core.ex("UPDATE tasks SET status=? WHERE id=?", (COLS[i + 1], t["id"]))
                            core.log(u["id"], None, f'{u["name"]} moved "{t["title"]}" to {COLS[i + 1]}', mid); st.rerun()
        with st.popover("Add task", icon=":material/add:"):
            title = st.text_input("Task")
            who = st.selectbox("Assign to", team, format_func=core.uname)
            if st.button("Add", disabled=not title):
                core.ex("INSERT INTO tasks(matter_id,title,assignee,status) VALUES(?,?,?,?)", (mid, title, who, "To do"))
                core.log(u["id"], None, f"Added task {title}", mid); st.rerun()
    with tabs[1]:
        for c in core.q("SELECT * FROM comments WHERE matter_id=? ORDER BY id", (mid,)):
            st.markdown(f'<div class="feed">{core.avatar(c["author"], 30)}<div><b>{core.uname(c["author"])}</b> '
                        f'<span style="color:#6B7A90;font-size:12px">{c["ts"]}</span><br>{c["text"]}</div></div>', unsafe_allow_html=True)
        with st.form("cm", clear_on_submit=True):
            txt = st.text_input("Comment", placeholder="Write a comment for the team", label_visibility="collapsed")
            if st.form_submit_button("Post") and txt:
                core.ex("INSERT INTO comments(matter_id,author,text,ts) VALUES(?,?,?,?)", (mid, u["id"], txt, core.now()))
                core.log(u["id"], None, "Commented", mid); st.rerun()
    with tabs[2]:
        for d in core.q("SELECT * FROM documents WHERE matter_id=? ORDER BY updated DESC", (mid,)):
            k = {"Draft": "warn", "Filed": "ok"}.get(d["status"], "grey")
            st.markdown(f'<div class="card"><span class="t">{d["name"]}</span> {core.chip("v" + str(d["version"]), "info")}{core.chip(d["status"], k)}'
                        f'<div class="m">{core.uname(d["author"])}  ·  {d["updated"]}  ·  {d["tags"]}</div></div>', unsafe_allow_html=True)
        st.page_link(core.PAGES["draft"], label="Open Document Drafter", icon=":material/edit_document:")
    with tabs[3]:
        for r in core.q("SELECT * FROM activity WHERE matter_id=? ORDER BY id DESC LIMIT 12", (mid,)):
            who = core.avatar(r["user"], 26) if r["user"] in core.USERS else ""
            st.markdown(f'<div class="feed">{who}<div>{core.agent_chip(r["agent"]) if r["agent"] else ""} {r["action"]}<br>'
                        f'<span style="color:#6B7A90;font-size:12px">{r["ts"]}</span></div></div>', unsafe_allow_html=True)
