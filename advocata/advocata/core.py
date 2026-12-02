import os, re, json, time, sqlite3, html
from datetime import date, datetime, timedelta
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "advocata.db")
BRAND = "Advocata"
FIRM = "Haider & Associates"
PAGES = {}

C = dict(navy="#1E3A5F", teal="#1F7A6D", green="#2F8F5F", amber="#D9992B", red="#C2473F",
         purple="#6B4FA3", grey="#9AA3B2", ink="#1A2433", brass="#B98A3E")

USERS = {
    "u1": dict(id="u1", name="Ayesha Khan", role="Partner", initials="AK", color="#1E3A5F", can_file=True),
    "u2": dict(id="u2", name="Bilal Raza", role="Associate", initials="BR", color="#1F7A6D", can_file=True),
    "u3": dict(id="u3", name="Sana Malik", role="Paralegal", initials="SM", color="#6B4FA3", can_file=False),
}

AGENTS = {
    "Orchestrator": ("#1E3A5F", "Routes every request to the right agent"),
    "Drafting Agent": ("#1F7A6D", "Fills templates from case facts"),
    "Research Agent": ("#6B4FA3", "Retrieves similar judgments"),
    "Prediction Agent": ("#C2662D", "Finds outcome patterns"),
    "Critic Agent": ("#B98A3E", "Checks citations and gaps"),
    "Document Manager": ("#2F8F5F", "Classifies, tags and files"),
}

STAGES = ["Intake", "Drafting", "Filed", "Hearing", "Judgment"]
STAGE_OF = {"Intake": 0, "Drafting": 1, "Pleadings": 1, "Filed": 2, "Hearing": 3, "Evidence": 3, "Judgment": 4}

# ---------------------------------------------------------------- database
def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def q(sql, args=()):
    c = conn()
    rows = [dict(r) for r in c.execute(sql, args).fetchall()]
    c.close()
    return rows

def ex(sql, args=()):
    c = conn()
    cur = c.execute(sql, args)
    c.commit()
    last = cur.lastrowid
    c.close()
    return last

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def log(user, agent, action, matter=None, detail=""):
    ex("INSERT INTO activity(ts,user,agent,action,matter_id,detail) VALUES(?,?,?,?,?,?)",
       (now(), user, agent, action, matter, detail))

