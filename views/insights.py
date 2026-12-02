import streamlit as st
import plotly.graph_objects as go
import core
from core import C

CATS = {
    "Bail": ["No prior convictions", "Delay in FIR", "Weak or contradictory evidence", "Sole breadwinner",
             "Co-accused on bail", "Medical grounds", "Non-prohibitory offence"],
    "Family custody": ["Child under 7", "Mother primary caregiver", "Father stable income",
                       "Favourable welfare report", "Remarriage of custodian"],
    "Civil injunction": ["Prima facie title", "Balance of convenience", "Irreparable loss shown",
                         "Delay in approaching court", "Applicant in possession"],
    "Recovery suit": ["Written agreement", "Acknowledged debt", "Part payment made", "Limitation issue", "Security or guarantee"],
    "Labour reinstatement": ["Termination without notice", "No inquiry held", "Long service record", "Misconduct proved", "Settlement offered"],
    "Tenancy eviction": ["Default in rent", "Personal bona fide need", "Registered tenancy agreement", "Sub-letting proved", "Long tenancy over 10 years"],
}
MTYPE = {"Bail": "Bail", "Family": "Family custody", "Civil": "Civil injunction", "Commercial": "Recovery suit",
         "Labour": "Labour reinstatement", "Tenancy": "Tenancy eviction"}
