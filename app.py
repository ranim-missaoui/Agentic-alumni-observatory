"""
app.py – Alumni Observatory Dashboard
Intelligent Alumni Observatory – HIDE Project
"""
import json
import os
import sys
import sqlite3

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in [_HERE, os.path.join(_HERE, "db"), os.path.join(_HERE, "agents")]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from db.db_init import get_connection, init_db

DATA_DIR = os.path.join(_HERE, "data")

st.set_page_config(
    page_title="Alumni Observatory",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Design System ─────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

  /* ── Base reset ── */
  html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
  }

  .main { background: #0a0a0f; }
  .block-container { padding: 2rem 2.5rem 4rem; max-width: 1400px; }

  /* ── Sidebar ── */
  section[data-testid="stSidebar"] {
    background: #0e0e16 !important;
    border-right: 1px solid #1e1e2e;
  }
  section[data-testid="stSidebar"] * { color: #c8c8d8 !important; }
  section[data-testid="stSidebar"] .stRadio label {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #6e6e8e !important;
    transition: color 0.2s;
  }
  section[data-testid="stSidebar"] .stRadio label:hover { color: #e8d5b7 !important; }

  /* ── Page title ── */
  .page-header {
    display: flex;
    align-items: baseline;
    gap: 1rem;
    margin-bottom: 2.5rem;
    padding-bottom: 1.5rem;
    border-bottom: 1px solid #1e1e2e;
  }
  .page-header h1 {
    font-family: 'DM Serif Display', serif;
    font-size: 2.8rem;
    font-weight: 400;
    color: #f0ebe0;
    margin: 0;
    line-height: 1;
    letter-spacing: -0.02em;
  }
  .page-header .subtitle {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.8rem;
    color: #6e6e8e;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    font-weight: 500;
  }

  /* ── KPI cards ── */
  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; margin-bottom: 3rem; }
  .kpi-card {
    background: #0e0e16;
    border: 1px solid #1e1e2e;
    padding: 1.6rem 1.8rem;
    position: relative;
    overflow: hidden;
    transition: border-color 0.3s;
  }
  .kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, #c8a96e, #e8d5b7);
    opacity: 0;
    transition: opacity 0.3s;
  }
  .kpi-card:hover { border-color: #3e3e5e; }
  .kpi-card:hover::before { opacity: 1; }
  .kpi-val {
    font-family: 'DM Serif Display', serif;
    font-size: 3rem;
    color: #e8d5b7;
    line-height: 1;
    margin-bottom: 0.4rem;
    letter-spacing: -0.03em;
  }
  .kpi-lbl {
    font-size: 0.72rem;
    color: #5e5e7e;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    font-weight: 500;
  }
  .kpi-icon {
    position: absolute;
    top: 1.4rem; right: 1.6rem;
    font-size: 1.2rem;
    opacity: 0.2;
  }

  /* ── Section labels ── */
  .section-label {
    font-size: 0.7rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #c8a96e;
    font-weight: 600;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.6rem;
  }
  .section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: #1e1e2e;
  }

  /* ── Chart containers ── */
  .chart-box {
    background: #0e0e16;
    border: 1px solid #1e1e2e;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
  }

  /* ── Skill badges ── */
  .badge-wrap { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.5rem; }
  .badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 2px;
    font-size: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 500;
    letter-spacing: 0.02em;
    border: 1px solid;
  }
  .badge-default { background: #141420; color: #9898b8; border-color: #2e2e4e; }
  .badge-blue    { background: #0d1a2e; color: #7eb8e8; border-color: #1e3a5e; }
  .badge-green   { background: #0d2018; color: #7ec8a8; border-color: #1e4030; }
  .badge-amber   { background: #2a1e0a; color: #c8a96e; border-color: #4a3a1a; }
  .badge-red     { background: #2a0e14; color: #e87898; border-color: #5e1e2e; }

  /* ── Alumni table rows ── */
  .stDataFrame { border: 1px solid #1e1e2e !important; }

  /* ── Alumni detail card ── */
  .detail-card {
    background: #0e0e16;
    border: 1px solid #1e1e2e;
    padding: 1.8rem;
    margin-top: 1rem;
  }
  .detail-field { margin-bottom: 1rem; }
  .detail-key {
    font-size: 0.68rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #5e5e7e;
    font-weight: 600;
    margin-bottom: 0.2rem;
  }
  .detail-val {
    font-family: 'DM Sans', sans-serif;
    font-size: 1rem;
    color: #c8c8d8;
    font-weight: 400;
  }

  /* ── Recommendation card ── */
  .rec-card {
    background: #0e0e16;
    border: 1px solid #1e1e2e;
    border-left: 3px solid #c8a96e;
    padding: 1.5rem 1.8rem;
    margin-bottom: 1rem;
  }
  .rec-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 1.2rem;
  }
  .rec-name {
    font-family: 'DM Serif Display', serif;
    font-size: 1.3rem;
    color: #f0ebe0;
    font-style: italic;
  }
  .rec-score {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85rem;
    color: #c8a96e;
    background: #1e1408;
    border: 1px solid #4a3a1a;
    padding: 0.2rem 0.6rem;
  }

  /* ── Gap bar ── */
  .gap-item {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.6rem 0;
    border-bottom: 1px solid #14141e;
  }
  .gap-name {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    color: #e87898;
    width: 160px;
    flex-shrink: 0;
  }
  .gap-bar-bg { flex: 1; height: 4px; background: #1e1e2e; border-radius: 2px; }
  .gap-bar-fill { height: 100%; background: linear-gradient(90deg, #8e2e4e, #e87898); border-radius: 2px; }
  .gap-count { font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #5e5e7e; width: 30px; text-align: right; }

  /* ── Divider ── */
  hr { border-color: #1e1e2e !important; }

  /* ── Streamlit element resets ── */
  .stTabs [data-baseweb="tab-list"] { background: transparent; gap: 0; border-bottom: 1px solid #1e1e2e; }
  .stTabs [data-baseweb="tab"] {
    background: transparent;
    color: #5e5e7e;
    font-size: 0.78rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    padding: 0.8rem 1.4rem;
    border: none;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
  }
  .stTabs [aria-selected="true"] {
    background: transparent !important;
    color: #e8d5b7 !important;
    border-bottom: 2px solid #c8a96e !important;
  }
  .stButton button {
    background: #c8a96e !important;
    color: #0a0a0f !important;
    border: none !important;
    border-radius: 2px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    padding: 0.6rem 1.2rem !important;
    transition: background 0.2s !important;
  }
  .stButton button:hover { background: #e8c98e !important; }
  .stTextInput input {
    background: #0e0e16 !important;
    border: 1px solid #1e1e2e !important;
    border-radius: 2px !important;
    color: #c8c8d8 !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85rem !important;
  }
  .stTextInput input:focus { border-color: #c8a96e !important; box-shadow: none !important; }
  .stSelectbox select, [data-baseweb="select"] {
    background: #0e0e16 !important;
    border-color: #1e1e2e !important;
    color: #c8c8d8 !important;
  }
  p, li, .stMarkdown { color: #9898b8; }
  h1, h2, h3 { color: #f0ebe0; }
  .stExpander { background: #0e0e16 !important; border: 1px solid #1e1e2e !important; border-radius: 2px !important; }
  [data-testid="stExpander"] summary { color: #c8c8d8 !important; font-family: 'DM Sans', sans-serif !important; }

  /* ── Scrollbar ── */
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #0a0a0f; }
  ::-webkit-scrollbar-thumb { background: #2e2e4e; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


# ── Plot theme ─────────────────────────────────────────────────
PLOT_LAYOUT = dict(
    plot_bgcolor="#0e0e16",
    paper_bgcolor="#0e0e16",
    font=dict(family="DM Sans, sans-serif", color="#6e6e8e", size=11),
    margin=dict(l=10, r=10, t=30, b=10),
    xaxis=dict(gridcolor="#1e1e2e", linecolor="#1e1e2e", tickcolor="#1e1e2e"),
    yaxis=dict(gridcolor="#1e1e2e", linecolor="#1e1e2e", tickcolor="#1e1e2e"),
)

AMBER_SCALE = [
    [0.0, "#1e1408"], [0.3, "#4a3a1a"],
    [0.6, "#8a6a3e"], [1.0, "#c8a96e"],
]


def _plot(fig):
    fig.update_layout(**PLOT_LAYOUT)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ── Helpers ────────────────────────────────────────────────────
def _load(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def _db():
    try:
        init_db()
        return get_connection()
    except Exception:
        return None


def _run_pipeline():
    from agents.agent_coordinator import MASModel
    with st.spinner("Running pipeline…"):
        model = MASModel()
        results = model.run()
        os.makedirs(DATA_DIR, exist_ok=True)
        for key in ["profiles", "skill_analysis", "trajectory", "recommendations", "matches"]:
            with open(os.path.join(DATA_DIR, f"{key}.json"), "w", encoding="utf-8") as f:
                json.dump(results.get(key, {}), f, indent=2)
    st.success("Pipeline complete.")
    st.rerun()


def _header(title, sub=""):
    st.markdown(
        f'<div class="page-header">'
        f'<h1>{title}</h1>'
        f'{"<span class='subtitle'>" + sub + "</span>" if sub else ""}'
        f'</div>',
        unsafe_allow_html=True,
    )


def _section(label):
    st.markdown(f'<div class="section-label">{label}</div>', unsafe_allow_html=True)


def _badges(items, style="badge-default"):
    html = '<div class="badge-wrap">' + "".join(
        f'<span class="badge {style}">{s.strip()}</span>' for s in items if s.strip()
    ) + "</div>"
    st.markdown(html, unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 1.5rem 0 1rem;">
      <div style="font-family:'DM Serif Display',serif;font-size:1.4rem;color:#e8d5b7;letter-spacing:-0.01em;">
        Alumni<br><em style="color:#c8a96e;">Observatory</em>
      </div>
      <div style="font-size:0.65rem;letter-spacing:0.18em;text-transform:uppercase;color:#3e3e5e;margin-top:0.4rem;font-weight:600;">
        HIDE Project · 2025–26
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    page = st.radio(
        "",
        ["📊  Dashboard", "👥  Alumni", "📈  Analysis", "🎯  Recommendations"],
        label_visibility="collapsed",
    )
    st.divider()
    if st.button("Run Pipeline", use_container_width=True):
        _run_pipeline()
    st.markdown(
        '<div style="font-size:0.68rem;color:#3e3e5e;line-height:1.6;margin-top:0.8rem;">'
        'Scraper → Validator → Profiler<br>Analyser → Coach → Matcher'
        '</div>',
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════
if page == "📊  Dashboard":
    _header("Dashboard", "Alumni Intelligence Overview")

    conn = _db()
    total_alumni    = conn.execute("SELECT COUNT(*) FROM Alumni").fetchone()[0] if conn else 0
    total_skills    = conn.execute("SELECT COUNT(*) FROM Skills").fetchone()[0] if conn else 0
    total_positions = conn.execute("SELECT COUNT(*) FROM CareerPaths").fetchone()[0] if conn else 0
    total_recs      = conn.execute("SELECT COUNT(*) FROM Recommendations").fetchone()[0] if conn else 0
    if conn:
        conn.close()

    st.markdown(
        f"""<div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-icon">🎓</div>
            <div class="kpi-val">{total_alumni}</div>
            <div class="kpi-lbl">Alumni Tracked</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-icon">⚡</div>
            <div class="kpi-val">{total_skills}</div>
            <div class="kpi-lbl">Skills Catalogued</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-icon">💼</div>
            <div class="kpi-val">{total_positions}</div>
            <div class="kpi-lbl">Career Positions</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-icon">🎯</div>
            <div class="kpi-val">{total_recs}</div>
            <div class="kpi-lbl">Recommendations</div>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    skill_analysis = _load("skill_analysis.json")
    trajectory = _load("trajectory.json")

    col_l, col_r = st.columns([3, 2], gap="large")

    with col_l:
        _section("Top Skills by Alumni Count")
        if skill_analysis and skill_analysis.get("top_skills"):
            df = pd.DataFrame(skill_analysis["top_skills"][:12])
            fig = px.bar(
                df, x="count", y="skill", orientation="h",
                color="count", color_continuous_scale=AMBER_SCALE,
                height=380,
            )
            fig.update_traces(marker_line_width=0)
            fig.update_layout(
                **PLOT_LAYOUT,
                showlegend=False, coloraxis_showscale=False,
                yaxis=dict(gridcolor="#1e1e2e", linecolor="#0e0e16", tickcolor="#0e0e16", tickfont=dict(family="JetBrains Mono", size=10, color="#6e6e8e")),
                xaxis=dict(gridcolor="#1e1e2e", linecolor="#1e1e2e", tickfont=dict(size=10)),
            )
            _plot(fig)
        else:
            st.info("Run the pipeline to generate data.")

    with col_r:
        _section("Sector Distribution")
        if trajectory and trajectory.get("sector_distribution"):
            sectors = trajectory["sector_distribution"]
            fig = px.pie(
                values=list(sectors.values()),
                names=list(sectors.keys()),
                color_discrete_sequence=["#c8a96e", "#8a6a3e", "#4a3a1a", "#e8c98e", "#6a5a2e"],
                hole=0.55,
                height=200,
            )
            fig.update_traces(textfont=dict(family="DM Sans", size=10), textinfo="label+percent")
            fig.update_layout(**PLOT_LAYOUT, showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
            _plot(fig)
        else:
            st.info("Run pipeline.")

        _section("Experience Buckets")
        if trajectory and trajectory.get("experience_buckets"):
            eb = trajectory["experience_buckets"]
            fig = px.pie(
                values=list(eb.values()),
                names=list(eb.keys()),
                hole=0.55,
                color_discrete_sequence=["#c8a96e", "#8a6a3e", "#4a3a1a"],
                height=180,
            )
            fig.update_traces(textfont=dict(family="DM Sans", size=10), textinfo="label+percent")
            fig.update_layout(**PLOT_LAYOUT, showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
            _plot(fig)

    if trajectory and trajectory.get("seniority_distribution"):
        _section("Seniority Distribution")
        sd = trajectory["seniority_distribution"]
        fig = px.bar(
            x=list(sd.keys()), y=list(sd.values()),
            color=list(sd.values()), color_continuous_scale=AMBER_SCALE,
            height=220,
        )
        fig.update_traces(marker_line_width=0)
        fig.update_layout(**PLOT_LAYOUT, coloraxis_showscale=False,
                          xaxis=dict(tickfont=dict(family="JetBrains Mono", size=10, color="#6e6e8e")))
        _plot(fig)


# ══════════════════════════════════════════════════════════════
# PAGE: ALUMNI
# ══════════════════════════════════════════════════════════════
elif page == "👥  Alumni":
    _header("Alumni", "Profile Database")

    conn = _db()
    if not conn:
        st.error("Database not initialised — run the pipeline first.")
        st.stop()

    search = st.text_input("", placeholder="Search by name, company, or degree…", label_visibility="collapsed")

    if search:
        rows = conn.execute(
            """SELECT a.alumni_id, a.full_name, a.degree, a.graduation_year,
                      a.current_job_title, a.current_company, a.location,
                      GROUP_CONCAT(s.skill_name, ', ') as skills
               FROM Alumni a
               LEFT JOIN AlumniSkills ask ON ask.alumni_id = a.alumni_id
               LEFT JOIN Skills s ON s.skill_id = ask.skill_id
               WHERE a.full_name LIKE ? OR a.current_company LIKE ? OR a.degree LIKE ?
               GROUP BY a.alumni_id""",
            (f"%{search}%",) * 3,
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT a.alumni_id, a.full_name, a.degree, a.graduation_year,
                      a.current_job_title, a.current_company, a.location,
                      GROUP_CONCAT(s.skill_name, ', ') as skills
               FROM Alumni a
               LEFT JOIN AlumniSkills ask ON ask.alumni_id = a.alumni_id
               LEFT JOIN Skills s ON s.skill_id = ask.skill_id
               GROUP BY a.alumni_id ORDER BY a.graduation_year DESC"""
        ).fetchall()

    alumni_list = [dict(r) for r in rows]
    conn.close()

    st.markdown(
        f'<div style="font-size:0.7rem;letter-spacing:0.12em;text-transform:uppercase;'
        f'color:#3e3e5e;margin-bottom:0.8rem;">{len(alumni_list)} records</div>',
        unsafe_allow_html=True,
    )

    if not alumni_list:
        st.info("No alumni found. Run the pipeline first.")
        st.stop()

    df = pd.DataFrame(alumni_list)[
        ["full_name", "degree", "graduation_year", "current_job_title", "current_company", "location"]
    ]
    df.columns = ["Name", "Degree", "Year", "Role", "Company", "Location"]
    df = df.fillna("—")
    st.dataframe(
        df, use_container_width=True, hide_index=True,
        column_config={
            "Year": st.column_config.NumberColumn(format="%d"),
        }
    )

    st.divider()
    _section("Individual Profile")
    names = [a["full_name"] for a in alumni_list]
    selected = st.selectbox("", names, label_visibility="collapsed")
    alumni = next(a for a in alumni_list if a["full_name"] == selected)

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        st.markdown(
            f"""<div class="detail-card">
              <div class="detail-field">
                <div class="detail-key">Degree</div>
                <div class="detail-val">{alumni.get('degree') or '—'}</div>
              </div>
              <div class="detail-field">
                <div class="detail-key">Graduated</div>
                <div class="detail-val">{alumni.get('graduation_year') or '—'}</div>
              </div>
              <div class="detail-field">
                <div class="detail-key">Current Role</div>
                <div class="detail-val">{alumni.get('current_job_title') or '—'}</div>
              </div>
              <div class="detail-field">
                <div class="detail-key">Company</div>
                <div class="detail-val">{alumni.get('current_company') or '—'}</div>
              </div>
              <div class="detail-field">
                <div class="detail-key">Location</div>
                <div class="detail-val">{alumni.get('location') or '—'}</div>
              </div>
            </div>""",
            unsafe_allow_html=True,
        )

    with col_b:
        skills_raw = alumni.get("skills", "")
        if skills_raw:
            st.markdown(
                '<div style="font-size:0.68rem;letter-spacing:0.16em;text-transform:uppercase;'
                'color:#5e5e7e;font-weight:600;margin-bottom:0.8rem;">Skills</div>',
                unsafe_allow_html=True,
            )
            _badges(skills_raw.split(","), "badge-blue")

        conn2 = _db()
        career = conn2.execute(
            "SELECT * FROM CareerPaths WHERE alumni_id=? ORDER BY is_current DESC",
            (alumni["alumni_id"],),
        ).fetchall()
        conn2.close()

        if career:
            st.markdown(
                '<div style="font-size:0.68rem;letter-spacing:0.16em;text-transform:uppercase;'
                'color:#5e5e7e;font-weight:600;margin:1.2rem 0 0.8rem;">Career Path</div>',
                unsafe_allow_html=True,
            )
            for i, c in enumerate(career):
                c = dict(c)
                marker = "◆" if c.get("is_current") else "◇"
                color = "#c8a96e" if c.get("is_current") else "#3e3e5e"
                st.markdown(
                    f'<div style="display:flex;gap:0.8rem;align-items:flex-start;'
                    f'padding:0.6rem 0;border-bottom:1px solid #14141e;">'
                    f'<span style="color:{color};font-size:0.7rem;margin-top:0.2rem;">{marker}</span>'
                    f'<div>'
                    f'<div style="font-size:0.9rem;color:#c8c8d8;font-weight:500;">{c.get("job_title","—")}</div>'
                    f'<div style="font-size:0.75rem;color:#5e5e7e;margin-top:0.1rem;">{c.get("company","—")}</div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )


# ══════════════════════════════════════════════════════════════
# PAGE: ANALYSIS
# ══════════════════════════════════════════════════════════════
elif page == "📈  Analysis":
    _header("Analysis", "Skill Gaps & Career Trajectories")

    skill_analysis = _load("skill_analysis.json")
    trajectory = _load("trajectory.json")

    if not skill_analysis:
        st.info("No analysis data yet — run the pipeline first.")
        st.stop()

    tab1, tab2, tab3 = st.tabs(["Skills", "Gaps", "Trajectories"])

    with tab1:
        col1, col2 = st.columns([3, 2], gap="large")
        with col1:
            _section("Alumni Skill Frequency")
            if skill_analysis.get("top_skills"):
                df = pd.DataFrame(skill_analysis["top_skills"])
                fig = px.bar(
                    df, x="skill", y="count",
                    color="count", color_continuous_scale=AMBER_SCALE,
                    height=320,
                )
                fig.update_traces(marker_line_width=0)
                fig.update_layout(
                    **PLOT_LAYOUT, coloraxis_showscale=False,
                    xaxis=dict(tickangle=-35, tickfont=dict(family="JetBrains Mono", size=9, color="#6e6e8e")),
                )
                _plot(fig)

        with col2:
            _section("Trending Skills")
            trending = skill_analysis.get("trending_skills", [])
            if trending:
                _badges(trending, "badge-amber")

            st.markdown("<br>", unsafe_allow_html=True)
            _section("Present in Market Demand")
            present = skill_analysis.get("market_demanded_present", [])
            if present:
                _badges(present, "badge-green")

    with tab2:
        _section("High-Demand Skills Missing From Alumni Profiles")

        gaps = skill_analysis.get("market_gaps", [])
        market_demand = skill_analysis.get("market_demand", {})

        if gaps:
            max_demand = max(market_demand.get(g, 10) for g in gaps) or 1
            rows_html = ""
            for g in gaps:
                demand = market_demand.get(g, market_demand.get(g.title(), 10))
                pct = int((demand / max_demand) * 100)
                rows_html += (
                    f'<div class="gap-item">'
                    f'<div class="gap-name">{g}</div>'
                    f'<div class="gap-bar-bg"><div class="gap-bar-fill" style="width:{pct}%"></div></div>'
                    f'<div class="gap-count">{demand}</div>'
                    f'</div>'
                )
            st.markdown(rows_html, unsafe_allow_html=True)
        else:
            st.success("No significant gaps detected.")

        st.markdown("<br>", unsafe_allow_html=True)
        _section("Curriculum Skills Absent From Alumni Data")
        curr = skill_analysis.get("curriculum_skills_not_seen", [])
        if curr:
            _badges(curr, "badge-red")

    with tab3:
        if not trajectory:
            st.info("Run pipeline to generate trajectory data.")
            st.stop()

        col1, col2 = st.columns(2, gap="large")
        with col1:
            _section("Top Alumni Locations")
            locs = trajectory.get("top_locations", [])
            if locs:
                loc_df = pd.DataFrame(locs, columns=["Location", "Count"])
                fig = px.bar(
                    loc_df, x="Count", y="Location", orientation="h",
                    color="Count", color_continuous_scale=AMBER_SCALE, height=280,
                )
                fig.update_traces(marker_line_width=0)
                fig.update_layout(
                    **PLOT_LAYOUT, coloraxis_showscale=False,
                    yaxis=dict(tickfont=dict(family="JetBrains Mono", size=10, color="#6e6e8e")),
                )
                _plot(fig)

        with col2:
            _section("Common Roles by Degree")
            jobs_by_deg = trajectory.get("common_jobs_by_degree", {})
            for degree, jobs in jobs_by_deg.items():
                with st.expander(degree):
                    for j in jobs:
                        if j["title"]:
                            st.markdown(
                                f'<div style="display:flex;justify-content:space-between;'
                                f'padding:0.3rem 0;border-bottom:1px solid #14141e;">'
                                f'<span style="font-size:0.85rem;color:#c8c8d8;">{j["title"]}</span>'
                                f'<span style="font-family:JetBrains Mono,monospace;font-size:0.75rem;'
                                f'color:#c8a96e;">{j["count"]}</span></div>',
                                unsafe_allow_html=True,
                            )


# ══════════════════════════════════════════════════════════════
# PAGE: RECOMMENDATIONS
# ══════════════════════════════════════════════════════════════
elif page == "🎯  Recommendations":
    _header("Recommendations", "Personalised Career Intelligence")

    recs = _load("recommendations.json")
    matches = _load("matches.json")

    if not recs:
        st.info("No recommendations yet — run the pipeline first.")
        st.stop()

    tab1, tab2 = st.tabs(["Career Coaching", "Alumni Matching"])

    with tab1:
        for rec in recs:
            score_pct = int(rec["score"] * 100)
            st.markdown(
                f"""<div class="rec-card">
                  <div class="rec-header">
                    <div class="rec-name">{rec['student_name']}</div>
                    <div class="rec-score">{score_pct}% match</div>
                  </div>
                  <div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;
                              color:#5e5e7e;margin-bottom:0.3rem;">{rec['program']}</div>
                </div>""",
                unsafe_allow_html=True,
            )

            c1, c2, c3 = st.columns(3, gap="medium")
            with c1:
                st.markdown(
                    '<div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;'
                    'color:#5e5e7e;font-weight:600;margin-bottom:0.6rem;">Suggested Careers</div>',
                    unsafe_allow_html=True,
                )
                for career in rec.get("suggested_careers", []):
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;padding:0.4rem 0;'
                        f'border-bottom:1px solid #14141e;">'
                        f'<span style="font-size:0.85rem;color:#c8c8d8;">{career["title"]}</span>'
                        f'<span style="font-family:JetBrains Mono,monospace;font-size:0.72rem;color:#c8a96e;">'
                        f'{career["alumni_count"]} alumni</span></div>',
                        unsafe_allow_html=True,
                    )

            with c2:
                st.markdown(
                    '<div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;'
                    'color:#5e5e7e;font-weight:600;margin-bottom:0.6rem;">Certifications</div>',
                    unsafe_allow_html=True,
                )
                _badges(rec.get("certifications", []), "badge-blue")

            with c3:
                st.markdown(
                    '<div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;'
                    'color:#5e5e7e;font-weight:600;margin-bottom:0.6rem;">Internship Paths</div>',
                    unsafe_allow_html=True,
                )
                _badges(rec.get("internships", []), "badge-green")

            if rec.get("missing_skills"):
                st.markdown(
                    '<div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;'
                    'color:#5e5e7e;font-weight:600;margin:1rem 0 0.5rem;">Skills to Develop</div>',
                    unsafe_allow_html=True,
                )
                _badges(rec["missing_skills"], "badge-amber")

            st.markdown("<br>", unsafe_allow_html=True)

        _section("Recommendation Relevance Scores")
        fig = go.Figure(go.Bar(
            x=[r["student_name"] for r in recs],
            y=[r["score"] for r in recs],
            marker=dict(
                color=[r["score"] for r in recs],
                colorscale=AMBER_SCALE,
                line=dict(width=0),
            ),
            text=[f"{int(r['score']*100)}%" for r in recs],
            textposition="outside",
            textfont=dict(family="JetBrains Mono", size=11, color="#c8a96e"),
        ))
        fig.update_layout(
            **PLOT_LAYOUT,
            yaxis_range=[0, 1.15],
            xaxis=dict(tickfont=dict(family="DM Sans", size=11, color="#9898b8")),
        )
        _plot(fig)

    with tab2:
        if not matches:
            st.info("No matching data yet.")
            st.stop()

        for sid, data in matches.items():
            _section(f"{data['student']} — Top Matches")
            match_df = pd.DataFrame(data["top_alumni_matches"])
            if not match_df.empty:
                match_df["shared_skills"] = match_df["shared_skills"].apply(
                    lambda x: ", ".join(x) if x else "—"
                )
                display_df = match_df[["alumni_name", "job_title", "company", "shared_skills", "score"]].copy()
                display_df.columns = ["Alumni", "Role", "Company", "Shared Skills", "Score"]
                display_df["Score"] = display_df["Score"].apply(lambda x: f"{x:.3f}")
                st.dataframe(display_df, use_container_width=True, hide_index=True)

                fig = px.bar(
                    match_df, x="alumni_name", y="score",
                    color="score", color_continuous_scale=AMBER_SCALE,
                    height=240,
                )
                fig.update_traces(marker_line_width=0)
                fig.update_layout(
                    **PLOT_LAYOUT, coloraxis_showscale=False,
                    xaxis=dict(tickfont=dict(family="DM Sans", size=10, color="#9898b8")),
                )
                _plot(fig)
                st.markdown("<br>", unsafe_allow_html=True)