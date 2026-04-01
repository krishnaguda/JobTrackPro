"""
╔══════════════════════════════════════════════════════════════╗
║  JobTrack Pro — Job Application Tracker + Resume Optimizer  ║
║  Streamlit · Groq AI (optional) · No database needed        ║
╚══════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import pandas as pd
import time
import re
import json
from datetime import datetime, date
from io import StringIO

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="JobTrack Pro",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Status pipeline ───────────────────────────────────────────────────────────
STATUSES = ["Applied", "Screening", "Interview", "Offer", "Rejected", "Withdrawn"]
STATUS_COLORS = {
    "Applied":   "#6366f1", "Screening": "#f59e0b",
    "Interview": "#3b82f6", "Offer":     "#10b981",
    "Rejected":  "#ef4444", "Withdrawn": "#6b7280",
}
STATUS_ICONS = {
    "Applied":   "📤", "Screening": "📞",
    "Interview": "🗣️", "Offer":     "🎉",
    "Rejected":  "❌", "Withdrawn": "🚪",
}

# ── CSS ───────────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
    <style>
    [data-testid="stAppViewContainer"] {
        background:linear-gradient(160deg,#0a0f1e 0%,#0f172a 60%,#0d1117 100%);
        min-height:100vh;
    }
    [data-testid="stHeader"]  { background:transparent !important; }
    [data-testid="stSidebar"] {
        background:linear-gradient(180deg,#0c1022,#111827) !important;
        border-right:1px solid rgba(99,102,241,.2) !important;
    }
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p { color:#c7d2fe !important; }
    .app-title {
        font-size:2.5rem; font-weight:900; letter-spacing:-.02em;
        background:linear-gradient(120deg,#6366f1,#818cf8,#a5b4fc);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        text-align:center; margin-bottom:.15rem;
    }
    .app-sub { text-align:center; color:#64748b; font-size:.95rem; }
    .glowline {
        height:1px;
        background:linear-gradient(90deg,transparent,rgba(99,102,241,.5),transparent);
        margin:1rem 0;
    }
    .metric-card {
        background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.07);
        border-radius:12px; padding:.9rem 1.1rem; text-align:center;
    }
    .metric-num   { font-size:2rem; font-weight:900; line-height:1; }
    .metric-label { font-size:.78rem; color:#64748b; margin-top:.2rem; }
    .status-pill  { display:inline-block; border-radius:20px; padding:.18rem .75rem;
                    font-size:.78rem; font-weight:700; }
    .app-card {
        background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.07);
        border-radius:12px; padding:1rem 1.2rem; margin:.5rem 0;
    }
    .app-company { font-weight:700; color:#e2e8f0; font-size:1rem; }
    .app-role    { color:#94a3b8; font-size:.88rem; }
    .app-date    { color:#475569; font-size:.76rem; }
    .score-bar-bg   { background:rgba(255,255,255,.08); border-radius:8px; height:14px; margin:.4rem 0; }
    .score-bar-fill { height:14px; border-radius:8px; }
    .kw-match {
        display:inline-block; background:rgba(16,185,129,.15);
        border:1px solid rgba(16,185,129,.3); color:#6ee7b7;
        border-radius:8px; padding:.1rem .55rem; font-size:.76rem; margin:.15rem;
    }
    .kw-missing {
        display:inline-block; background:rgba(239,68,68,.12);
        border:1px solid rgba(239,68,68,.28); color:#fca5a5;
        border-radius:8px; padding:.1rem .55rem; font-size:.76rem; margin:.15rem;
    }
    .stButton > button {
        background:linear-gradient(135deg,#6366f1,#4f46e5) !important;
        color:#fff !important; font-weight:700 !important;
        border:none !important; border-radius:9px !important;
        transition:transform .15s,box-shadow .15s !important; width:100% !important;
    }
    .stButton > button:hover {
        transform:translateY(-2px) !important;
        box-shadow:0 6px 20px rgba(99,102,241,.45) !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        background:rgba(99,102,241,.15) !important;
        border:1px solid rgba(99,102,241,.3) !important;
        color:#a5b4fc !important; box-shadow:none !important;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background:rgba(99,102,241,.28) !important; transform:none !important;
    }
    [data-testid="stTabs"] button { font-weight:600 !important; color:#94a3b8 !important; }
    [data-testid="stTabs"] button[aria-selected="true"] {
        color:#818cf8 !important; border-bottom:2px solid #6366f1 !important;
    }
    [data-testid="stExpander"] summary { color:#94a3b8 !important; font-weight:600 !important; }
    .stDownloadButton > button {
        background:linear-gradient(135deg,#10b981,#059669) !important;
        color:#fff !important; font-weight:700 !important;
        border:none !important; border-radius:9px !important; width:100% !important;
    }
    #MainMenu, footer { visibility:hidden; }
    </style>""", unsafe_allow_html=True)