# (citation, court, year, category, outcome, factors, note)  SAMPLE DATA
J = [
    ("2019 SHC 214", "Sindh High Court", 2019, "Bail", "Allowed", ["No prior convictions", "Delay in FIR", "Weak or contradictory evidence"], "Four day FIR delay left unexplained."),
    ("2020 LHC 88", "Lahore High Court", 2020, "Bail", "Allowed", ["No prior convictions", "Co-accused on bail", "Non-prohibitory offence"], "Parity with co-accused applied."),
    ("2021 SHC 301", "Sindh High Court", 2021, "Bail", "Dismissed", ["No prior convictions"], "Strong ocular evidence, serious allegation."),
    ("2018 PHC 57", "Peshawar High Court", 2018, "Bail", "Allowed", ["Weak or contradictory evidence", "Co-accused on bail", "Sole breadwinner"], "Contradictions in witness statements."),
    ("2022 SHC 119", "Sindh High Court", 2022, "Bail", "Allowed", ["Delay in FIR", "Weak or contradictory evidence", "Medical grounds"], "Medical record supported release."),
    ("2022 LHC 402", "Lahore High Court", 2022, "Bail", "Dismissed", ["Sole breadwinner"], "Hardship alone not sufficient."),
    ("2023 SHC 77", "Sindh High Court", 2023, "Bail", "Allowed", ["No prior convictions", "Non-prohibitory offence", "Co-accused on bail", "Delay in FIR"], "Further inquiry under Section 497(2)."),
    ("2023 IHC 163", "Islamabad High Court", 2023, "Bail", "Dismissed", ["Delay in FIR", "Medical grounds"], "CCTV evidence outweighed the delay."),
    ("2020 SHC 140", "Sindh High Court", 2020, "Family custody", "Allowed", ["Child under 7", "Mother primary caregiver"], "Welfare of minor favoured mother."),
    ("2021 LHC 266", "Lahore High Court", 2021, "Family custody", "Allowed", ["Child under 7", "Mother primary caregiver", "Favourable welfare report"], "Welfare report was decisive."),
    ("2019 SHC 98", "Sindh High Court", 2019, "Family custody", "Dismissed", ["Father stable income", "Remarriage of custodian"], "Remarriage changed the welfare balance."),
    ("2022 IHC 71", "Islamabad High Court", 2022, "Family custody", "Partly allowed", ["Mother primary caregiver", "Father stable income", "Favourable welfare report"], "Shared access ordered."),
    ("2023 SHC 205", "Sindh High Court", 2023, "Family custody", "Dismissed", ["Remarriage of custodian", "Father stable income"], "Custody retained by father."),
    ("2020 SHC 410", "Sindh High Court", 2020, "Civil injunction", "Allowed", ["Prima facie title", "Balance of convenience", "Irreparable loss shown", "Applicant in possession"], "All three limbs satisfied."),
    ("2021 LHC 133", "Lahore High Court", 2021, "Civil injunction", "Dismissed", ["Delay in approaching court"], "Unexplained delay defeated relief."),
    ("2022 SHC 52", "Sindh High Court", 2022, "Civil injunction", "Allowed", ["Prima facie title", "Irreparable loss shown", "Applicant in possession"], "Possession supported by documents."),
    ("2019 PHC 190", "Peshawar High Court", 2019, "Civil injunction", "Dismissed", ["Delay in approaching court", "Applicant in possession"], "Possession disputed on record."),
    ("2023 SHC 288", "Sindh High Court", 2023, "Civil injunction", "Partly allowed", ["Prima facie title", "Balance of convenience", "Delay in approaching court"], "Status quo order only."),
    ("2021 SHC 76", "Sindh High Court", 2021, "Civil injunction", "Allowed", ["Balance of convenience", "Irreparable loss shown", "Prima facie title"], "Irreparable loss shown on record."),
    ("2020 SHC 512", "Sindh High Court", 2020, "Recovery suit", "Allowed", ["Written agreement", "Acknowledged debt", "Security or guarantee"], "Written acknowledgment proved the debt."),
    ("2021 LHC 340", "Lahore High Court", 2021, "Recovery suit", "Dismissed", ["Limitation issue"], "Suit barred by limitation."),
    ("2022 SHC 207", "Sindh High Court", 2022, "Recovery suit", "Allowed", ["Written agreement", "Part payment made"], "Part payment extended limitation."),
    ("2019 IHC 88", "Islamabad High Court", 2019, "Recovery suit", "Partly allowed", ["Written agreement", "Limitation issue"], "Principal decreed, markup reduced."),
    ("2023 SHC 164", "Sindh High Court", 2023, "Recovery suit", "Allowed", ["Acknowledged debt", "Written agreement", "Part payment made"], "Account statements unchallenged."),
    ("2020 NIRC 41", "NIRC", 2020, "Labour reinstatement", "Allowed", ["Termination without notice", "No inquiry held", "Long service record"], "Termination set aside, no inquiry held."),
    ("2021 SHC 289", "Sindh High Court", 2021, "Labour reinstatement", "Dismissed", ["Misconduct proved"], "Misconduct shown in a fair inquiry."),
    ("2022 LHC 175", "Lahore High Court", 2022, "Labour reinstatement", "Partly allowed", ["Termination without notice", "Settlement offered"], "Compensation instead of reinstatement."),
    ("2023 NIRC 12", "NIRC", 2023, "Labour reinstatement", "Allowed", ["No inquiry held", "Long service record"], "Long service weighed for the worker."),
    ("2019 SHC 330", "Sindh High Court", 2019, "Labour reinstatement", "Dismissed", ["Misconduct proved", "Settlement offered"], "Worker accepted settlement terms."),
    ("2020 SHC 91", "Sindh High Court", 2020, "Tenancy eviction", "Allowed", ["Default in rent", "Registered tenancy agreement"], "Arrears proved from receipts."),
    ("2021 LHC 220", "Lahore High Court", 2021, "Tenancy eviction", "Dismissed", ["Long tenancy over 10 years"], "Need not proved on record."),
    ("2022 SHC 133", "Sindh High Court", 2022, "Tenancy eviction", "Allowed", ["Personal bona fide need", "Registered tenancy agreement"], "Landlord's need established."),
    ("2023 IHC 54", "Islamabad High Court", 2023, "Tenancy eviction", "Allowed", ["Sub-letting proved", "Default in rent"], "Unauthorised sub-letting shown."),
    ("2019 PHC 77", "Peshawar High Court", 2019, "Tenancy eviction", "Dismissed", ["Default in rent", "Long tenancy over 10 years"], "Tender of arrears cured default."),
]
SCORE = {"Allowed": 1.0, "Partly allowed": 0.5, "Dismissed": 0.0}
OC = {"Allowed": C["green"], "Partly allowed": C["amber"], "Dismissed": C["red"]}

