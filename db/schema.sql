-- ============================================================
-- HIDE Project – Intelligent Alumni Observatory
-- Database Schema v1.0
-- ============================================================

PRAGMA foreign_keys = ON;  -- Enable FK enforcement (SQLite)

-- ------------------------------------------------------------
-- Alumni: core profile and career snapshot
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Alumni (
    alumni_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name       TEXT    NOT NULL,
    email           TEXT    UNIQUE,
    degree          TEXT    NOT NULL,       -- e.g. "BSc Computer Science"
    graduation_year INTEGER NOT NULL,
    current_job_title TEXT,
    current_company  TEXT,
    location         TEXT,
    linkedin_url     TEXT,
    source           TEXT    DEFAULT 'scraped', -- 'csv' | 'scraped' | 'api'
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Skills: normalised skill catalogue
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Skills (
    skill_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name  TEXT    NOT NULL UNIQUE,
    domain      TEXT,          -- e.g. 'Data Science', 'Web Dev', 'Soft Skills'
    category    TEXT           -- 'technical' | 'soft' | 'tool' | 'language'
);

-- ------------------------------------------------------------
-- AlumniSkills: M-N between Alumni and Skills
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS AlumniSkills (
    alumni_id   INTEGER NOT NULL REFERENCES Alumni(alumni_id) ON DELETE CASCADE,
    skill_id    INTEGER NOT NULL REFERENCES Skills(skill_id)  ON DELETE CASCADE,
    proficiency TEXT,           -- 'beginner' | 'intermediate' | 'expert'
    source      TEXT,           -- where this skill was found
    PRIMARY KEY (alumni_id, skill_id)
);

-- ------------------------------------------------------------
-- CareerPaths: one row per job in an alumni's history
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS CareerPaths (
    path_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    alumni_id       INTEGER NOT NULL REFERENCES Alumni(alumni_id) ON DELETE CASCADE,
    job_title       TEXT    NOT NULL,
    company         TEXT    NOT NULL,
    start_date      TEXT,           -- ISO-8601 "YYYY-MM" or "YYYY"
    end_date        TEXT,           -- NULL if current
    is_current      INTEGER DEFAULT 0,
    description     TEXT,
    location        TEXT,
    certifications  TEXT,           -- JSON array of cert names
    experience_years REAL
);

-- ------------------------------------------------------------
-- Students: student profiles for recommendations
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Students (
    student_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name   TEXT    NOT NULL,
    email       TEXT    UNIQUE,
    program     TEXT    NOT NULL,
    year        INTEGER,            -- current study year
    interests   TEXT,               -- JSON array
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- StudentSkills: M-N between Students and Skills
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS StudentSkills (
    student_id  INTEGER NOT NULL REFERENCES Students(student_id) ON DELETE CASCADE,
    skill_id    INTEGER NOT NULL REFERENCES Skills(skill_id)     ON DELETE CASCADE,
    proficiency TEXT,
    PRIMARY KEY (student_id, skill_id)
);

-- ------------------------------------------------------------
-- Recommendations: generated career suggestions
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Recommendations (
    recommendation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id        INTEGER NOT NULL REFERENCES Students(student_id) ON DELETE CASCADE,
    suggestion_type   TEXT    NOT NULL,  -- 'internship' | 'certification' | 'career_path'
    suggestion        TEXT    NOT NULL,
    score             REAL,             -- relevance score 0-1
    source_alumni_ids TEXT,             -- JSON array of alumni_id
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- ScrapingLog: audit trail for observer agents
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ScrapingLog (
    log_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    source      TEXT    NOT NULL,       -- 'linkedin_mock' | 'github' | 'csv'
    alumni_id   INTEGER REFERENCES Alumni(alumni_id),
    status      TEXT    NOT NULL,       -- 'success' | 'failed' | 'skipped'
    message     TEXT,
    scraped_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Useful views
-- ------------------------------------------------------------
CREATE VIEW IF NOT EXISTS AlumniFullProfile AS
SELECT
    a.alumni_id,
    a.full_name,
    a.degree,
    a.graduation_year,
    a.current_job_title,
    a.current_company,
    a.location,
    GROUP_CONCAT(DISTINCT s.skill_name) AS skills,
    COUNT(DISTINCT cp.path_id)           AS total_positions
FROM Alumni a
LEFT JOIN AlumniSkills ask ON ask.alumni_id = a.alumni_id
LEFT JOIN Skills s         ON s.skill_id    = ask.skill_id
LEFT JOIN CareerPaths cp   ON cp.alumni_id  = a.alumni_id
GROUP BY a.alumni_id;

-- Sample seed data for Skills
INSERT OR IGNORE INTO Skills (skill_name, domain, category) VALUES
    ('Python',          'Programming',  'technical'),
    ('Machine Learning','Data Science', 'technical'),
    ('SQL',             'Database',     'technical'),
    ('JavaScript',      'Web Dev',      'technical'),
    ('React',           'Web Dev',      'tool'),
    ('Communication',   'Soft Skills',  'soft'),
    ('Data Analysis',   'Data Science', 'technical'),
    ('Deep Learning',   'Data Science', 'technical'),
    ('Project Management','Management', 'soft'),
    ('Docker',          'DevOps',       'tool');
