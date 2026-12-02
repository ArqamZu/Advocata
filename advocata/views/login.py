import time
import streamlit as st
import core

def render():
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(f"""<div class="hero">
          <div style="display:flex;align-items:center;gap:12px"><span style="width:40px;height:40px;border-radius:12px;background:#fff;color:#1E3A5F;display:inline-flex;align-items:center;justify-content:center;font-family:Calibri,Arial,sans-serif;font-weight:700;font-size:22px">A</span><span style="font-family:Calibri,Arial,sans-serif;font-size:26px;font-weight:600">Advocata</span></div>
          <h1>The calm, careful way to run a law practice.</h1>
          <p>Draft faster, research precedent, and keep every matter in one secure place. Your lawyers stay in control.</p>
          <div class="pt"><i>1</i><div><b>Draft</b><br>Templates fill themselves from the case file.</div></div>
          <div class="pt"><i>2</i><div><b>Research</b><br>Similar judgments with outcome patterns.</div></div>
          <div class="pt"><i>3</i><div><b>Collaborate</b><br>One shared record for the whole team.</div></div>
        </div>""", unsafe_allow_html=True)
    with right:
        st.markdown("<div style='height:60px'></div>", unsafe_allow_html=True)
        st.markdown('<div class="crumb">Staff sign in</div><div class="ptitle" style="font-size:32px">Welcome back</div>'
                    f'<div class="psub">{core.FIRM}  ·  Choose a demo account</div>', unsafe_allow_html=True)
        for uid, u in core.USERS.items():
            with st.container(border=True):
                a, b = st.columns([3.2, 1.2], vertical_alignment="center")
                a.markdown(f'{core.avatar(uid, 40)}<b>{u["name"]}</b><br><span style="margin-left:46px">{core.chip(u["role"], "info")}</span>',
                           unsafe_allow_html=True)
                if b.button("Sign in", key=f"in_{uid}", width="stretch", type="primary"):
                    with st.spinner("Verifying identity and MFA..."):
                        time.sleep(0.8)
                    st.session_state["uid"] = uid
                    core.log(uid, None, "Signed in (MFA verified)")
                    st.rerun()
        st.markdown(core.chip("Single sign-on", "grey") + core.chip("MFA enforced", "grey") + core.chip("Every action logged", "grey"),
                    unsafe_allow_html=True)
        st.caption("Demo build with sample data.")