# ── Session state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "applications": [],
        "next_id":      1,
        "resume_text":  "",
        "jd_text":      "",
        "analysis":     None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ── Application CRUD ──────────────────────────────────────────────────────────
def add_application(company, role, date_applied, status, url, salary, notes):
    st.session_state.applications.append({
        "id":           st.session_state.next_id,
        "company":      str(company).strip(),
        "role":         str(role).strip(),
        "date_applied": str(date_applied),
        "status":       status,
        "url":          str(url).strip(),
        "salary":       str(salary).strip(),
        "notes":        str(notes).strip(),
        "added_on":     datetime.now().strftime("%Y-%m-%d %H:%M"),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    st.session_state.next_id += 1


def update_status(app_id, new_status):
    for a in st.session_state.applications:
        if a["id"] == app_id:
            a["status"]       = new_status
            a["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            break


def delete_application(app_id):
    st.session_state.applications = [
        a for a in st.session_state.applications if a["id"] != app_id
    ]


def get_apps_df():
    if not st.session_state.applications:
        return pd.DataFrame()
    return pd.DataFrame(st.session_state.applications)


# ── Dashboard ─────────────────────────────────────────────────────────────────
def render_dashboard():
    apps = st.session_state.applications
    if not apps:
        st.info("📭 No applications yet. Head to the **Tracker** tab to add your first one.")
        return

    total      = len(apps)
    active     = sum(1 for a in apps if a["status"] not in ("Rejected","Withdrawn"))
    interviews = sum(1 for a in apps if a["status"] == "Interview")
    offers     = sum(1 for a in apps if a["status"] == "Offer")
    resp_rate  = round(
        (sum(1 for a in apps if a["status"] != "Applied") / total * 100)
    ) if total else 0

    c1,c2,c3,c4,c5 = st.columns(5)
    for col, num, label, color in [
        (c1, total,           "Total Applied",   "#6366f1"),
        (c2, active,          "Active Pipeline", "#3b82f6"),
        (c3, interviews,      "Interviews",       "#f59e0b"),
        (c4, offers,          "Offers 🎉",        "#10b981"),
        (c5, f"{resp_rate}%", "Response Rate",   "#8b5cf6"),
    ]:
        col.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-num" style="color:{color}">{num}</div>'
            f'<div class="metric-label">{label}</div>'
            f'</div>', unsafe_allow_html=True)

    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)

    # Status bar chart
    status_counts = {s:0 for s in STATUSES}
    for a in apps:
        status_counts[a["status"]] = status_counts.get(a["status"],0) + 1
    chart_df = pd.DataFrame({"Status": list(status_counts.keys()),
                              "Count":  list(status_counts.values())})
    st.markdown("#### 📊 Pipeline Breakdown")
    st.bar_chart(chart_df.set_index("Status"), color="#6366f1", height=220)

    # Recent 5
    st.markdown("#### 🕓 Recent Applications")
    recent = sorted(apps, key=lambda x: x["added_on"], reverse=True)[:5]
    for a in recent:
        color = STATUS_COLORS.get(a["status"], "#6b7280")
        icon  = STATUS_ICONS.get(a["status"], "•")
        st.markdown(
            f'<div class="app-card">'
            f'<span class="app-company">{a["company"]}</span>'
            f' &nbsp;→&nbsp; <span class="app-role">{a["role"]}</span>'
            f'<span style="float:right">'
            f'<span class="status-pill" style="background:{color}22;color:{color};'
            f'border:1px solid {color}44">{icon} {a["status"]}</span></span>'
            f'<br><span class="app-date">Applied: {a["date_applied"]} &nbsp;·&nbsp; '
            f'Updated: {a["last_updated"]}</span>'
            f'</div>', unsafe_allow_html=True)


# ── Tracker ───────────────────────────────────────────────────────────────────
def render_tracker():
    with st.expander("➕ Add New Application",
                     expanded=not bool(st.session_state.applications)):
        with st.form("add_form", clear_on_submit=True):
            r1, r2 = st.columns(2)
            company = r1.text_input("🏢 Company *", placeholder="Google")
            role    = r2.text_input("💼 Role / Title *", placeholder="Senior PM")

            c1, c2, c3 = st.columns(3)
            date_applied = c1.date_input("📅 Applied", value=date.today())
            status       = c2.selectbox("📋 Status", STATUSES)
            salary       = c3.text_input("💰 Salary Range", placeholder="$120k–$150k")

            url   = st.text_input("🔗 Job URL", placeholder="https://...")
            notes = st.text_area("📝 Notes", placeholder="Recruiter name, referral, source…",
                                 height=70)

            if st.form_submit_button("✅ Add Application", use_container_width=True):
                if not company.strip() or not role.strip():
                    st.error("Company and Role are required.")
                else:
                    add_application(company, role, date_applied, status, url, salary, notes)
                    st.success(f"Added: **{company.strip()}** — {role.strip()}")
                    st.rerun()

    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)

    apps = st.session_state.applications
    if not apps:
        st.info("No applications yet. Add one above to get started.")
        return

    # Filters
    fc1, fc2, fc3 = st.columns([2,2,1])
    filter_status = fc1.selectbox("Filter Status", ["All"] + STATUSES, key="f_stat")
    filter_search = fc2.text_input("🔍 Search", placeholder="company or role…", key="f_q")
    sort_by       = fc3.selectbox("Sort", ["Newest","Oldest","Company"], key="f_sort")

    filtered = apps[:]
    if filter_status != "All":
        filtered = [a for a in filtered if a["status"] == filter_status]
    if filter_search.strip():
        q = filter_search.lower()
        filtered = [a for a in filtered
                    if q in a["company"].lower() or q in a["role"].lower()]
    if sort_by == "Newest":
        filtered = sorted(filtered, key=lambda x: x["added_on"], reverse=True)
    elif sort_by == "Oldest":
        filtered = sorted(filtered, key=lambda x: x["added_on"])
    else:
        filtered = sorted(filtered, key=lambda x: x["company"].lower())

    st.markdown(f"**{len(filtered)}** result{'s' if len(filtered)!=1 else ''}")

    for a in filtered:
        color = STATUS_COLORS.get(a["status"], "#6b7280")
        url_link = (f'&nbsp;<a href="{a["url"]}" target="_blank" '
                    f'style="color:#818cf8;font-size:.78rem;">🔗 View Job</a>'
                    if a["url"] else "")
        notes_html = (f'<br><span style="color:#475569;font-size:.8rem;">{a["notes"]}</span>'
                      if a["notes"] else "")
        salary_html = f' &nbsp;·&nbsp; {a["salary"]}' if a["salary"] else ""

        col_info, col_status, col_del = st.columns([4,2,1])
        col_info.markdown(
            f'<div class="app-card">'
            f'<span class="app-company">{a["company"]}</span>'
            f' <span class="app-role">· {a["role"]}</span>'
            + url_link +
            f'<br><span class="app-date">Applied: {a["date_applied"]}'
            + salary_html +
            f' &nbsp;·&nbsp; Updated: {a["last_updated"]}</span>'
            + notes_html +
            f'</div>', unsafe_allow_html=True)

        with col_status:
            new_s = st.selectbox(
                "Status", STATUSES,
                index=STATUSES.index(a["status"]),
                key=f"sel_{a['id']}",
                label_visibility="collapsed",
            )
            if new_s != a["status"]:
                update_status(a["id"], new_s)
                st.rerun()

        with col_del:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🗑", key=f"del_{a['id']}", use_container_width=True):
                delete_application(a["id"])
                st.rerun()

    # Export
    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)
    df = get_apps_df()
    if not df.empty:
        cols = ["company","role","date_applied","status","salary","url","notes","last_updated"]
        export_df = df[[c for c in cols if c in df.columns]]
        st.download_button(
            "⬇️ Export All as CSV",
            data=export_df.to_csv(index=False),
            file_name=f"job_applications_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )


# ── Resume Optimizer ──────────────────────────────────────────────────────────
TECH_SKILLS = {
    "python","sql","java","javascript","typescript","react","node","aws","azure","gcp",
    "docker","kubernetes","terraform","git","rest","api","graphql","spark","kafka",
    "machine learning","deep learning","nlp","llm","data analysis","tableau","power bi",
    "excel","jira","agile","scrum","product management","project management","roadmap",
    "stakeholder","a/b testing","analytics","go-to-market","revenue","p&l",
    "customer success","salesforce","hubspot","leadership","strategy","communication",
    "collaboration","mentoring","budgeting","forecasting","fastapi","django","flask",
    "postgresql","mongodb","redis","microservices","devops","mlops","pytorch",
    "tensorflow","pandas","numpy","scikit-learn","airflow","dbt","ci/cd",
}

def extract_keywords(text):
    found = set()
    text_lower = text.lower()
    for skill in TECH_SKILLS:
        if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
            found.add(skill)
    for ac in re.findall(r'\b[A-Z]{2,6}\b', text):
        if ac.lower() in TECH_SKILLS:
            found.add(ac.lower())
    return found


def rule_based_analysis(jd_text, resume_text):
    jd_kw     = extract_keywords(jd_text)
    res_kw    = extract_keywords(resume_text)
    matched   = sorted(jd_kw & res_kw)
    missing   = sorted(jd_kw - res_kw)
    score     = round(len(matched) / len(jd_kw) * 100) if jd_kw else 0

    suggestions = []
    if missing:
        top_missing = ", ".join(missing[:8])
        suggestions.append(f"Add missing keywords naturally: {top_missing}.")
    if score < 40:
        suggestions.append("Low match — rewrite key sections mirroring the JD's exact language.")
    elif score < 70:
        suggestions.append("Good start — ensure keywords appear in context (not just a skills list).")
    else:
        suggestions.append("Strong keyword match! Focus on tailoring your accomplishments next.")
    if len(resume_text.split()) < 300:
        suggestions.append("Resume is short (<300 words). Expand bullet points with more detail.")
    if not re.search(r'\d+%|\$\d+|\d+x|\d+ (users|customers|engineers)', resume_text):
        suggestions.append("Add quantified results — e.g. 'Grew user base by 40%' or 'Saved $200k'.")

    return {"score": score, "matched": matched, "missing": missing,
            "suggestions": suggestions, "method": "Rule-based keyword analysis"}


def ai_analysis(jd_text, resume_text, groq_key):
    try:
        from groq import Groq
        client = Groq(api_key=groq_key)
        prompt = (
            "You are an expert career coach and ATS specialist.\n\n"
            f"JOB DESCRIPTION:\n{jd_text[:3000]}\n\n"
            f"RESUME:\n{resume_text[:3000]}\n\n"
            "Respond ONLY in valid JSON — no markdown fences:\n"
            '{"score":<int 0-100>,"summary":"<2 sentences>",'
            '"strengths":["s1","s2","s3"],"gaps":["g1","g2","g3"],'
            '"suggestions":["a1","a2","a3","a4"],'
            '"tailored_headline":"<compelling 1-line headline for this role>"}'
        )
        resp = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role":"user","content":prompt}],
            temperature=0.3, max_tokens=1024,
        )
        raw = resp.choices[0].message.content.strip()
        raw = re.sub(r'^```[a-z]*\s*', '', raw)
        raw = re.sub(r'\s*```$', '', raw)
        result = json.loads(raw)
        result["method"] = "AI analysis (Llama 4 Scout via Groq)"
        return result
    except Exception as e:
        base = rule_based_analysis(jd_text, resume_text)
        base["method"] = f"Rule-based (AI unavailable: {str(e)[:50]})"
        return base


