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

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

  html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
  .main { background: #0a0a0f; }
  .block-container { padding: 2rem 2.5rem 4rem; max-width: 1400px; }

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

  .stDataFrame { border: 1px solid #1e1e2e !important; }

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

  hr { border-color: #1e1e2e !important; }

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
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #0a0a0f; }
  ::-webkit-scrollbar-thumb { background: #2e2e4e; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


# ── Plot theme ─────────────────────────────────────────────────
# PLOT_BASE never contains xaxis/yaxis/margin duplicates.
# Always use update_xaxes() / update_yaxes() separately.
PLOT_BASE = dict(
    plot_bgcolor="#0e0e16",
    paper_bgcolor="#0e0e16",
    font=dict(family="DM Sans, sans-serif", color="#6e6e8e", size=11),
    margin=dict(l=10, r=10, t=30, b=10),
)
AMBER_SCALE = [
    [0.0, "#1e1408"], [0.3, "#4a3a1a"],
    [0.6, "#8a6a3e"], [1.0, "#c8a96e"],
]
AXIS_STYLE = dict(gridcolor="#1e1e2e", linecolor="#1e1e2e", tickcolor="#1e1e2e")
MONO_TICK  = dict(family="JetBrains Mono", size=10, color="#6e6e8e")


def _plot(fig):
    """Apply base theme + axis style then render."""
    fig.update_layout(**PLOT_BASE)
    fig.update_xaxes(**AXIS_STYLE)
    fig.update_yaxes(**AXIS_STYLE)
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
    sub_html = f'<span class="subtitle">{sub}</span>' if sub else ""
    st.markdown(
        f'<div class="page-header"><h1>{title}</h1>{sub_html}</div>',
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
        ["📊  Dashboard", "👥  Alumni", "📈  Analysis", "🎯  Recommendations", "🙋  My Profile"],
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
          <div class="kpi-card"><div class="kpi-icon">🎓</div>
            <div class="kpi-val">{total_alumni}</div><div class="kpi-lbl">Alumni Tracked</div></div>
          <div class="kpi-card"><div class="kpi-icon">⚡</div>
            <div class="kpi-val">{total_skills}</div><div class="kpi-lbl">Skills Catalogued</div></div>
          <div class="kpi-card"><div class="kpi-icon">💼</div>
            <div class="kpi-val">{total_positions}</div><div class="kpi-lbl">Career Positions</div></div>
          <div class="kpi-card"><div class="kpi-icon">🎯</div>
            <div class="kpi-val">{total_recs}</div><div class="kpi-lbl">Recommendations</div></div>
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
            fig = px.bar(df, x="count", y="skill", orientation="h",
                         color="count", color_continuous_scale=AMBER_SCALE, height=380)
            fig.update_traces(marker_line_width=0)
            fig.update_layout(**PLOT_BASE, showlegend=False, coloraxis_showscale=False)
            fig.update_xaxes(**AXIS_STYLE)
            fig.update_yaxes(**AXIS_STYLE, tickfont=MONO_TICK)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Run the pipeline to generate data.")

    with col_r:
        _section("Sector Distribution")
        if trajectory and trajectory.get("sector_distribution"):
            sectors = trajectory["sector_distribution"]
            fig = px.pie(values=list(sectors.values()), names=list(sectors.keys()),
                         color_discrete_sequence=["#c8a96e","#8a6a3e","#4a3a1a","#e8c98e","#6a5a2e"],
                         hole=0.55, height=200)
            fig.update_traces(textfont=dict(family="DM Sans", size=10), textinfo="label+percent")
            fig.update_layout(**PLOT_BASE, showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Run pipeline.")

        _section("Experience Buckets")
        if trajectory and trajectory.get("experience_buckets"):
            eb = trajectory["experience_buckets"]
            fig = px.pie(values=list(eb.values()), names=list(eb.keys()),
                         hole=0.55, color_discrete_sequence=["#c8a96e","#8a6a3e","#4a3a1a"],
                         height=180)
            fig.update_traces(textfont=dict(family="DM Sans", size=10), textinfo="label+percent")
            fig.update_layout(**PLOT_BASE, showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    if trajectory and trajectory.get("seniority_distribution"):
        _section("Seniority Distribution")
        sd = trajectory["seniority_distribution"]
        fig = px.bar(x=list(sd.keys()), y=list(sd.values()),
                     color=list(sd.values()), color_continuous_scale=AMBER_SCALE, height=220)
        fig.update_traces(marker_line_width=0)
        fig.update_layout(**PLOT_BASE, coloraxis_showscale=False)
        fig.update_xaxes(**AXIS_STYLE, tickfont=MONO_TICK)
        fig.update_yaxes(**AXIS_STYLE)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ══════════════════════════════════════════════════════════════
# PAGE: ALUMNI
# ══════════════════════════════════════════════════════════════
elif page == "👥  Alumni":
    _header("Alumni", "Profile Database")

    conn = _db()
    if not conn:
        st.error("Database not initialised — run the pipeline first.")
        st.stop()

    search = st.text_input("", placeholder="Search by name, company, or degree…",
                           label_visibility="collapsed")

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
    df["Year"] = df["Year"].astype(str)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()
    _section("Individual Profile")
    names = [a["full_name"] for a in alumni_list if a.get("full_name")]
    if not names:
        st.info("No named alumni to display.")
        st.stop()

    selected = st.selectbox("", names, label_visibility="collapsed")
    alumni = next((a for a in alumni_list if a["full_name"] == selected), None)
    if not alumni:
        st.stop()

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
        skills_raw = alumni.get("skills") or ""
        if skills_raw:
            st.markdown(
                '<div style="font-size:0.68rem;letter-spacing:0.16em;text-transform:uppercase;'
                'color:#5e5e7e;font-weight:600;margin-bottom:0.8rem;">Skills</div>',
                unsafe_allow_html=True,
            )
            _badges(skills_raw.split(","), "badge-blue")

        conn2 = _db()
        if conn2:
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
                for c in career:
                    c = dict(c)
                    marker = "◆" if c.get("is_current") else "◇"
                    color  = "#c8a96e" if c.get("is_current") else "#3e3e5e"
                    st.markdown(
                        f'<div style="display:flex;gap:0.8rem;align-items:flex-start;'
                        f'padding:0.6rem 0;border-bottom:1px solid #14141e;">'
                        f'<span style="color:{color};font-size:0.7rem;margin-top:0.2rem;">{marker}</span>'
                        f'<div>'
                        f'<div style="font-size:0.9rem;color:#c8c8d8;font-weight:500;">{c.get("job_title") or "—"}</div>'
                        f'<div style="font-size:0.75rem;color:#5e5e7e;margin-top:0.1rem;">{c.get("company") or "—"}</div>'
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
                fig = px.bar(df, x="skill", y="count",
                             color="count", color_continuous_scale=AMBER_SCALE, height=320)
                fig.update_traces(marker_line_width=0)
                fig.update_layout(**PLOT_BASE, coloraxis_showscale=False)
                fig.update_xaxes(**AXIS_STYLE, tickangle=-35, tickfont=MONO_TICK)
                fig.update_yaxes(**AXIS_STYLE)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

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
                fig = px.bar(loc_df, x="Count", y="Location", orientation="h",
                             color="Count", color_continuous_scale=AMBER_SCALE, height=280)
                fig.update_traces(marker_line_width=0)
                fig.update_layout(**PLOT_BASE, coloraxis_showscale=False)
                fig.update_xaxes(**AXIS_STYLE)
                fig.update_yaxes(**AXIS_STYLE, tickfont=MONO_TICK)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        with col2:
            _section("Common Roles by Degree")
            jobs_by_deg = trajectory.get("common_jobs_by_degree", {})
            for degree, jobs in jobs_by_deg.items():
                with st.expander(degree):
                    for j in jobs:
                        if j.get("title"):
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
                f'<div class="rec-card">'
                f'<div class="rec-header">'
                f'<div class="rec-name">{rec["student_name"]}</div>'
                f'<div class="rec-score">{score_pct}% match</div>'
                f'</div>'
                f'<div style="font-size:0.68rem;letter-spacing:0.14em;text-transform:uppercase;'
                f'color:#5e5e7e;margin-bottom:0.3rem;">{rec["program"]}</div>'
                f'</div>',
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
            marker=dict(color=[r["score"] for r in recs], colorscale=AMBER_SCALE, line=dict(width=0)),
            text=[f"{int(r['score']*100)}%" for r in recs],
            textposition="outside",
            textfont=dict(family="JetBrains Mono", size=11, color="#c8a96e"),
        ))
        fig.update_layout(**PLOT_BASE, yaxis_range=[0, 1.15])
        fig.update_xaxes(**AXIS_STYLE, tickfont=dict(family="DM Sans", size=11, color="#9898b8"))
        fig.update_yaxes(**AXIS_STYLE)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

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

                fig = px.bar(match_df, x="alumni_name", y="score",
                             color="score", color_continuous_scale=AMBER_SCALE, height=240)
                fig.update_traces(marker_line_width=0)
                fig.update_layout(**PLOT_BASE, coloraxis_showscale=False)
                fig.update_xaxes(**AXIS_STYLE, tickfont=dict(family="DM Sans", size=10, color="#9898b8"))
                fig.update_yaxes(**AXIS_STYLE)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
                st.markdown("<br>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# PAGE: MY PROFILE  –  Interactive personal recommendation engine
# ══════════════════════════════════════════════════════════════
elif page == "🙋  My Profile":
    _header("My Profile", "Personalised Career Intelligence")

    from collections import Counter as _Counter

    _CERTIFICATIONS = {
        "Machine Learning":   ["Google ML Certificate", "AWS ML Specialty", "DeepLearning.AI TensorFlow"],
        "Data Science":       ["IBM Data Science", "Google Data Analytics", "Coursera Data Science"],
        "Deep Learning":      ["DeepLearning.AI Specialization", "Fast.ai Practical DL"],
        "Cloud Computing":    ["AWS Solutions Architect", "Google Cloud ACE", "Azure AZ-900"],
        "DevOps":             ["Docker Certified Associate", "CKA (Kubernetes)", "AWS DevOps Engineer"],
        "Web Development":    ["Meta Frontend Developer", "freeCodeCamp Full Stack"],
        "Data Analysis":      ["Google Data Analytics", "Microsoft PL-300 Power BI"],
        "Project Management": ["PMP", "PRINCE2", "PMI-ACP Agile"],
        "Blockchain":         ["Certified Blockchain Developer", "Ethereum Developer Certification"],
        "Cybersecurity":      ["CompTIA Security+", "CEH", "OSCP"],
        "Mobile":             ["Google Associate Android Developer", "Apple Swift Certification"],
        "NLP":                ["Hugging Face NLP Course", "DeepLearning.AI NLP Specialization"],
        "Networks":           ["Cisco CCNA", "CompTIA Network+"],
    }

    _INTERNSHIPS = {
        "Machine Learning":  ["AI Research Internship", "Data Science Intern", "ML Engineering Intern"],
        "Web Development":   ["Frontend Intern", "Full Stack Intern", "UX/UI Intern"],
        "Data Analysis":     ["Business Intelligence Intern", "Data Analyst Intern"],
        "DevOps":            ["Cloud Intern", "Platform Engineering Intern"],
        "Networks":          ["Network Engineering Intern", "Security Intern"],
        "Blockchain":        ["Web3 Development Intern", "Smart Contract Intern"],
        "Cybersecurity":     ["Security Operations Intern", "Penetration Testing Intern"],
        "Mobile":            ["iOS Development Intern", "Android Development Intern"],
    }

    def _jaccard_score(a: set, b: set) -> float:
        if not a and not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _degree_sim(program: str, degree: str) -> float:
        sp, ad = program.lower(), (degree or "").lower()
        for f in ["computer science", "data science", "software", "ai", "network",
                  "information systems", "mathematics", "electrical"]:
            if f in sp and f in ad:
                return 1.0
        return 0.3

    def _get_recs(student: dict, profiles: list) -> dict:
        s_skills    = {s.strip().lower() for s in student["skills"].split(",") if s.strip()}
        s_interests = {i.strip().lower() for i in student["interests"].split(",") if i.strip()}
        prog        = student["program"]

        similar = [
            p for p in profiles
            if prog.lower() in (p.get("degree") or "").lower()
            or bool(s_skills & {sk.lower() for sk in p.get("skills", [])})
        ]

        jobs = _Counter(
            p["current_job_title"] for p in similar if p.get("current_job_title")
        ).most_common(5)

        alumni_pool = set()
        for p in similar:
            alumni_pool.update(sk.lower() for sk in p.get("skills", []))
        missing = [sk for sk in sorted(alumni_pool - s_skills)][:8]

        certs, internships = [], []
        for token in list(s_interests) + missing:
            for domain, items in _CERTIFICATIONS.items():
                if domain.lower() in token or token in domain.lower():
                    certs.extend(items)
            for domain, items in _INTERNSHIPS.items():
                if domain.lower() in token or token in domain.lower():
                    internships.extend(items)
        certs       = list(dict.fromkeys(certs))[:6]
        internships = list(dict.fromkeys(internships))[:4]

        scored = []
        for alumni in profiles:
            a_skills = {sk.lower() for sk in alumni.get("skills", [])}
            score = round(
                0.5 * _jaccard_score(s_skills, a_skills)
                + 0.3 * _jaccard_score(s_interests, a_skills)
                + 0.2 * _degree_sim(prog, alumni.get("degree", "")),
                3,
            )
            scored.append({
                "name":          alumni.get("full_name", "?"),
                "job_title":     alumni.get("current_job_title", ""),
                "company":       alumni.get("current_company", ""),
                "shared_skills": sorted(s_skills & {sk.lower() for sk in alumni.get("skills", [])}),
                "score":         score,
            })
        top_matches = sorted(scored, key=lambda x: x["score"], reverse=True)[:5]
        match_score = top_matches[0]["score"] if top_matches else 0.0

        return {
            "jobs":          jobs,
            "missing":       missing,
            "certs":         certs or ["Google IT Support Certificate"],
            "internships":   internships or ["General Software Engineering Intern"],
            "similar_count": len(similar),
            "top_matches":   top_matches,
            "match_score":   match_score,
        }

    # ── Load profiles ─────────────────────────────────────────
    profiles = _load("profiles.json") or []
    if not profiles:
        conn = _db()
        if conn:
            rows = conn.execute(
                """SELECT a.alumni_id, a.full_name, a.degree, a.graduation_year,
                          a.current_job_title, a.current_company, a.location,
                          GROUP_CONCAT(s.skill_name, ', ') as skills_str
                   FROM Alumni a
                   LEFT JOIN AlumniSkills ask ON ask.alumni_id = a.alumni_id
                   LEFT JOIN Skills s ON s.skill_id = ask.skill_id
                   GROUP BY a.alumni_id"""
            ).fetchall()
            conn.close()
            for r in rows:
                d = dict(r)
                d["skills"] = [sk.strip() for sk in (d.pop("skills_str") or "").split(",") if sk.strip()]
                profiles.append(d)

    if not profiles:
        st.warning("No alumni data found. Run the pipeline first, then come back here.")
        st.stop()

    # ── Intro banner ──────────────────────────────────────────
    st.markdown("""
    <div style="background:#0e0e16;border:1px solid #1e1e2e;border-left:3px solid #c8a96e;
                padding:1.4rem 1.8rem;margin-bottom:2rem;">
      <div style="font-size:0.7rem;letter-spacing:0.16em;text-transform:uppercase;
                  color:#c8a96e;font-weight:600;margin-bottom:0.4rem;">Tell us about yourself</div>
      <div style="font-size:0.85rem;color:#6e6e8e;">
        Fill in your details below and get personalised career recommendations powered by alumni data.
      </div>
    </div>
    """, unsafe_allow_html=True)

    DEGREE_OPTIONS = [
        "BSc Computer Science", "BSc Software Engineering", "BSc Information Systems",
        "BSc Mathematics & CS", "BSc Networks", "BSc Electrical Engineering",
        "MSc Data Science", "MSc AI", "MSc Computer Science", "Other",
    ]

    ALL_SKILLS = sorted({
        "Python", "Java", "JavaScript", "TypeScript", "C++", "Go", "Rust", "R",
        "React", "Angular", "Vue.js", "Node.js", "Django", "Flask", "Spring Boot",
        "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis",
        "Docker", "Kubernetes", "AWS", "Azure", "GCP", "DevOps", "CI/CD", "Linux", "Git",
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "Scikit-learn",
        "NLP", "Data Science", "Data Engineering", "Data Analysis", "Power BI",
        "Jupyter", "Pandas", "NumPy", "Apache Spark",
        "Blockchain", "Web3", "Solidity", "Cybersecurity", "Networking",
        "Agile", "Project Management",
    })

    INTEREST_OPTIONS = sorted({
        "Machine Learning", "Data Science", "Deep Learning", "NLP", "Computer Vision",
        "Web Development", "Mobile Development", "DevOps", "Cloud Computing",
        "Cybersecurity", "Blockchain", "Data Engineering", "Data Analysis",
        "Embedded Systems", "Networks", "AI Research", "Open Source", "Fintech",
        "Game Development", "AR/VR",
    })

    col_l, col_r = st.columns([1, 1], gap="large")

    with col_l:
        _section("Personal Info")
        name      = st.text_input("Full Name", placeholder="e.g. Sami Kallel", key="u_name")
        program   = st.selectbox("Degree / Program", DEGREE_OPTIONS, key="u_prog")
        grad_year = st.number_input("Graduation Year (actual or expected)",
                                    min_value=2010, max_value=2030, value=2025, step=1, key="u_year")
        st.text_input("Current / Target Job Title (optional)",
                      placeholder="e.g. Data Scientist", key="u_job")

    with col_r:
        _section("Skills & Interests")
        skills_sel = st.multiselect(
            "Your Skills", options=ALL_SKILLS,
            placeholder="Select or type skills…", key="u_skills_multi",
        )
        skills_extra = st.text_input(
            "Additional skills not listed above (comma-separated)",
            placeholder="e.g. Solidity, Kafka", key="u_skills_extra",
        )
        interests_sel = st.multiselect(
            "Your Interests / Career Goals", options=INTEREST_OPTIONS,
            placeholder="Select areas you want to grow in…", key="u_interests",
        )

    all_user_skills = list(skills_sel) + [s.strip() for s in skills_extra.split(",") if s.strip()]

    st.markdown("<br>", unsafe_allow_html=True)
    run_btn = st.button("✦  Generate My Recommendations", use_container_width=False)

    if run_btn:
        if not name.strip():
            st.warning("Please enter your name to continue.")
            st.stop()
        if not all_user_skills:
            st.warning("Please select at least one skill.")
            st.stop()

        student = {
            "student_id": 0,
            "full_name":  name.strip(),
            "program":    program,
            "year":       max(0, 2026 - grad_year + 1),
            "skills":     ", ".join(all_user_skills),
            "interests":  ", ".join(interests_sel) if interests_sel else ", ".join(all_user_skills[:3]),
        }

        with st.spinner("Analysing alumni data for you…"):
            result = _get_recs(student, profiles)

        st.divider()

        # ── Result header ─────────────────────────────────────
        score_pct = int(result["match_score"] * 100)
        st.markdown(
            f"""<div style="background:#0e0e16;border:1px solid #1e1e2e;
                            border-left:3px solid #c8a96e;padding:1.6rem 1.8rem;margin-bottom:2rem;">
              <div style="display:flex;align-items:center;justify-content:space-between;">
                <div>
                  <div style="font-family:'DM Serif Display',serif;font-size:1.8rem;
                              color:#f0ebe0;font-style:italic;">{name}</div>
                  <div style="font-size:0.78rem;color:#5e5e7e;margin-top:0.2rem;
                              letter-spacing:0.1em;text-transform:uppercase;">{program}</div>
                </div>
                <div style="text-align:right;">
                  <div style="font-family:'JetBrains Mono',monospace;font-size:2rem;
                              color:#c8a96e;line-height:1;">{score_pct}%</div>
                  <div style="font-size:0.65rem;color:#5e5e7e;letter-spacing:0.12em;
                              text-transform:uppercase;">Best Match Score</div>
                </div>
              </div>
              <div style="margin-top:1rem;font-size:0.78rem;color:#6e6e8e;">
                Analysed against <strong style="color:#c8a96e;">{result['similar_count']}</strong>
                alumni with a similar background out of {len(profiles)} total.
              </div>
            </div>""",
            unsafe_allow_html=True,
        )

        # ── Three-column results ──────────────────────────────
        c1, c2, c3 = st.columns(3, gap="medium")

        with c1:
            _section("Suggested Career Paths")
            if result["jobs"]:
                for title, count in result["jobs"]:
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;padding:0.45rem 0;'
                        f'border-bottom:1px solid #14141e;">'
                        f'<span style="font-size:0.88rem;color:#c8c8d8;">{title}</span>'
                        f'<span style="font-family:JetBrains Mono,monospace;font-size:0.72rem;'
                        f'color:#c8a96e;">{count} alumni</span></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown('<div style="color:#5e5e7e;font-size:0.85rem;">No data yet.</div>',
                            unsafe_allow_html=True)

        with c2:
            _section("Recommended Certifications")
            _badges(result["certs"], "badge-blue")

        with c3:
            _section("Internship Opportunities")
            _badges(result["internships"], "badge-green")

        if result["missing"]:
            st.markdown("<br>", unsafe_allow_html=True)
            _section("Skills to Develop")
            _badges(result["missing"], "badge-amber")

        st.markdown("<br>", unsafe_allow_html=True)
        _section("Your Current Skills")
        _badges(all_user_skills, "badge-default")

        # ── Alumni Mentor Matches ─────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)
        _section("Top Alumni Mentor Matches")

        if result["top_matches"]:
            for m in result["top_matches"]:
                shared_html = "".join(
                    f'<span class="badge badge-blue">{s}</span>'
                    for s in m["shared_skills"]
                ) if m["shared_skills"] else '<span style="color:#3e3e5e;font-size:0.8rem;">no overlap</span>'
                score_c = "#c8a96e" if m["score"] >= 0.4 else ("#7eb8e8" if m["score"] >= 0.2 else "#5e5e7e")
                st.markdown(
                    f"""<div style="background:#0e0e16;border:1px solid #1e1e2e;
                                    padding:1.2rem 1.5rem;margin-bottom:0.6rem;">
                      <div style="display:flex;justify-content:space-between;align-items:flex-start;
                                  margin-bottom:0.8rem;">
                        <div>
                          <div style="font-family:'DM Serif Display',serif;font-size:1.1rem;
                                      color:#f0ebe0;font-style:italic;">{m['name']}</div>
                          <div style="font-size:0.78rem;color:#5e5e7e;margin-top:0.15rem;">
                            {m['job_title'] or '—'} · {m['company'] or '—'}
                          </div>
                        </div>
                        <div style="font-family:'JetBrains Mono',monospace;font-size:0.9rem;
                                    color:{score_c};background:#14141e;border:1px solid #2e2e4e;
                                    padding:0.2rem 0.7rem;">{int(m['score']*100)}%</div>
                      </div>
                      <div style="font-size:0.68rem;letter-spacing:0.12em;text-transform:uppercase;
                                  color:#3e3e5e;margin-bottom:0.4rem;">Shared Skills</div>
                      <div class="badge-wrap">{shared_html}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

            st.markdown("<br>", unsafe_allow_html=True)
            _section("Match Score Comparison")
            mdf = pd.DataFrame(result["top_matches"])
            fig = px.bar(mdf, x="name", y="score",
                         color="score", color_continuous_scale=AMBER_SCALE, height=260,
                         hover_data={"name": True, "job_title": True, "score": ":.3f"})
            fig.update_traces(marker_line_width=0)
            fig.update_layout(**PLOT_BASE, coloraxis_showscale=False)
            fig.update_xaxes(**AXIS_STYLE, tickfont=dict(family="DM Sans", size=11, color="#9898b8"))
            fig.update_yaxes(**AXIS_STYLE, range=[0, 1])
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No alumni matches found. Try different skills or run the pipeline first.")