def analyse(cat, sel):
    rows = []
    for c, court, yr, cg, out, fac, note in J:
        if cg != cat: continue
        s = set(sel); f = set(fac)
        sim = len(s & f) / len(s | f) if s else 0
        rows.append(dict(cit=f"{c} (Sample)", court=court, year=yr, out=out, fac=fac, note=note, sim=sim, match=sorted(s & f)))
    rows.sort(key=lambda r: -r["sim"])
    w = [r["sim"] + 0.05 for r in rows]
    lean = sum(wi * SCORE[r["out"]] for wi, r in zip(w, rows)) / sum(w)
    dist = {k: sum(wi for wi, r in zip(w, rows) if r["out"] == k) / sum(w) for k in SCORE}
    rel = [r for r in rows if r["sim"] >= 0.25]
    top3 = [r["sim"] for r in rows[:3]]
    conf = max(0.2, min(0.88, 0.22 + 0.05 * len(rel) + 0.30 * (sum(top3) / 3 if top3 else 0)))
    impact = []
    for f in CATS[cat]:
        wi = [r for r in rows if f in r["fac"]]; wo = [r for r in rows if f not in r["fac"]]
        if wi and wo:
            a = sum(SCORE[r["out"]] for r in wi) / len(wi); b = sum(SCORE[r["out"]] for r in wo) / len(wo)
            impact.append((f, round((a - b) * 100), len(wi), ", ".join(r["cit"].replace(" (Sample)", "") for r in wi)))
    return rows, lean, dist, conf, len(rel), impact