def build_report(analysis, score, matched, missing):
    """Build downloadable markdown report without backslashes in f-strings."""
    nl = "\n"
    matched_lines = nl.join(f"- {k}" for k in matched) or "None detected"
    missing_lines = nl.join(f"- {k}" for k in missing) or "None"
    sugg_lines    = nl.join(f"{i}. {s}" for i,s in
                             enumerate(analysis.get("suggestions",[]),1))
    summary_block = (f"## Summary{nl}{analysis['summary']}{nl}"
                     if analysis.get("summary") else "")
    headline_block = (f"## Suggested Resume Headline{nl}{analysis['tailored_headline']}{nl}"
                      if analysis.get("tailored_headline") else "")
    score_label = "Strong Match" if score>=70 else "Partial Match" if score>=40 else "Weak Match"

    return (
        f"# Resume Fit Analysis Report\n"
        f"Generated: {datetime.now().strftime('%B %d, %Y %H:%M')}\n"
        f"Method: {analysis['method']}\n\n"
        f"## Match Score: {score}% — {score_label}\n\n"
        f"{summary_block}"
        f"## Matched Keywords / Strengths\n{matched_lines}\n\n"
        f"## Missing Keywords / Gaps\n{missing_lines}\n\n"
        f"{headline_block}"
        f"## Actionable Suggestions\n{sugg_lines}\n"
    )


