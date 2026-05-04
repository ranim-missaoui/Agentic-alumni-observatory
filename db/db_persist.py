"""
db_persist.py – Persist validated alumni records + recommendations into SQLite.
Works in both flat-project layout and db/ subdirectory layout.
"""
import json
import logging
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in [_HERE, os.path.join(_HERE, ".."), os.path.join(_HERE, "db")]:
    if os.path.abspath(_p) not in sys.path:
        sys.path.insert(0, os.path.abspath(_p))

from db_init import get_connection, init_db

log = logging.getLogger("DBPersist")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")


def _upsert_skill(conn, skill_name: str) -> int:
    conn.execute(
        "INSERT OR IGNORE INTO Skills (skill_name) VALUES (?)", (skill_name,)
    )
    row = conn.execute(
        "SELECT skill_id FROM Skills WHERE skill_name = ?", (skill_name,)
    ).fetchone()
    return row["skill_id"]


def persist_alumni(validated_records: list[dict]) -> int:
    init_db()
    conn = get_connection()
    count = 0
    try:
        for rec in validated_records:
            email = rec.get("email")

            existing = None
            if email:
                existing = conn.execute(
                    "SELECT alumni_id FROM Alumni WHERE email = ?", (email,)
                ).fetchone()

            if existing:
                alumni_id = existing["alumni_id"]
                conn.execute(
                    """UPDATE Alumni
                       SET current_job_title=?, current_company=?, location=?,
                           updated_at=CURRENT_TIMESTAMP
                       WHERE alumni_id=?""",
                    (
                        rec.get("current_job_title"),
                        rec.get("current_company"),
                        rec.get("location"),
                        alumni_id,
                    ),
                )
            else:
                cur = conn.execute(
                    """INSERT INTO Alumni
                       (full_name, email, degree, graduation_year,
                        current_job_title, current_company, location,
                        linkedin_url, source)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (
                        rec.get("full_name"),
                        email,
                        rec.get("degree"),
                        rec.get("graduation_year"),
                        rec.get("current_job_title"),
                        rec.get("current_company"),
                        rec.get("location"),
                        rec.get("linkedin_url"),
                        rec.get("source", "scraped"),
                    ),
                )
                alumni_id = cur.lastrowid

            if not alumni_id:
                continue

            # Skills
            for skill_name in rec.get("merged_skills", []):
                skill_id = _upsert_skill(conn, skill_name)
                conn.execute(
                    "INSERT OR IGNORE INTO AlumniSkills (alumni_id, skill_id, source) VALUES (?,?,?)",
                    (alumni_id, skill_id, rec.get("source", "scraped")),
                )

            # Career path
            if rec.get("current_job_title") and rec.get("current_company"):
                existing_cp = conn.execute(
                    "SELECT path_id FROM CareerPaths WHERE alumni_id=? AND company=? AND job_title=?",
                    (alumni_id, rec["current_company"], rec["current_job_title"]),
                ).fetchone()
                if not existing_cp:
                    conn.execute(
                        "INSERT INTO CareerPaths (alumni_id, job_title, company, is_current) VALUES (?,?,?,1)",
                        (alumni_id, rec["current_job_title"], rec["current_company"]),
                    )

            # Audit log
            conn.execute(
                "INSERT INTO ScrapingLog (source, alumni_id, status, message) VALUES (?,?,'success','Persisted')",
                (rec.get("source", "scraped"), alumni_id),
            )
            count += 1

        conn.commit()
        log.info("Persisted %d alumni records.", count)
    except Exception as e:
        conn.rollback()
        log.error("Persistence error: %s", e)
        raise
    finally:
        conn.close()
    return count


def persist_students(students: list[dict]) -> int:
    """Insert sample students for recommendation context."""
    init_db()
    conn = get_connection()
    count = 0
    try:
        for s in students:
            existing = conn.execute(
                "SELECT student_id FROM Students WHERE email=?", (s.get("email", ""),)
            ).fetchone()
            if existing:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO Students (full_name, email, program, year, interests) VALUES (?,?,?,?,?)",
                (
                    s.get("full_name"),
                    s.get("email"),
                    s.get("program"),
                    s.get("year"),
                    json.dumps(s.get("interests", "").split(",")) if s.get("interests") else "[]",
                ),
            )
            count += 1
        conn.commit()
        log.info("Persisted %d students.", count)
    finally:
        conn.close()
    return count


def persist_recommendations(recommendations: list[dict]) -> int:
    """Persist AgentCoach recommendations to DB."""
    init_db()
    conn = get_connection()
    count = 0
    try:
        conn.execute("DELETE FROM Recommendations")
        for rec in recommendations:
            student_id = rec.get("student_id")
            if not student_id:
                continue
            for career in rec.get("suggested_careers", []):
                conn.execute(
                    "INSERT INTO Recommendations (student_id, suggestion_type, suggestion, score, source_alumni_ids) VALUES (?,?,?,?,?)",
                    (student_id, "career_path", career.get("title", ""), rec.get("score", 0.0), json.dumps([])),
                )
                count += 1
            for cert in rec.get("certifications", []):
                conn.execute(
                    "INSERT INTO Recommendations (student_id, suggestion_type, suggestion, score) VALUES (?,?,?,?)",
                    (student_id, "certification", cert, rec.get("score", 0.0)),
                )
                count += 1
            for intern in rec.get("internships", []):
                conn.execute(
                    "INSERT INTO Recommendations (student_id, suggestion_type, suggestion, score) VALUES (?,?,?,?)",
                    (student_id, "internship", intern, rec.get("score", 0.0)),
                )
                count += 1
        conn.commit()
        log.info("Persisted %d recommendation entries.", count)
    except Exception as e:
        conn.rollback()
        log.error("Recommendation persist error: %s", e)
        raise
    finally:
        conn.close()
    return count


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "data/validated_alumni.json"
    if not os.path.exists(path):
        print(f"[!] File not found: {path}")
        sys.exit(1)
    with open(path) as f:
        records = json.load(f)
    n = persist_alumni(records)
    print(f"✓ {n} alumni persisted.")
