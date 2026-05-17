"""
agent_coordinator.py – AgentCoordinator

Run:  python agent_coordinator.py   (from project root)

Phase 1a – GitHub scraping (Tunisian developer profiles – no auth needed)
Phase 1b – Job market scraping (Wuzzuf / Indeed)
Phase 1c – Data validation & normalisation
Phase 2  – Profiling (AgentAlumni + AgentSkillModel + AgentAnalyse)
Phase 3  – Recommendations (AgentCoach + AgentMatching) → DB
Phase 4  – Dashboard (AgentInterface → Streamlit)
"""
import json
import logging
import os
import sys
import time
import webbrowser

import mesa

# ── Flat-project import shim ─────────────────────────────────
# Works whether the files live in project root OR in agents/ subdirectory
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "agents"))
sys.path.insert(0, os.path.join(_HERE, "db"))

# ── Agent imports ─────────────────────────────────────────────
from agent_scraper import (
    scrape_github_alumni,       # real GitHub scraper (replaces LinkedIn)
    load_alumni_csv,
    ScraperModel,
    scrape_job_market_skills,
)
from agent_data_validator import ValidatorModel
from agent_alumni import AlumniProfilerModel
from agent_skill_model import SkillModelRunner
from agent_analyse import AnalysisRunner
from agent_coach import CoachModel
from agent_matching import MatchingModel
from agent_interface import AgentInterface

# ── DB imports ────────────────────────────────────────────────
from db.db_init import get_connection, init_db
from db.db_persist import persist_alumni, persist_students, persist_recommendations

log = logging.getLogger("AgentCoordinator")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")

DATA_DIR = os.path.join(_HERE, "data")
CSV_PATH = os.path.join(DATA_DIR, "alumni_sample.csv")

SAMPLE_STUDENTS = [
    {
        "student_id": 1,
        "full_name": "Nour Belhaj",
        "email": "nour@hide.tn",
        "program": "BSc Computer Science",
        "year": 3,
        "skills": "Python, SQL",
        "interests": "Machine Learning, Data Science",
    },
    {
        "student_id": 2,
        "full_name": "Aziz Hamdi",
        "email": "aziz@hide.tn",
        "program": "MSc Data Science",
        "year": 1,
        "skills": "Python, R, Statistics",
        "interests": "Deep Learning, NLP",
    },
    {
        "student_id": 3,
        "full_name": "Rania Fourti",
        "email": "rania@hide.tn",
        "program": "BSc Software Engineering",
        "year": 4,
        "skills": "Java, JavaScript",
        "interests": "Web Development, DevOps",
    },
]