@st.cache_resource
def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS matters(id TEXT PRIMARY KEY,title TEXT,client TEXT,type TEXT,court TEXT,
        status TEXT,confidential INTEGER,team TEXT,facts TEXT);
    CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY AUTOINCREMENT,matter_id TEXT,name TEXT,
        kind TEXT,tags TEXT,version INTEGER,author TEXT,updated TEXT,size_kb INTEGER,status TEXT);
    CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY AUTOINCREMENT,matter_id TEXT,author TEXT,text TEXT,ts TEXT);
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,matter_id TEXT,title TEXT,assignee TEXT,status TEXT);
    CREATE TABLE IF NOT EXISTS deadlines(id INTEGER PRIMARY KEY AUTOINCREMENT,matter_id TEXT,label TEXT,due TEXT,kind TEXT,total_days INTEGER);
    CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT,ts TEXT,user TEXT,agent TEXT,action TEXT,matter_id TEXT,detail TEXT);
    """)
    c.commit()
    n = c.execute("SELECT COUNT(*) FROM matters").fetchone()[0]
    c.close()
    if n == 0:
        seed()
    return True

def seed():
    t = date.today()
    d = lambda n: (t + timedelta(days=n)).isoformat()
    SHC = "High Court of Sindh at Karachi"
    NIRC = "National Industrial Relations Commission, Karachi"
    matters = [
        ("M-101", "State v. Imran Sheikh", "Imran Sheikh", "Bail", SHC, "Drafting", 0, "u1,u2,u3",
         dict(court=SHC, applicant="Imran Sheikh", father_name="Mushtaq Sheikh", fir_no="412/2026",
              police_station="Gulshan-e-Iqbal", sections="Sections 420, 468, 471 PPC", counsel="Ayesha Khan, Advocate High Court")),
        ("M-102", "Apex Bank v. Rizwan Textiles", "Rizwan Textiles (Pvt) Ltd", "Commercial", "Banking Court No. II, Karachi", "Hearing", 0, "u1,u2",
         dict(_template="written", court="Banking Court No. II, Karachi", suit_no="CS 88/2026", plaintiff="Apex Bank Ltd",
              defendant="Rizwan Textiles (Pvt) Ltd", counsel="Bilal Raza, Advocate High Court")),
        ("M-103", "Noor v. Noor (Custody)", "Fatima Noor", "Family", "Family Court (West), Karachi", "Evidence", 1, "u1,u2",
         dict(court="Family Court (West), Karachi", applicant="Fatima Noor", respondent="Imtiaz Noor",
              child="minor Zain Noor", counsel="Ayesha Khan, Advocate High Court")),
        ("M-104", "Malik Estates v. Karachi Developers", "Malik Estates (Pvt) Ltd", "Civil", SHC, "Drafting", 0, "u1,u2,u3",
         dict(court=SHC, plaintiff="Malik Estates (Pvt) Ltd", defendant="Karachi Developers Ltd",
              property="Plot 14-C, Block 7, Clifton, Karachi", counsel="Bilal Raza, Advocate High Court")),
        ("M-105", "Zafar Industries Labour Dispute", "Zafar Industries", "Labour", NIRC, "Pleadings", 1, "u1",
         dict(court=NIRC, deponent="Tariq Zafar", deponent_role="Managing Director of Zafar Industries",
              matter_ref="the pending labour dispute", counsel="Ayesha Khan, Advocate High Court")),
        ("M-106", "Habib Traders Notice", "Habib Traders", "Contract", "Pre-litigation", "Drafting", 0, "u2,u3",
         dict(sender="Habib Traders", recipient="Delta Packaging Co.", recipient_address="Plot 22, SITE Area, Karachi",
              subject_matter="Delta Packaging Co. failed to deliver 12,000 units due under the supply agreement dated 3 March 2026",
              deadline_days="15", counsel="Bilal Raza, Advocate High Court")),
        ("M-107", "State v. Hamza Qureshi", "Hamza Qureshi", "Bail", SHC, "Intake", 0, "u1,u2",
         dict(court=SHC, applicant="Hamza Qureshi", father_name="Javed Qureshi", fir_no="97/2026",
              police_station="Clifton", sections="Section 380 PPC", counsel="Bilal Raza, Advocate High Court")),
        ("M-108", "Siddiqui Traders v. Ocean Logistics", "Siddiqui Traders", "Commercial", "District Court (Commercial), Karachi", "Drafting", 0, "u2,u3",
         dict(court="District Court (Commercial), Karachi", plaintiff="Siddiqui Traders", defendant="Ocean Logistics (Pvt) Ltd",
              agreement_date="12 January 2026", amount="4,850,000", interest="12%", counsel="Bilal Raza, Advocate High Court")),
        ("M-109", "Ahmed v. Ahmed (Guardianship)", "Sadia Ahmed", "Family", "Family Court (East), Karachi", "Drafting", 1, "u1,u2",
         dict(court="Family Court (East), Karachi", applicant="Sadia Ahmed", respondent="Kamran Ahmed",
              child="minor Areeba Ahmed", counsel="Ayesha Khan, Advocate High Court")),
        ("M-110", "Karim Rental Eviction", "Abdul Karim", "Tenancy", "Rent Controller (East), Karachi", "Drafting", 0, "u2,u3",
         dict(court="Rent Controller (East), Karachi", landlord="Abdul Karim", tenant="Zubair Traders",
              premises="Shop 5, Ground Floor, Saddar Plaza, Karachi", rent="45,000", counsel="Bilal Raza, Advocate High Court")),
        ("M-111", "Nadia Rauf v. Metro Retail", "Nadia Rauf", "Labour", NIRC, "Filed", 0, "u1,u2,u3",
         dict(court=NIRC, deponent="Nadia Rauf", deponent_role="the Petitioner", matter_ref="the grievance petition against Metro Retail",
              counsel="Ayesha Khan, Advocate High Court")),
        ("M-112", "Ismail Brothers Property Suit", "Ismail Brothers", "Civil", SHC, "Hearing", 0, "u1,u2",
         dict(court=SHC, suit_no="CS 214/2026", plaintiff="Ismail Brothers", defendant="Karachi Building Authority",
              property="Plot 9, Sector 11-B, North Karachi", counsel="Ayesha Khan, Advocate High Court")),
    ]
    for m in matters:
        ex("INSERT INTO matters VALUES(?,?,?,?,?,?,?,?,?)", (*m[:8], json.dumps(m[8])))
    docs = [
        ("M-101", "Bail Application (Draft).docx", "Draft", "bail, 497 CrPC", 2, "u2", "Draft", 38),
        ("M-101", "FIR Copy.pdf", "Evidence", "FIR, police report", 1, "u3", "Final", 212),
        ("M-101", "Vakalatnama.pdf", "Authority", "vakalatnama, client", 1, "u3", "Final", 64),
        ("M-101", "Medical Certificate.pdf", "Evidence", "medical, bail ground", 1, "u3", "Final", 340),
        ("M-102", "Plaint (Apex Bank).pdf", "Pleading", "recovery, banking", 1, "u2", "Final", 96),
        ("M-102", "Loan Agreement.pdf", "Contract", "loan, security", 1, "u1", "Final", 880),
        ("M-102", "Account Statements.xlsx", "Evidence", "statements, ledger", 1, "u2", "Final", 150),
        ("M-103", "Written Statement.docx", "Pleading", "custody, welfare", 2, "u2", "Final", 54),
        ("M-103", "Welfare Report.pdf", "Report", "welfare, child", 1, "u1", "Final", 410),
        ("M-104", "Title Deed.pdf", "Evidence", "title, property", 1, "u1", "Final", 620),
        ("M-104", "Injunction Application (Draft).docx", "Draft", "injunction, order XXXIX", 1, "u3", "Draft", 41),
        ("M-105", "Termination Letter.pdf", "Evidence", "termination, labour", 1, "u1", "Final", 90),
        ("M-105", "Counsel Notes.docx", "Privileged", "privileged, strategy", 4, "u1", "Final", 33),
        ("M-106", "Supply Agreement.pdf", "Contract", "supply, delivery", 1, "u2", "Final", 540),
        ("M-106", "Legal Notice (Draft).docx", "Draft", "notice, default", 1, "u3", "Draft", 29),
        ("M-107", "FIR Copy.pdf", "Evidence", "FIR, theft", 1, "u3", "Final", 180),
        ("M-107", "Client Intake Form.pdf", "General", "intake, client", 1, "u2", "Final", 72),
        ("M-108", "Master Service Agreement.pdf", "Contract", "agreement, logistics", 1, "u2", "Final", 720),
        ("M-108", "Invoices Bundle.pdf", "Evidence", "invoices, amount", 1, "u3", "Final", 1180),
        ("M-109", "Marriage Certificate.pdf", "Evidence", "family, certificate", 1, "u1", "Final", 120),
        ("M-109", "Custody Application (Draft).docx", "Draft", "custody, guardianship", 1, "u2", "Draft", 44),
        ("M-110", "Tenancy Agreement.pdf", "Contract", "tenancy, rent", 1, "u2", "Final", 310),
        ("M-110", "Rent Receipts.pdf", "Evidence", "receipts, arrears", 1, "u3", "Final", 260),
        ("M-111", "Grievance Petition (Filed).docx", "Filed", "labour, petition", 2, "u1", "Filed", 66),
        ("M-111", "Appointment Letter.pdf", "Evidence", "employment, letter", 1, "u3", "Final", 85),
        ("M-112", "Plaint.pdf", "Pleading", "suit, property", 3, "u1", "Final", 140),
        ("M-112", "Site Plan.pdf", "Evidence", "plan, survey", 1, "u2", "Final", 760),
    ]
    for i, dd in enumerate(docs):
        ex("INSERT INTO documents(matter_id,name,kind,tags,version,author,updated,size_kb,status) VALUES(?,?,?,?,?,?,?,?,?)",
           (dd[0], dd[1], dd[2], dd[3], dd[4], dd[5], (datetime.now() - timedelta(days=i % 11, hours=i)).strftime("%Y-%m-%d %H:%M"), dd[7], dd[6]))
    tasks = [
        ("M-101", "Collect FIR date and arrest memo", "u3", "In progress"), ("M-101", "Review bail grounds", "u2", "To do"),
        ("M-101", "Verify surety documents", "u3", "Done"), ("M-102", "Prepare written statement", "u2", "In progress"),
        ("M-102", "Reconcile account statements", "u3", "To do"), ("M-103", "Cross-examination outline", "u2", "To do"),
        ("M-104", "Obtain updated site photographs", "u3", "To do"), ("M-104", "Finalize injunction grounds", "u2", "In progress"),
        ("M-105", "Draft affidavit for director", "u1", "In progress"), ("M-106", "Confirm outstanding amount with client", "u3", "To do"),
        ("M-106", "Review notice draft", "u2", "To do"), ("M-107", "Client meeting at Clifton station", "u2", "To do"),
        ("M-108", "Compute markup on invoices", "u3", "In progress"), ("M-108", "Verify agreement date", "u2", "Done"),
        ("M-109", "Collect school records of minor", "u2", "To do"), ("M-110", "Prepare rent arrears schedule", "u3", "In progress"),
        ("M-111", "Prepare for first hearing", "u1", "In progress"), ("M-112", "Review defendant reply", "u2", "To do"),
    ]
    for tk in tasks:
        ex("INSERT INTO tasks(matter_id,title,assignee,status) VALUES(?,?,?,?)", tk)
    comments = [
        ("M-101", "u2", "FIR date is missing from the file. Sana, can you confirm with the client?", 30),
        ("M-101", "u3", "Checking the arrest memo now. Will upload today.", 26),
        ("M-104", "u1", "Please add the possession evidence to the grounds.", 20),
        ("M-106", "u3", "Client says the outstanding amount is still being reconciled.", 12),
        ("M-102", "u2", "Bank filed its plaint. Written statement is in progress.", 8),
        ("M-108", "u3", "Invoice total matches the client ledger.", 15),
        ("M-110", "u2", "Tenant paid nothing since June. Need receipts for the schedule.", 22),
        ("M-111", "u1", "Petition filed. First hearing date awaited.", 5),
    ]
    for cm in comments:
        ex("INSERT INTO comments(matter_id,author,text,ts) VALUES(?,?,?,?)",
           (cm[0], cm[1], cm[2], (datetime.now() - timedelta(hours=cm[3])).strftime("%Y-%m-%d %H:%M")))
    dl = [
        ("M-101", "Bail hearing", d(9), "Hearing", 0), ("M-101", "File counter-affidavit", d(3), "Filing", 0),
        ("M-102", "Written statement due", d(5), "Filing", 0), ("M-102", "Next hearing", d(14), "Hearing", 0),
        ("M-102", "Execution petition limitation", d(48), "Limitation", 90), ("M-103", "Evidence submission", d(6), "Filing", 0),
        ("M-104", "File injunction application", d(2), "Filing", 0), ("M-104", "Hearing", d(30), "Hearing", 0),
        ("M-105", "Appeal limitation period", d(11), "Limitation", 30), ("M-106", "Notice reply window ends", d(22), "Limitation", 30),
        ("M-107", "Bail application to be filed", d(4), "Filing", 0), ("M-108", "Suit filing target", d(12), "Filing", 0),
        ("M-109", "Mediation session", d(8), "Hearing", 0), ("M-110", "Eviction notice period ends", d(17), "Limitation", 30),
        ("M-111", "First hearing", d(10), "Hearing", 0), ("M-112", "Arguments", d(7), "Hearing", 0),
    ]
    for x in dl:
        ex("INSERT INTO deadlines(matter_id,label,due,kind,total_days) VALUES(?,?,?,?,?)", x)
    acts = [
        (40, "u2", "Drafting Agent", "Drafted bail application", "M-101"), (36, "u3", "Document Manager", "Filed FIR Copy.pdf", "M-101"),
        (30, "u2", "Critic Agent", "Flagged missing FIR date", "M-101"), (22, "u1", "Research Agent", "Retrieved 5 similar judgments", "M-104"),
        (18, "u2", "Document Manager", "Versioned Plaint.pdf to v3", "M-112"), (10, "u3", "Drafting Agent", "Prefilled legal notice", "M-106"),
        (8, "u2", "Prediction Agent", "Computed recovery suit outcome pattern", "M-108"), (6, "u1", "Orchestrator", "Shared M-104 with Sana Malik", "M-104"),
    ]
    for a in acts:
        ex("INSERT INTO activity(ts,user,agent,action,matter_id,detail) VALUES(?,?,?,?,?,?)",
           ((datetime.now() - timedelta(hours=a[0])).strftime("%Y-%m-%d %H:%M"), a[1], a[2], a[3], a[4], ""))

# ---------------------------------------------------------------- access
def cur_user():
    return USERS.get(st.session_state.get("uid"))

def can_see(user, m):
    if user["role"] == "Partner":
        return True
    if user["id"] not in m["team"].split(","):
        return False
    if m["confidential"] and user["role"] == "Paralegal":
        return False
    return True

def why_denied(user, m):
    if user["id"] not in m["team"].split(","):
        return "Not on the matter team"
    if m["confidential"] and user["role"] == "Paralegal":
        return "Confidential matter, lawyers only"
    return ""

def all_matters():
    return q("SELECT * FROM matters ORDER BY id")

def visible_matters(user=None):
    user = user or cur_user()
    return [m for m in all_matters() if can_see(user, m)]

def matter_picker(label="Matter", key="mp", allow_all=False):
    ms = visible_matters()
    ids = [m["id"] for m in ms]
    names = {m["id"]: f'{m["id"]}  {m["title"]}' for m in ms}
    opts = (["ALL"] if allow_all else []) + ids
    cur = st.session_state.get("cur_matter", ids[0] if ids else None)
    idx = opts.index(cur) if cur in opts else 0
    sel = st.selectbox(label, opts, index=idx, key=key,
                       format_func=lambda x: "All matters" if x == "ALL" else names[x])
    if sel != "ALL":
        st.session_state["cur_matter"] = sel
    return sel

def uname(uid):
    return USERS.get(uid, {}).get("name", uid or "System")

def days_left(due):
    return (date.fromisoformat(due) - date.today()).days

# ---------------------------------------------------------------- html components
CHIP = dict(ok=("#E3F3EA", "#1D6B43"), warn=("#FBEFD3", "#8A5A00"), bad=("#F9E1DF", "#9B2F28"),
            info=("#E4ECF7", "#1E3A5F"), grey=("#EFEDE6", "#5E6676"), purple=("#EDE7F7", "#54388F"),
            teal=("#DDF0EC", "#14594F"), brass=("#F6EBD3", "#7A5A1E"))

def chip(text, kind="grey"):
    bg, fg = CHIP[kind]
    return f'<span class="chip" style="background:{bg};color:{fg}">{html.escape(str(text))}</span>'

def agent_chip(name):
    col = AGENTS.get(name, ("#5E6676", ""))[0]
    return f'<span class="chip" style="background:{col}14;color:{col};border:1px solid {col}38">{html.escape(name)}</span>'

def avatar(uid, size=30):
    u = USERS[uid]
    return (f'<span class="avatar" style="width:{size}px;height:{size}px;background:{u["color"]};'
            f'font-size:{int(size*0.38)}px">{u["initials"]}</span>')

def avatars(ids, size=28):
    return '<span class="avstack">' + "".join(avatar(i, size) for i in ids) + "</span>"

def kpi(label, value, sub="", color=None, icon=""):
    col = color or C["ink"]
    st.markdown(f'<div class="kpi"><div class="kbar" style="background:{col}"></div><div class="l">{label}</div>'
                f'<div class="v" style="color:{col}">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)

def header(title, sub="", crumb=""):
    u = cur_user()
    right = ""
    if u:
        soon = 0
        try:
            ids = [m["id"] for m in visible_matters()]
            soon = sum(1 for d in q("SELECT due FROM deadlines WHERE matter_id IN (%s)" % ",".join("?" * len(ids)), ids) if 0 <= days_left(d["due"]) <= 3) if ids else 0
        except Exception:
            pass
        right = (f'<div class="topchips"><span class="datechip">{date.today().strftime("%a, %d %b %Y")}</span>'
                 f'<span class="bell">Reminders<b>{soon}</b></span>{avatar(u["id"], 34)}</div>')
    st.markdown(f'<div class="phead"><div><div class="crumb">{BRAND}{"  /  " + crumb if crumb else ""}</div>'
                f'<div class="ptitle">{title}</div><div class="psub">{sub}</div></div>{right}</div>', unsafe_allow_html=True)

def banner(text, kind="info"):
    bg, fg = CHIP[kind]
    st.markdown(f'<div class="banner" style="background:{bg};color:{fg}">{text}</div>', unsafe_allow_html=True)

def stage_tracker(idx):
    out = []
    for i, s in enumerate(STAGES):
        cls = "done" if i < idx else "cur" if i == idx else ""
        out.append(f'<div class="st {cls}"><i></i><span>{s}</span></div>')
    return '<div class="tracker">' + "".join(out) + "</div>"

def stepper(steps, active):
    out = []
    for i, s in enumerate(steps):
        cls = "done" if i < active else "cur" if i == active else ""
        out.append(f'<div class="step {cls}"><b>{"✓" if i < active else i + 1}</b><span>{s}</span></div>')
    return '<div class="stepper">' + '<div class="sline"></div>'.join(out) + "</div>"

def ring(pct, label, color=None):
    col = color or C["teal"]
    r = 34; circ = 2 * 3.1416 * r
    return (f'<svg width="92" height="92" viewBox="0 0 92 92"><circle cx="46" cy="46" r="{r}" fill="none" stroke="#EFEDE6" stroke-width="9"/>'
            f'<circle cx="46" cy="46" r="{r}" fill="none" stroke="{col}" stroke-width="9" stroke-linecap="round" '
            f'stroke-dasharray="{circ * pct:.1f} {circ:.1f}" transform="rotate(-90 46 46)"/>'
            f'<text x="46" y="51" text-anchor="middle" font-size="17" font-weight="700" fill="#1A2433">{label}</text></svg>')

def week_strip(dls):
    t = date.today()
    tiles = []
    for i in range(7):
        day = t + timedelta(days=i)
        items = [x for x in dls if x["due"] == day.isoformat()]
        dots = "".join(f'<i style="background:{ {"Hearing": C["navy"], "Filing": C["amber"], "Limitation": C["red"]}[x["kind"]] }"></i>' for x in items[:4])
        tiles.append(f'<div class="wk {"today" if i == 0 else ""}"><small>{day.strftime("%a")}</small><b>{day.day}</b><div class="dots">{dots or "&nbsp;"}</div></div>')
    return '<div class="week">' + "".join(tiles) + "</div>"

def empty_state(title, text):
    st.markdown(f'<div class="empty"><svg width="64" height="64" viewBox="0 0 64 64"><rect x="10" y="8" width="38" height="48" rx="6" fill="#fff" stroke="#D9D3C4" stroke-width="2"/>'
                f'<path d="M18 20h22M18 29h22M18 38h14" stroke="#D9D3C4" stroke-width="3" stroke-linecap="round"/><circle cx="46" cy="44" r="10" fill="#F6EBD3" stroke="#B98A3E" stroke-width="2"/>'
                f'<path d="M42 44h8M46 40v8" stroke="#B98A3E" stroke-width="2.4" stroke-linecap="round"/></svg><b>{title}</b><span>{text}</span></div>', unsafe_allow_html=True)

def style_fig(fig, h=300):
    fig.update_layout(template="plotly_white", height=h, margin=dict(l=10, r=10, t=24, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Calibri, Arial, sans-serif", size=12, color=C["ink"]),
                      legend=dict(orientation="h", y=-0.14))
    return fig

def show(fig, key=None):
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})

def run_agents(title, steps, matter=None):
    uid = st.session_state.get("uid")
    with st.status(title, expanded=True) as s:
        for agent, text in steps:
            ph = st.empty()
            ph.markdown(f"{agent_chip(agent)} &nbsp;{text} ...", unsafe_allow_html=True)
            time.sleep(0.5)
            ph.markdown(f"{agent_chip(agent)} &nbsp;{text} &nbsp;✓", unsafe_allow_html=True)
            log(uid, agent, text, matter)
        s.update(label=f"{title}: done", state="complete", expanded=False)

def upsert_doc(matter_id, name, kind, tags, author, status, size=40):
    row = q("SELECT * FROM documents WHERE matter_id=? AND name=?", (matter_id, name))
    if row:
        ex("UPDATE documents SET version=version+1, updated=?, author=?, status=? WHERE id=?", (now(), author, status, row[0]["id"]))
        return row[0]["version"] + 1
    ex("INSERT INTO documents(matter_id,name,kind,tags,version,author,updated,size_kb,status) VALUES(?,?,?,?,?,?,?,?,?)",
       (matter_id, name, kind, tags, 1, author, now(), size, status))
    return 1

CSS = """
<style>
:root{--bg:#F8F6F1;--line:#E8E4DA;--ink:#1A2433;--muted:#6E7787;--navy:#1E3A5F;--brass:#B98A3E}
.stApp{font-family:Calibri,Arial,sans-serif;color:var(--ink);
  background:radial-gradient(900px 420px at 92% -8%,#FFF3D9 0%,rgba(255,243,217,0) 62%),radial-gradient(700px 380px at -5% 105%,#E9F0F8 0%,rgba(233,240,248,0) 60%),#F8F6F1;}
[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:1.6rem;max-width:1320px;}
h1,h2,h3{letter-spacing:-.01em;}
.stApp,.stApp div,.stApp p,.stApp label,.stApp button,.stApp input,.stApp textarea,.stApp li,.stApp a,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp span:not([data-testid*="Icon"]):not([class*="Icon"]):not([class*="icon"]){font-family:Calibri,Arial,sans-serif !important;}
.stApp .doc,.stApp .doc *{font-family:"Times New Roman",Times,serif !important;}
section[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid var(--line);}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a{border-radius:10px;}
.phead{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:18px;}
.crumb{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--brass);font-weight:700;}
.ptitle{font-family:Calibri,Arial,sans-serif;font-size:36px;font-weight:600;letter-spacing:-.02em;line-height:1.1;margin-top:4px;}
.psub{color:var(--muted);font-size:14.5px;margin-top:4px;}
.topchips{display:flex;gap:10px;align-items:center;}
.datechip{background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 14px;font-size:12.5px;font-weight:600;color:#44506A;}
.bell{background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 8px 6px 14px;font-size:12.5px;font-weight:600;color:#44506A;}
.bell b{background:var(--navy);color:#fff;border-radius:999px;padding:1px 8px;margin-left:8px;font-size:11.5px;}
.kpi{position:relative;background:#fff;border:1px solid var(--line);border-radius:18px;padding:16px 20px 14px 22px;box-shadow:0 1px 2px rgba(26,36,51,.04),0 8px 24px rgba(26,36,51,.03);overflow:hidden;}
.kpi .kbar{position:absolute;left:0;top:0;bottom:0;width:5px;}
.kpi .l{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.09em;font-weight:700;}
.kpi .v{font-family:Calibri,Arial,sans-serif;font-size:36px;font-weight:600;line-height:1.15;margin-top:2px;}
.kpi .s{font-size:12px;color:var(--muted);}
.chip{display:inline-block;padding:3px 11px;border-radius:999px;font-size:11.8px;font-weight:700;margin:1px 4px 1px 0;white-space:nowrap;}
.avatar{display:inline-flex;align-items:center;justify-content:center;border-radius:50%;color:#fff;font-weight:700;margin-right:6px;vertical-align:middle;border:2px solid #fff;box-shadow:0 0 0 1px #E8E4DA;}
.avstack .avatar{margin-right:-8px;}
.avstack{margin-right:10px;}
.banner{border-radius:12px;padding:10px 16px;font-size:13px;font-weight:600;margin-bottom:12px;}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin-bottom:10px;box-shadow:0 1px 2px rgba(26,36,51,.04);transition:box-shadow .15s,transform .15s;}
.card:hover{box-shadow:0 10px 28px rgba(26,36,51,.08);transform:translateY(-1px);}
.card .t{font-weight:700;}
.card .m{font-size:12.5px;color:var(--muted);}
.feed{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid #F0EDE5;font-size:13.5px;}
.feed:last-child{border-bottom:none;}
.sub{font-size:12px;color:var(--muted);}
.sect{font-family:Calibri,Arial,sans-serif;font-size:20px;font-weight:600;margin:6px 0 8px;}
.tracker{display:flex;align-items:flex-start;margin:10px 0 4px;}
.tracker .st{flex:1;text-align:center;position:relative;font-size:11px;color:#9AA3B2;font-weight:600;}
.tracker .st i{display:block;width:12px;height:12px;border-radius:50%;background:#E3DFD3;margin:0 auto 5px;position:relative;z-index:2;}
.tracker .st:not(:last-child)::after{content:"";position:absolute;top:5px;left:50%;width:100%;height:2px;background:#E3DFD3;z-index:1;}
.tracker .st.done i,.tracker .st.done::after{background:var(--navy);}
.tracker .st.done{color:var(--navy);}
.tracker .st.cur i{background:#fff;border:3px solid var(--brass);width:14px;height:14px;margin-top:-1px;}
.tracker .st.cur{color:var(--ink);}
.stepper{display:flex;align-items:center;background:#fff;border:1px solid var(--line);border-radius:16px;padding:12px 18px;margin-bottom:16px;}
.step{display:flex;align-items:center;gap:9px;font-size:13px;font-weight:700;color:#9AA3B2;white-space:nowrap;}
.step b{width:26px;height:26px;border-radius:50%;background:#EFEDE6;display:inline-flex;align-items:center;justify-content:center;font-size:12px;}
.step.cur{color:var(--ink);}.step.cur b{background:var(--brass);color:#fff;}
.step.done{color:var(--navy);}.step.done b{background:var(--navy);color:#fff;}
.sline{flex:1;height:2px;background:#E8E4DA;margin:0 12px;}
.week{display:flex;gap:8px;}
.wk{flex:1;text-align:center;background:#fff;border:1px solid var(--line);border-radius:14px;padding:9px 4px 6px;}
.wk small{display:block;color:var(--muted);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;}
.wk b{font-family:Calibri,Arial,sans-serif;font-size:22px;font-weight:600;}
.wk.today{background:var(--navy);border-color:var(--navy);}.wk.today small,.wk.today b{color:#fff;}
.wk .dots{height:10px;margin-top:2px;}.wk .dots i{display:inline-block;width:7px;height:7px;border-radius:50%;margin:0 1.5px;}
.todo{display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid #F0EDE5;}
.todo:last-child{border-bottom:none;}
.todo .dot{width:10px;height:10px;border-radius:50%;flex:none;}
.todo .tx{flex:1;font-size:14px;font-weight:600;}
.todo .tx small{display:block;font-weight:500;color:var(--muted);font-size:12px;}
.doc{background:#fff;border:1px solid #E1DCCD;border-radius:6px;padding:46px 56px;font-family:'Times New Roman',Times,serif;font-size:14.8px;
  line-height:1.8;color:#1b2733;box-shadow:0 2px 4px rgba(26,36,51,.05),0 18px 40px rgba(26,36,51,.09);min-height:540px;position:relative;}
.doc .h{text-align:center;font-weight:700;margin:6px 0;letter-spacing:.01em;}
.doc p{margin:7px 0;}
.docbar{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--muted);margin-bottom:8px;font-weight:600;}
.ph-ok{background:#E3F3EA;color:#1D6B43;padding:0 4px;border-radius:4px;}
.ph-miss{background:#FBEFD3;color:#8A5A00;padding:0 4px;border-radius:4px;border:1px dashed #D9992B;}
.empty{text-align:center;padding:34px 10px;color:var(--muted);}
.empty b{display:block;color:var(--ink);font-size:15px;margin-top:8px;}
.hero{background:linear-gradient(135deg,#1E3A5F 0%,#2B5183 100%);color:#fff;border-radius:22px;padding:34px 34px;position:relative;overflow:hidden;min-height:520px;}
.hero,.hero span{color:#fff;}
.hero h1{color:#fff !important;font-size:38px;line-height:1.12;margin:18px 0 12px;font-weight:600;}
.hero p{color:#D6E2F2;font-size:15px;max-width:420px;}
.hero .pt{display:flex;gap:12px;margin:14px 0;align-items:flex-start;color:#EAF1FA;font-size:14px;}
.hero .pt i{flex:none;width:28px;height:28px;border-radius:9px;background:rgba(255,255,255,.14);display:inline-flex;align-items:center;justify-content:center;font-style:normal;color:#F1D79C;font-weight:700;}
.hero::after{content:"";position:absolute;right:-70px;bottom:-70px;width:240px;height:240px;border-radius:50%;background:rgba(255,255,255,.07);}
div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:18px;border-color:var(--line) !important;box-shadow:0 1px 2px rgba(26,36,51,.04);}
section[data-testid="stSidebar"] div[data-testid="stVerticalBlockBorderWrapper"]{background:transparent;box-shadow:none;}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:700;border:1px solid var(--line);transition:all .15s;}
.stButton>button:hover{border-color:var(--navy);color:var(--navy);transform:translateY(-1px);}
.stButton>button[kind="primary"]{background:var(--navy);border-color:var(--navy);color:#fff;}
.stButton>button[kind="primary"]:hover{background:#2B5183;color:#fff;}
div[data-baseweb="select"]>div,.stTextInput input,.stTextArea textarea{border-radius:12px !important;}
button[role="tab"]{font-weight:700;}
</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)