def render_resume_optimizer(groq_key):
    st.markdown("Paste a **job description** and your **resume** to get an instant "
                "ATS fit score, keyword gap analysis, and actionable improvement tips.")

    col_jd, col_cv = st.columns(2, gap="large")
    with col_jd:
        st.markdown("#### 📋 Job Description")
        jd = st.text_area("JD", value=st.session_state.get("jd_text",""),
                          height=280, placeholder="Paste the full job posting here…",
                          label_visibility="collapsed")
        st.session_state["jd_text"] = jd
    with col_cv:
        st.markdown("#### 📄 Your Resume")
        resume = st.text_area("Resume", value=st.session_state.get("resume_text",""),
                              height=280, placeholder="Paste your resume text here…",
                              label_visibility="collapsed")
        st.session_state["resume_text"] = resume

    btn_label = "⚡ Analyse with AI (Groq)" if groq_key else "🔍 Analyse (Rule-based)"
    btn_col, _ = st.columns([2,4])
    with btn_col:
        analyse = st.button(btn_label, use_container_width=True)

    if analyse:
        if not jd.strip() or not resume.strip():
            st.error("⚠️ Paste both a job description and your resume first.")
        else:
            with st.spinner("Analysing fit…"):
                result = ai_analysis(jd, resume, groq_key) if groq_key \
                         else rule_based_analysis(jd, resume)
            st.session_state["analysis"] = result

    analysis = st.session_state.get("analysis")
    if not analysis:
        return

    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)
    st.markdown("### 📊 Analysis Results")

    score       = analysis.get("score", 0)
    score_color = "#10b981" if score>=70 else "#f59e0b" if score>=40 else "#ef4444"
    score_label = "Strong Match ✅" if score>=70 else "Partial Match ⚠️" if score>=40 else "Weak Match ❌"
    matched     = analysis.get("matched") or analysis.get("strengths", [])
    missing     = analysis.get("missing") or analysis.get("gaps", [])

    sc1, sc2 = st.columns([1,3])
    with sc1:
        st.markdown(
            f'<div style="text-align:center;padding:1.2rem;background:rgba(255,255,255,.04);'
            f'border:1px solid rgba(255,255,255,.08);border-radius:14px;">'
            f'<div style="font-size:3rem;font-weight:900;color:{score_color}">{score}%</div>'
            f'<div style="color:{score_color};font-weight:700;font-size:.88rem">{score_label}</div>'
            f'<div style="color:#475569;font-size:.72rem;margin-top:.3rem">{analysis["method"]}</div>'
            f'</div>', unsafe_allow_html=True)
    with sc2:
        st.markdown('<div style="font-size:.85rem;color:#94a3b8">Match Score</div>',
                    unsafe_allow_html=True)
        st.markdown(
            f'<div class="score-bar-bg">'
            f'<div class="score-bar-fill" style="width:{score}%;background:{score_color}"></div>'
            f'</div>', unsafe_allow_html=True)
        if analysis.get("summary"):
            st.info(f"💡 {analysis['summary']}")
        if analysis.get("tailored_headline"):
            st.markdown(
                f'<div style="background:rgba(99,102,241,.1);border:1px solid rgba(99,102,241,.3);'
                f'border-radius:10px;padding:.7rem 1rem;color:#a5b4fc;font-weight:600;font-size:.9rem;">'
                f'✏️ Suggested Headline: {analysis["tailored_headline"]}</div>',
                unsafe_allow_html=True)

    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)

    kw1, kw2 = st.columns(2)
    with kw1:
        st.markdown(f"**✅ Matched / Strengths** ({len(matched)})")
        chips = "".join(f'<span class="kw-match">{k}</span>' for k in matched)
        st.markdown(chips or "<span style='color:#4b5563'>None detected</span>",
                    unsafe_allow_html=True)
    with kw2:
        st.markdown(f"**❌ Missing / Gaps** ({len(missing)})")
        chips = "".join(f'<span class="kw-missing">{k}</span>' for k in missing)
        st.markdown(chips or "<span style='color:#10b981'>No critical gaps!</span>",
                    unsafe_allow_html=True)

    suggestions = analysis.get("suggestions", [])
    if suggestions:
        st.markdown("#### 🛠️ Actionable Suggestions")
        for i, s in enumerate(suggestions, 1):
            st.markdown(
                f'<div style="background:rgba(255,255,255,.03);border-left:3px solid #6366f1;'
                f'border-radius:0 8px 8px 0;padding:.6rem 1rem;margin:.4rem 0;'
                f'color:#e2e8f0;font-size:.9rem;">'
                f'<strong style="color:#818cf8">{i}.</strong> {s}'
                f'</div>', unsafe_allow_html=True)

    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)
    report = build_report(analysis, score, matched, missing)
    st.download_button(
        "⬇️ Download Analysis Report (.md)",
        data=report,
        file_name=f"resume_analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
        mime="text/markdown",
    )