class AgentCoordinator(mesa.Agent):
    def __init__(self, model):
        super().__init__(model)

    def step(self):
        m = self.model
        os.makedirs(DATA_DIR, exist_ok=True)

        # ── Phase 1a: GitHub scraping ─────────────────────────
        log.info("=== Phase 1a: GitHub Scraping (Tunisian developers) ===")
        raw_path = os.path.join(DATA_DIR, "scraped_alumni_raw.json")

        if os.path.exists(raw_path):
            log.info("Found existing scraped data — skipping GitHub scrape.")
            log.info("Delete data/scraped_alumni_raw.json to re-scrape.")
            with open(raw_path, encoding="utf-8") as f:
                github_profiles = json.load(f)
        else:
            log.info("Scraping GitHub profiles (no credentials needed)...")
            github_profiles = scrape_github_alumni(max_profiles=50)

            if not github_profiles:
                log.warning("GitHub scraping returned no results — falling back to CSV seed data.")
                github_profiles = load_alumni_csv(CSV_PATH)

        # Merge with CSV seed to always have guaranteed records
        csv_profiles = load_alumni_csv(CSV_PATH)
        csv_names = {p.get("full_name", "").lower() for p in github_profiles}
        for cp in csv_profiles:
            if cp.get("full_name", "").lower() not in csv_names:
                github_profiles.append(cp)

        log.info("Total raw profiles: %d", len(github_profiles))

        # Enrich / normalise with ScraperModel
        enricher = ScraperModel(github_profiles)
        raw = enricher.run()
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(raw, f, indent=2, ensure_ascii=False)
        log.info("Raw data saved → %s", raw_path)

        # ── Phase 1b: Job market scraping ─────────────────────
        log.info("=== Phase 1b: Job Market Scraping (Wuzzuf / Indeed) ===")
        market_path = os.path.join(DATA_DIR, "market_skills_raw.json")
        if not os.path.exists(market_path):
            market_skills = scrape_job_market_skills(
                queries=[
                    "software engineer Tunisia",
                    "data scientist Tunisia",
                    "machine learning engineer",
                    "web developer Tunisia",
                ],
                max_pages=2,
            )
            with open(market_path, "w", encoding="utf-8") as f:
                json.dump(market_skills, f, indent=2)
        else:
            log.info("Market skills already scraped — skipping.")

        # ── Phase 1c: Validate ────────────────────────────────
        log.info("=== Phase 1c: Data Validation ===")
        validator = ValidatorModel(raw)
        validator.run()
        valid_records = [r["record"] for r in validator.valid_alumni]

        valid_path = os.path.join(DATA_DIR, "validated_alumni.json")
        invalid_path = os.path.join(DATA_DIR, "invalid_alumni.json")
        with open(valid_path, "w", encoding="utf-8") as f:
            json.dump(valid_records, f, indent=2, ensure_ascii=False)
        with open(invalid_path, "w", encoding="utf-8") as f:
            json.dump(validator.invalid_alumni, f, indent=2, ensure_ascii=False)

        persist_alumni(valid_records)
        persist_students(SAMPLE_STUDENTS)

        m.results.update(
            {
                "phase1_scraped": len(raw),
                "phase1_valid": len(valid_records),
                "phase1_invalid": len(validator.invalid_alumni),
            }
        )

        # ── Phase 2: Profiling ────────────────────────────────
        log.info("=== Phase 2: Profiling & Analysis ===")
        conn = get_connection()
        alumni_dicts = [
            dict(r)
            for r in conn.execute(
                """
                SELECT a.*, GROUP_CONCAT(s.skill_name, ', ') as skills
                FROM Alumni a
                LEFT JOIN AlumniSkills ask ON ask.alumni_id = a.alumni_id
                LEFT JOIN Skills s ON s.skill_id = ask.skill_id
                GROUP BY a.alumni_id
                """
            ).fetchall()
        ]
        conn.close()

        profiles = AlumniProfilerModel(alumni_dicts).run()
        skill_analysis = SkillModelRunner(profiles).run()
        trajectory = AnalysisRunner(profiles).run()
        m.results.update(
            {
                "profiles": profiles,
                "skill_analysis": skill_analysis,
                "trajectory": trajectory,
            }
        )

        # Persist JSON outputs
        for key in ["profiles", "skill_analysis", "trajectory"]:
            with open(os.path.join(DATA_DIR, f"{key}.json"), "w", encoding="utf-8") as f:
                json.dump(m.results[key], f, indent=2, ensure_ascii=False)

        # ── Phase 3: Recommendations ──────────────────────────
        log.info("=== Phase 3: Recommendations ===")
        skill_gaps = skill_analysis.get("market_gaps", [])
        recommendations = CoachModel(SAMPLE_STUDENTS, profiles, skill_gaps).run()
        matches = MatchingModel(SAMPLE_STUDENTS, profiles).run()
        m.results.update({"recommendations": recommendations, "matches": matches})
        persist_recommendations(recommendations)

        for key in ["recommendations", "matches"]:
            with open(os.path.join(DATA_DIR, f"{key}.json"), "w", encoding="utf-8") as f:
                json.dump(m.results[key], f, indent=2, ensure_ascii=False)

        # ── Phase 4: Dashboard ────────────────────────────────
        log.info("=== Phase 4: Launching Dashboard ===")
        AgentInterface(m).step()
        log.info("=== All phases complete ===")


class MASModel(mesa.Model):
    def __init__(self):
        super().__init__()
        init_db()
        self.results: dict = {}
        self.dashboard_url = None
        self.dashboard_pid = None
        self._coordinator = AgentCoordinator(self)

    def run(self) -> dict:
        self._coordinator.step()
        return self.results


# ═══════════════════════════════════════════════════════════════
# CLI entry point
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)

    print("\n" + "=" * 60)
    print("  HIDE – Intelligent Alumni Observatory")
    print("  Multi-Agent System  |  GitHub-based data collection")
    print("=" * 60)
    print("""
  DATA SOURCE: GitHub public profiles (no credentials needed)
               Searches github.com for Tunisian developer profiles,
               scrapes name, bio, company, location, and languages.
               CSV seed data is always merged in as well.
""")

    model = MASModel()
    results = model.run()

    print("\n" + "=" * 60)
    print("  Pipeline Summary")
    print("=" * 60)
    print(f"  GitHub profiles scraped   : {results.get('phase1_scraped', 0)}")
    print(f"  Valid records             : {results.get('phase1_valid', 0)}")
    print(f"  Invalid records           : {results.get('phase1_invalid', 0)}")
    print(f"  Market skills found       : {len(results.get('skill_analysis', {}).get('market_demand', {}))}")
    print(f"  Skill gaps identified     : {len(results.get('skill_analysis', {}).get('market_gaps', []))}")
    print(f"  Recommendations generated : {len(results.get('recommendations', []))}")
    print("=" * 60)

    print("\n⏳ Starting dashboard...")
    time.sleep(2)
    url = model.dashboard_url or "http://localhost:8501"
    try:
        webbrowser.open(url)
    except Exception:
        pass
    print(f"🌐 Open: {url}")
    print("✅ Press Ctrl+C to stop.\n")
    try:
    
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping.")
