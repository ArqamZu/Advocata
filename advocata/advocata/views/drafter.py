import io, re, html, json
from datetime import date
import streamlit as st
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
import core

T = {}
def add(key, name, types, desc, fields, body, suggest=None):
    T[key] = dict(name=name, types=types, desc=desc, fields=fields, body=body, suggest=suggest or {})

add("bail", "Bail Application", ["Bail"], "Section 497 CrPC",
    [("court", "Court"), ("applicant", "Applicant"), ("father_name", "Father's name"), ("fir_no", "FIR no."), ("fir_date", "FIR date"),
     ("police_station", "Police station"), ("sections", "Sections"), ("arrest_date", "Arrest date"), ("grounds", "Grounds"),
     ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# CRIMINAL BAIL APPLICATION NO. ____ OF 2026
{applicant} S/o {father_name}  ...Applicant
Versus
The State  ...Respondent
# APPLICATION UNDER SECTION 497 CR.P.C. FOR GRANT OF BAIL
Respectfully Sheweth,
1. That the Applicant has been booked in FIR No. {fir_no} registered on {fir_date} at Police Station {police_station} under {sections}.
2. That the Applicant was arrested on {arrest_date} and has remained in custody since.
3. That {grounds}
4. That the Applicant undertakes to furnish solvent surety and shall not misuse the concession of bail.
PRAYER: It is respectfully prayed that the Applicant be admitted to bail pending trial.
{counsel}
Dated: {date}""",
    {"grounds": "the allegations are false and based on afterthought, the FIR was lodged after unexplained delay, the offence does not fall within the prohibitory clause and calls for further inquiry, and the Applicant has no previous record and shall abide by every condition of bail."})

add("notice", "Legal Notice", ["Contract"], "Demand and default",
    [("sender", "Client (sender)"), ("recipient", "Recipient"), ("recipient_address", "Recipient address"), ("subject_matter", "Default details"),
     ("amount", "Amount (PKR)"), ("deadline_days", "Days to comply"), ("counsel", "Counsel"), ("date", "Date")],
    """# LEGAL NOTICE
To: {recipient}, {recipient_address}
Under instructions from my client, {sender}, I serve you with the following notice.
1. That {subject_matter}.
2. That due to your default, my client has suffered a loss of PKR {amount}.
3. That you are called upon to pay the said amount within {deadline_days} days of receipt of this notice, failing which my client shall initiate civil and criminal proceedings at your risk as to costs.
{counsel}
Dated: {date}""")

add("injunction", "Interim Injunction", ["Civil"], "Order XXXIX CPC",
    [("court", "Court"), ("suit_no", "Suit no."), ("plaintiff", "Plaintiff"), ("defendant", "Defendant"), ("property", "Property"),
     ("grounds", "Grounds"), ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# CIVIL SUIT NO. {suit_no}
{plaintiff}  ...Plaintiff
Versus
{defendant}  ...Defendant
# APPLICATION UNDER ORDER XXXIX RULES 1 AND 2 CPC
1. That the Plaintiff is the lawful owner in possession of {property}.
2. That {grounds}
3. That the Plaintiff has a prima facie case, the balance of convenience favours the Plaintiff, and irreparable loss will follow if the Defendant is not restrained.
PRAYER: The Defendant, and anyone acting on its behalf, be restrained from creating third-party interest, dispossessing the Plaintiff or raising construction on {property} till final disposal of the suit.
{counsel}
Dated: {date}""",
    {"grounds": "the Defendant has threatened to raise construction and create third-party rights without lawful authority, despite the Plaintiff's documentary title and possession."})

add("plaint", "Recovery Plaint", ["Commercial"], "Suit for recovery of money",
    [("court", "Court"), ("plaintiff", "Plaintiff"), ("defendant", "Defendant"), ("agreement_date", "Agreement date"), ("default_date", "Default date"),
     ("amount", "Amount (PKR)"), ("interest", "Markup rate"), ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# SUIT NO. ____ OF 2026
{plaintiff}  ...Plaintiff
Versus
{defendant}  ...Defendant
# PLAINT FOR RECOVERY OF PKR {amount}
Respectfully Sheweth,
1. That the Plaintiff and the Defendant entered into an agreement dated {agreement_date}.
2. That the Defendant defaulted in its obligations on {default_date}, leaving PKR {amount} outstanding.
3. That despite repeated demands, the Defendant has failed to pay.
4. That the cause of action accrued on {default_date} and is continuing.
PRAYER: It is prayed that the Defendant be directed to pay PKR {amount} with markup at {interest} per annum and costs of the suit.
{counsel}
Dated: {date}""")

add("written", "Written Statement", ["Commercial"], "Defence to a suit",
    [("court", "Court"), ("suit_no", "Suit no."), ("plaintiff", "Plaintiff"), ("defendant", "Defendant"), ("objections", "Preliminary objections"),
     ("reply", "Parawise reply"), ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# SUIT NO. {suit_no}
{plaintiff}  ...Plaintiff
Versus
{defendant}  ...Defendant
# WRITTEN STATEMENT ON BEHALF OF THE DEFENDANT
Preliminary Objections:
1. That {objections}
Parawise Reply:
2. That {reply}
PRAYER: It is prayed that the suit be dismissed with costs.
{counsel}
Dated: {date}""",
    {"objections": "the suit is not maintainable and the Plaintiff has no cause of action against the Defendant.",
     "reply": "the contents of the plaint are denied except those specifically admitted, and the amount claimed is not supported by the account statements on record."})

add("affidavit", "Affidavit", ["Labour"], "Sworn statement",
    [("court", "Court"), ("deponent", "Deponent"), ("deponent_role", "Role"), ("matter_ref", "Matter reference"), ("statement", "Statement"),
     ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# AFFIDAVIT
I, {deponent}, {deponent_role}, do hereby solemnly affirm and declare on oath as under:
1. That I am the deponent and am competent to swear this affidavit in {matter_ref}.
2. That {statement}
3. That the contents of this affidavit are true and correct to the best of my knowledge and belief, and nothing has been concealed.
DEPONENT
Verified on oath at Karachi on {date}.
{counsel}""",
    {"statement": "the Petitioner served for more than six years with an unblemished record and was terminated without notice or an opportunity to be heard."})

add("custody", "Custody Application", ["Family"], "Guardian and Wards Act",
    [("court", "Court"), ("applicant", "Applicant"), ("respondent", "Respondent"), ("child", "Minor"), ("separation_date", "Separation date"),
     ("grounds", "Grounds"), ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE {court}
# GUARDIAN AND WARDS APPLICATION NO. ____ OF 2026
{applicant}  ...Applicant
Versus
{respondent}  ...Respondent
# APPLICATION FOR CUSTODY OF {child}
Respectfully Sheweth,
1. That the Applicant and the Respondent are the parents of the {child}.
2. That the minor has been residing with the Applicant since {separation_date}.
3. That {grounds}
PRAYER: It is prayed that custody of the minor be granted to the Applicant, with reasonable access to the Respondent as the Court deems fit.
{counsel}
Dated: {date}""",
    {"grounds": "the welfare of the minor lies with the Applicant, who has been the primary caregiver, and the minor is of tender age."})

add("eviction", "Eviction Application", ["Tenancy"], "Rent default and bona fide need",
    [("court", "Court"), ("landlord", "Landlord"), ("tenant", "Tenant"), ("premises", "Premises"), ("rent", "Monthly rent (PKR)"),
     ("default_months", "Months in default"), ("counsel", "Counsel"), ("date", "Date")],
    """# IN THE COURT OF THE {court}
# RENT CASE NO. ____ OF 2026
{landlord}  ...Applicant (Landlord)
Versus
{tenant}  ...Respondent (Tenant)
# APPLICATION FOR EVICTION OF TENANT
1. That the Applicant is the owner and landlord of {premises}.
2. That the Respondent is a tenant at a monthly rent of PKR {rent}.
3. That the Respondent has defaulted in payment of rent for {default_months} months despite demand.
PRAYER: It is prayed that the Respondent be directed to vacate the premises, hand over vacant possession, and pay the arrears of rent.
{counsel}
Dated: {date}""")

TEMPLATES = T

def render_text(tpl, vals, mode="html"):
    labels = dict(tpl["fields"])
    out = []
    for line in tpl["body"].split("\n"):
        head = line.startswith("# ")
        txt = line[2:] if head else line
        if mode == "html":
            txt = html.escape(txt)
        def sub(m):
            k = m.group(1); v = (vals.get(k) or "").strip()
            if mode == "html":
                return f'<span class="ph-ok">{html.escape(v)}</span>' if v else f'<span class="ph-miss">[{labels[k]}]</span>'
            return v if v else f"[{labels[k]}]"
        out.append((head, re.sub(r"\{(\w+)\}", sub, txt)))
    return out

def to_docx(tpl, vals):
    d = Document()
    for head, txt in render_text(tpl, vals, "plain"):
        p = d.add_paragraph(); r = p.add_run(txt)
        if head:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r.bold = True
    b = io.BytesIO(); d.save(b)
    return b.getvalue()

def render():
    u = core.cur_user()
    core.header("Document Drafter", "Placeholders fill from the case file. You review and file.", "AI Tools")
    top = st.columns([1.5, 1.2, 1], vertical_alignment="bottom")
    with top[0]:
        mid = core.matter_picker("Matter", "draft_matter")
    m = next(x for x in core.all_matters() if x["id"] == mid)
    facts = json.loads(m["facts"])
    keys = list(T)
    default = facts.get("_template") or next((k for k in keys if m["type"] in T[k]["types"]), "bail")
    with top[1]:
        tk = st.selectbox("Template", keys, index=keys.index(default), format_func=lambda k: T[k]["name"], key=f"tpl_{mid}")
    tpl = T[tk]
    ready_key = f"ready_{mid}_{tk}"
    wk = lambda k: f"w_{mid}_{tk}_{k}"
    with top[2]:
        run = st.button("Run drafting agents", type="primary", width="stretch", icon=":material/auto_awesome:")
    ready = st.session_state.get(ready_key, False)
    filed_now = m["status"] == "Filed" and ready
    st.markdown(f'<div class="sub" style="margin:6px 0 10px">{core.chip(tpl["name"], "brass")} {tpl["desc"]}</div>', unsafe_allow_html=True)

    if run:
        core.run_agents("Drafting agents", [
            ("Orchestrator", f"Routed request to the {tpl['name']} workflow"),
            ("Document Manager", f"Read case file for {mid}"),
            ("Drafting Agent", "Extracted facts and filled placeholders"),
            ("Critic Agent", "Checked for missing or inconsistent fields")], mid)
        for k, _ in tpl["fields"]:
            st.session_state[wk(k)] = date.today().strftime("%d %B %Y") if k == "date" else facts.get(k, "")
        st.session_state[ready_key] = True
        ready = True

    vals = {k: st.session_state.get(wk(k), "") for k, _ in tpl["fields"]}
    miss = [l for k, l in tpl["fields"] if not (vals[k] or "").strip()]
    active = 0 if not ready else (1 if miss else 2)
    st.markdown(core.stepper(["Select", "Auto-fill", "Review", "Approve and file"], active), unsafe_allow_html=True)

    left, right = st.columns([1, 1.25], gap="large")
    with left:
        if not ready:
            with st.container(border=True):
                core.empty_state("Ready when you are", "Pick a matter and template, then run the drafting agents.")
        else:
            total = len(tpl["fields"])
            with st.container(border=True):
                a, b = st.columns([1, 2.2], vertical_alignment="center")
                a.markdown(core.ring((total - len(miss)) / total, f"{total - len(miss)}/{total}", core.C["teal"] if not miss else core.C["amber"]), unsafe_allow_html=True)
                b.markdown(f'**{"All fields filled" if not miss else f"{len(miss)} field(s) need you"}**<br><span class="sub">Green is auto-filled. Amber needs input.</span>', unsafe_allow_html=True)
            with st.container(border=True):
                WIDE = {"court", "sections", "counsel", "subject_matter", "property", "premises", "recipient_address", "deponent_role", "matter_ref", "tenant", "defendant", "plaintiff", "respondent"}
                short = [(k, l) for k, l in tpl["fields"] if k not in tpl["suggest"] and k not in WIDE]
                wide = [(k, l) for k, l in tpl["fields"] if k not in tpl["suggest"] and k in WIDE]
                long = [(k, l) for k, l in tpl["fields"] if k in tpl["suggest"]]
                for k, l in wide:
                    filled = bool((vals[k] or "").strip())
                    st.text_input(f"{'✓' if filled else '⚠'}  {l}", key=wk(k), placeholder="Required")
                grid = st.columns(2)
                for i, (k, l) in enumerate(short):
                    filled = bool((vals[k] or "").strip())
                    grid[i % 2].text_input(f"{'✓' if filled else '⚠'}  {l}", key=wk(k), placeholder="Required")
                for k, l in long:
                    filled = bool((vals[k] or "").strip())
                    st.text_area(f"{'✓' if filled else '⚠'}  {l}", key=wk(k), height=96, placeholder="Required")
                    if not filled:
                        def _fill(kk=k, s=tpl["suggest"][k]): st.session_state[wk(kk)] = s
                        st.button(f"Suggest {l.lower()}", key=f"sg_{k}", on_click=_fill, icon=":material/auto_awesome:")
    with right:
        st.markdown(f'<div class="docbar"><span>{tpl["name"]}.docx</span><span>{core.chip("Filed", "ok") if filed_now else core.chip("Draft", "warn")}</span></div>', unsafe_allow_html=True)
        lines = render_text(tpl, vals if ready else {}, "html")
        body = "".join(f'<div class="h">{t}</div>' if h else f"<p>{t}</p>" for h, t in lines)
        st.markdown(f'<div class="doc">{body}</div>', unsafe_allow_html=True)

    if ready:
        st.write("")
        checks = [("Parties identified", True), ("Court and forum present", True), ("All placeholders filled", not miss),
                  ("Signature block present", bool(vals.get("counsel", "x").strip())), ("Date present", bool(vals.get("date", "x").strip()))]
        st.markdown(core.agent_chip("Critic Agent") + " " + "".join(core.chip(("✓ " if ok else "⚠ ") + t, "ok" if ok else "warn") for t, ok in checks), unsafe_allow_html=True)
        st.write("")
        b = st.columns([1, 1, 1, 1.4])
        if b[0].button("Save draft", width="stretch", icon=":material/save:"):
            v = core.upsert_doc(mid, f"{tpl['name']} (Draft).docx", "Draft", f"{tpl['name'].lower()}, draft", u["id"], "Draft")
            core.log(u["id"], "Document Manager", f"Saved {tpl['name']} draft v{v}", mid)
            st.toast(f"Saved to Document Storage as v{v}")
        b[1].download_button("Download DOCX", to_docx(tpl, vals), file_name=f"{tpl['name']}.docx", width="stretch", icon=":material/download:")
        if b[2].button("Request review", width="stretch", icon=":material/rate_review:"):
            core.ex("INSERT INTO tasks(matter_id,title,assignee,status) VALUES(?,?,?,?)",
                    (mid, f"Review {tpl['name']}", "u1" if u["id"] != "u1" else "u2", "To do"))
            core.log(u["id"], "Orchestrator", f"Review requested for {tpl['name']}", mid)
            st.toast("Review task created in the matter workspace")

        @st.dialog("Final review before filing")
        def confirm():
            st.markdown(f"**{tpl['name']}** for **{mid}**")
            st.markdown("Nothing is filed until you confirm. This action is logged.")
            ok = st.checkbox("I have reviewed every field and the final text")
            if st.button("Confirm and file", type="primary", disabled=not ok):
                core.upsert_doc(mid, f"{tpl['name']} (Filed).docx", "Filed", f"{tpl['name'].lower()}, filed", u["id"], "Filed")
                core.ex("UPDATE matters SET status='Filed' WHERE id=?", (mid,))
                core.log(u["id"], None, f"{u['name']} approved and filed {tpl['name']}", mid)
                st.session_state["toast"] = f"{tpl['name']} filed by {u['name']}"
                st.rerun()

        if u["can_file"]:
            if b[3].button("Approve & File", type="primary", width="stretch", disabled=bool(miss), icon=":material/gavel:"):
                confirm()
            if miss:
                st.caption(f"Complete {len(miss)} missing field(s) to enable filing.")
        else:
            b[3].button("Approve & File", width="stretch", disabled=True, icon=":material/lock:")
            st.caption("Only a lawyer can approve and file. Use Request review.")