# ── Sidebar ───────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        if st.button("☰  Hide Sidebar", use_container_width=True):
            st.markdown("""<script>
            const c=window.parent.document.querySelector('[data-testid="collapsedControl"]');
            if(c)c.click();
            </script>""", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("### 🤖 AI (Optional)")
        groq_key = st.text_input(
            "Groq API Key", type="password", placeholder="gsk_…",
            help="Free key → https://console.groq.com/keys")
        if groq_key:
            st.success("✅ AI analysis enabled")
        else:
            st.caption("Rule-based analysis active. Add Groq key for AI mode.")

        st.markdown("---")
        st.markdown("### 📊 Pipeline")
        apps = st.session_state.applications
        if apps:
            for s in STATUSES:
                n = sum(1 for a in apps if a["status"] == s)
                if n:
                    c = STATUS_COLORS[s]
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;'
                        f'padding:.18rem 0;font-size:.84rem;">'
                        f'<span style="color:#94a3b8">{STATUS_ICONS[s]} {s}</span>'
                        f'<span style="color:{c};font-weight:700">{n}</span></div>',
                        unsafe_allow_html=True)
        else:
            st.caption("No applications yet.")

        st.markdown("---")
        st.markdown("### 📥 Import CSV")
        uploaded = st.file_uploader("CSV file", type=["csv"], label_visibility="collapsed")
        if uploaded:
            try:
                df = pd.read_csv(uploaded)
                if {"company","role","date_applied","status"}.issubset(set(df.columns)):
                    for _, row in df.iterrows():
                        add_application(
                            row.get("company",""), row.get("role",""),
                            row.get("date_applied",""), row.get("status","Applied"),
                            row.get("url",""), row.get("salary",""), row.get("notes",""),
                        )
                    st.success(f"Imported {len(df)} rows!")
                    st.rerun()
                else:
                    st.error("Need columns: company, role, date_applied, status")
            except Exception as e:
                st.error(f"Import error: {e}")

        st.markdown("---")
        st.caption("💼 JobTrack Pro · Track smarter, land faster.")

    return groq_key or ""