def render():
    u = core.cur_user()
    core.header("Case Insights", "Similar judgments and outcome patterns. Every claim links to a judgment.", "AI Tools")
    core.banner("Decision support, not legal advice.  Demo uses sample judgments, not real court data.", "warn")
    a, b = st.columns([1, 2], gap="large")
    with a:
        with st.container(border=True):
            mid = core.matter_picker("Matter", "ins_matter")
            mtype = next(x["type"] for x in core.all_matters() if x["id"] == mid)
            cat = st.selectbox("Case type", list(CATS), index=list(CATS).index(MTYPE.get(mtype, "Bail")), key=f"ins_cat_{mid}")
            run = st.button("Run analysis", type="primary", width="stretch", icon=":material/search:")
    with b:
        with st.container(border=True):
            st.markdown('<div class="sect">Case factors</div>', unsafe_allow_html=True)
            sel = st.pills("Select all that apply", CATS[cat], selection_mode="multi",
                           default=CATS[cat][:2], key=f"fac_{cat}", label_visibility="collapsed")
    if run:
        core.run_agents("Case insights", [
            ("Orchestrator", "Routed request to research and prediction agents"),
            ("Research Agent", f"Retrieved {sum(1 for j in J if j[3]==cat)} {cat.lower()} judgments"),
            ("Prediction Agent", "Computed similarity and outcome pattern"),
            ("Critic Agent", "Verified every citation exists in the corpus")], mid)
        st.session_state["ins_done"] = (cat, tuple(sel or []))
    if st.session_state.get("ins_done") != (cat, tuple(sel or [])):
        core.empty_state("No analysis yet", "Choose factors and press Run analysis.")
        return
    if not sel:
        st.warning("Select at least one factor.")
        return

    rows, lean, dist, conf, nrel, impact = analyse(cat, sel)
    verdict = "Allowed" if lean >= 0.6 else ("Dismissed" if lean <= 0.4 else "Mixed")
    k = st.columns(3)
    with k[0]: core.kpi("Pattern leans", verdict, f"{round(lean*100)}% weighted toward relief", OC.get(verdict, C["amber"]))
    with k[1]: core.kpi("Relevant judgments", nrel, f"of {len(rows)} reviewed", C["navy"])
    with k[2]: core.kpi("Confidence", "High" if conf >= .7 else "Medium" if conf >= .5 else "Low", f"{round(conf*100)}% retrieval confidence", C["teal"])
    st.write("")
    c1, c2, c3 = st.columns([1, 1.1, 1.4])
    with c1:
        with st.container(border=True):
            st.markdown('<div class="sect">Confidence</div>', unsafe_allow_html=True)
            g = go.Figure(go.Indicator(mode="gauge+number", value=round(conf * 100), number=dict(suffix="%"),
                          gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=C["teal"]),
                                     steps=[dict(range=[0, 50], color="#FBE0E0"), dict(range=[50, 70], color="#FFF1CC"), dict(range=[70, 100], color="#DDF3E8")])))
            core.show(core.style_fig(g, 220), "gauge")
    with c2:
        with st.container(border=True):
            st.markdown('<div class="sect">Outcome pattern</div>', unsafe_allow_html=True)
            nz = {k: v for k, v in dist.items() if v > 0.005}
            f = go.Figure(go.Pie(labels=list(nz), values=[round(v * 100) for v in nz.values()], hole=.6,
                                 marker=dict(colors=[OC[x] for x in nz]), textinfo="percent"))
            f.update_layout(showlegend=True)
            core.show(core.style_fig(f, 220), "pie")
    with c3:
        with st.container(border=True):
            st.markdown('<div class="sect">Similarity to your factors</div>', unsafe_allow_html=True)
            top = rows[:6][::-1]
            f = go.Figure(go.Bar(y=[r["cit"].replace(" (Sample)", "") for r in top], x=[round(r["sim"] * 100) for r in top], orientation="h",
                                 marker_color=[OC[r["out"]] for r in top], text=[r["out"] for r in top], textposition="inside"))
            f.update_xaxes(title="Similarity %")
            core.show(core.style_fig(f, 220), "sim")
    with st.container(border=True):
        st.markdown("**Factor impact** (change in relief rate when the factor is present). Hover for source judgments.")
        im = sorted(impact, key=lambda x: x[1])
        f = go.Figure(go.Bar(y=[i[0] for i in im], x=[i[1] for i in im], orientation="h",
                             marker_color=[C["green"] if i[1] >= 0 else C["red"] for i in im],
                             text=[f"{i[1]:+d} pts  (n={i[2]})" for i in im], textposition="outside",
                             customdata=[i[3] for i in im], hovertemplate="%{y}<br>Source: %{customdata}<extra></extra>"))
        f.update_xaxes(range=[-120, 120], title="Percentage points")
        core.show(core.style_fig(f, 90 + 38 * len(im)), "impact")

    st.markdown('<div class="sect">Source judgments</div>', unsafe_allow_html=True)
    for r in rows[:5]:
        chips = "".join(core.chip(x, "ok") for x in r["match"]) or core.chip("No factor match", "grey")
        pct = round(r["sim"] * 100)
        st.markdown(f'<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><div class="t">{r["cit"]} {core.chip(r["out"], {"Allowed":"ok","Dismissed":"bad","Partly allowed":"warn"}[r["out"]])}</div>'
                    f'<div style="width:140px"><div class="sub" style="text-align:right">{pct}% similar</div><div style="height:6px;background:#EFEDE6;border-radius:6px"><div style="height:6px;width:{pct}%;background:{OC[r["out"]]};border-radius:6px"></div></div></div></div>'
                    f'<div class="m">{r["court"]}  ·  {r["year"]}</div>'
                    f'<div style="margin:6px 0">{chips}</div><div class="m">{r["note"]}</div></div>', unsafe_allow_html=True)
    if st.button("Attach summary to matter", icon=":material/attach_file:"):
        core.upsert_doc(mid, "Case Insights Summary.pdf", "Report", f"insights, {cat.lower()}", u["id"], "Final", 120)
        core.log(u["id"], "Document Manager", "Attached Case Insights Summary", mid)
        st.toast(f"Saved to {mid} in Document Storage")