# ── What This App Solves ──────────────────────────────────────────────────────
def render_what_it_solves():
    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)
    with st.expander("💡 What This App Solves", expanded=False):
        st.markdown("""
**The Real Problem:**
Job seekers applying to multiple roles face two painful gaps:
1. **No visibility** — applications scatter across emails, tabs, and spreadsheets with no clear pipeline view.
2. **Generic resumes** — sending the same resume to every role leads to low callback rates because ATS systems filter out unoptimised applications before a human ever reads them.

**How This App Helps:**
- **Dashboard** shows your full pipeline at a glance — response rate, interview count, offer status.
- **Tracker** centralises every application with live status editing, notes, salary info, and job links — replacing error-prone spreadsheets.
- **Resume Optimizer** scores your resume against any job description using keyword gap analysis and specific improvement suggestions.
- **AI mode** (Groq/Llama) goes deeper: identifies structural weaknesses, suggests a tailored resume headline, and explains exactly what's missing.
- **Export/Import** lets you back up your pipeline as CSV and restore it anytime.

**Why It Matters:**
Research shows tailored resumes are **3× more likely to pass ATS screening**.
The average job seeker applies to 20–50 roles — without a system, follow-ups and status updates fall through the cracks.
This app gives you the structure and intelligence to apply smarter, not just harder.
        """)


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    inject_css()
    init_state()
    groq_key = render_sidebar()

    st.markdown('<div class="app-title">💼 JobTrack Pro</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="app-sub">'
        'Job Application Tracker &nbsp;·&nbsp; Resume Optimizer &nbsp;·&nbsp; Pipeline Analytics'
        '</div>', unsafe_allow_html=True)
    st.markdown('<div class="glowline"></div>', unsafe_allow_html=True)

    tab_dash, tab_track, tab_resume = st.tabs([
        "📊 Dashboard", "📋 Tracker", "🎯 Resume Optimizer",
    ])

    with tab_dash:
        render_dashboard()
    with tab_track:
        render_tracker()
    with tab_resume:
        render_resume_optimizer(groq_key)

    render_what_it_solves()

    st.markdown(
        '<div style="text-align:center;color:#1e293b;font-size:.75rem;padding:.5rem 0;">'
        '💼 JobTrack Pro · Track smarter, land faster · Built with Streamlit'
        '</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
