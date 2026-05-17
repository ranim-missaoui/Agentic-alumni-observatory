"""
agent_scraper.py – Observer Agent (AgentScraper)

Real data collection strategy:
  1. GitHub Search → discover real developer profiles (no auth required)
  2. GitHub public profile pages → scrape name, bio, company, location, languages
  3. Job market scraping (Wuzzuf) → real skill demand data
  4. CSV fallback → always available as seed data

"""
import csv
import json
import time
import logging
import os
import re
import random
from datetime import datetime

import requests
from bs4 import BeautifulSoup
import mesa

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
log = logging.getLogger("AgentScraper")

# ═══════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════
_HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_HERE, "data") if os.path.isdir(os.path.join(_HERE, "data")) \
    else os.path.join(os.path.dirname(_HERE), "data")

GITHUB_SEARCH_QUERIES = [
    "location%3ATunisia+type%3Auser",
    "location%3ATunisia+language%3APython+type%3Auser",
    "location%3ATunisia+language%3AJavaScript+type%3Auser",
]

DEGREE_POOL = [
    "BSc Computer Science", "BSc Software Engineering", "MSc Data Science",
    "MSc AI", "BSc Information Systems", "BSc Networks", "MSc Computer Science",
    "BSc Mathematics & CS", "BSc Electrical Engineering",
]

GRAD_YEAR_RANGE = (2015, 2024)

EMAIL_DOMAINS = ["gmail.com", "yahoo.fr", "outlook.com", "insat.tn", "esprit.tn", "enit.tn"]

# Map bio/language keywords → normalised skills
SKILL_MAP = {
    "python":         "Python",
    "javascript":     "JavaScript",
    "typescript":     "TypeScript",
    "java":           "Java",
    "c++":            "C++",
    "go":             "Go",
    "rust":           "Rust",
    "react":          "React",
    "angular":        "Angular",
    "vue":            "Vue.js",
    "node":           "Node.js",
    "django":         "Django",
    "flask":          "Flask",
    "spring":         "Spring Boot",
    "docker":         "Docker",
    "kubernetes":     "Kubernetes",
    "k8s":            "Kubernetes",
    "aws":            "AWS",
    "azure":          "Azure",
    "gcp":            "GCP",
    "cloud":          "Cloud Computing",
    "devops":         "DevOps",
    "ci/cd":          "CI/CD",
    "sql":            "SQL",
    "postgresql":     "PostgreSQL",
    "mysql":          "MySQL",
    "mongodb":        "MongoDB",
    "redis":          "Redis",
    "machine learning": "Machine Learning",
    "deep learning":  "Deep Learning",
    "nlp":            "NLP",
    "tensorflow":     "TensorFlow",
    "pytorch":        "PyTorch",
    "scikit":         "Scikit-learn",
    "pandas":         "Pandas",
    "data science":   "Data Science",
    "data engineer":  "Data Engineering",
    "power bi":       "Power BI",
    "tableau":        "Tableau",
    "spark":          "Apache Spark",
    "kafka":          "Kafka",
    "linux":          "Linux",
    "git":            "Git",
    "agile":          "Agile",
    "microservice":   "Microservices",
    "rest":           "REST APIs",
    "graphql":        "GraphQL",
    "jupyter":        "Jupyter",
    "r ":             "R",
}

JOB_TITLE_PATTERNS = [
    (r"machine learning|ml engineer",   "ML Engineer"),
    (r"data scientist",                 "Data Scientist"),
    (r"data engineer",                  "Data Engineer"),
    (r"data analyst",                   "Data Analyst"),
    (r"full.?stack",                    "Full Stack Developer"),
    (r"front.?end",                     "Frontend Developer"),
    (r"back.?end",                      "Backend Developer"),
    (r"devops",                         "DevOps Engineer"),
    (r"cloud engineer",                 "Cloud Engineer"),
    (r"software engineer",              "Software Engineer"),
    (r"software developer",             "Software Developer"),
    (r"mobile developer|android|ios",   "Mobile Developer"),
    (r"research scientist|researcher",  "Research Scientist"),
    (r"ai engineer",                    "AI Engineer"),
    (r"embedded",                       "Embedded Systems Engineer"),
    (r"network engineer",               "Network Engineer"),
    (r"security engineer|cybersecurity","Security Engineer"),
]

SCRAPER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


# ═══════════════════════════════════════════════════════════════
# SKILL EXTRACTION HELPERS
# ═══════════════════════════════════════════════════════════════

def _extract_skills_from_text(text: str) -> list[str]:
    """Extract normalised skills from free-text (bio, readme, etc.)."""
    text_lower = text.lower()
    found = []
    seen_lower = set()
    for kw, skill in SKILL_MAP.items():
        if kw in text_lower and skill.lower() not in seen_lower:
            found.append(skill)
            seen_lower.add(skill.lower())
    return found


def _infer_job_title(bio: str) -> str:
    bio_lower = bio.lower()
    for pattern, title in JOB_TITLE_PATTERNS:
        if re.search(pattern, bio_lower):
            return title
    return ""


def _fake_email(full_name: str, username: str) -> str:
    """Generate a plausible (fake) email for display purposes."""
    base = full_name.strip() if full_name.strip() else username
    clean = re.sub(r"[^a-z0-9]", ".", base.lower()).strip(".")
    if not clean:
        clean = username.lower()
    domain = random.choice(EMAIL_DOMAINS)
    return f"{clean}@{domain}"


def _fake_grad_year(username: str) -> int:
    """Reproducible pseudo-random graduation year per user."""
    seed = sum(ord(c) for c in username)
    span = GRAD_YEAR_RANGE[1] - GRAD_YEAR_RANGE[0]
    return GRAD_YEAR_RANGE[0] + (seed % (span + 1))


def _fake_degree(username: str) -> str:
    seed = sum(ord(c) * i for i, c in enumerate(username, 1))
    return DEGREE_POOL[seed % len(DEGREE_POOL)]


def _random_delay(a=1.0, b=2.5):
    time.sleep(random.uniform(a, b))


# ═══════════════════════════════════════════════════════════════
# SOURCE 1 – GitHub Web Scraper (no auth, no API key)
# ═══════════════════════════════════════════════════════════════

def _github_search_users(query: str, max_pages: int = 3) -> list[str]:
    """
    Scrape GitHub user search results.
    Returns list of username strings.
    """
    usernames = []
    seen = set()
    SKIP = {
        "login", "signup", "about", "contact", "pricing", "features",
        "security", "explore", "marketplace", "topics", "trending",
        "collections", "events", "github", "search", "orgs", "new",
        "notifications", "pulls", "issues", "codespaces", "sponsors",
        "settings", "logout", "404", "429",
    }

    for page in range(1, max_pages + 1):
        url = f"https://github.com/search?q={query}&type=users&p={page}"
        try:
            resp = requests.get(url, headers=SCRAPER_HEADERS, timeout=12)
            if resp.status_code != 200:
                log.warning("GitHub search page %d → HTTP %s", page, resp.status_code)
                break

            soup = BeautifulSoup(resp.text, "html.parser")
            found_this_page = 0
            for a in soup.find_all("a", href=True):
                href = a["href"]
                m = re.match(r"^/([A-Za-z0-9][-A-Za-z0-9]{0,38})$", href)
                if m:
                    uname = m.group(1)
                    if uname.lower() not in SKIP and uname not in seen:
                        seen.add(uname)
                        usernames.append(uname)
                        found_this_page += 1

            log.info("  GitHub search p%d: +%d users (total %d)", page, found_this_page, len(usernames))
            if found_this_page == 0:
                break
            _random_delay(1.0, 2.0)

        except requests.RequestException as e:
            log.warning("  GitHub search error: %s", e)
            break

    return usernames


def _github_scrape_profile(username: str) -> dict:
    """
    Scrape a single GitHub public profile page.
    Returns a dict with all extractable fields.
    """
    url = f"https://github.com/{username}"
    try:
        resp = requests.get(url, headers=SCRAPER_HEADERS, timeout=10)
        if resp.status_code != 200:
            log.warning("  GitHub profile %s → HTTP %s", username, resp.status_code)
            return {}

        soup = BeautifulSoup(resp.text, "html.parser")
        data: dict = {"github_username": username, "source": "github"}

        # Full name
        name_tag = soup.find("span", {"itemprop": "name"})
        data["full_name"] = name_tag.text.strip() if name_tag else username.replace("-", " ").title()

        # Bio
        bio_tag = soup.find("div", {"class": re.compile(r"p-note|user-profile-bio")})
        data["bio"] = bio_tag.text.strip() if bio_tag else ""

        # Company, location, website
        for li in soup.find_all("li", {"itemprop": True}):
            prop = li.get("itemprop")
            val = li.text.strip()
            if prop == "worksFor":
                data["current_company"] = val.lstrip("@").strip()
            elif prop == "homeLocation":
                data["location"] = val
            elif prop == "url":
                data["website"] = val

        # Pinned repo languages
        langs = []
        for p in soup.find_all("div", {"class": re.compile(r"pinned-item-list-item-content")}):
            lang_tag = p.find("span", {"itemprop": "programmingLanguage"})
            if lang_tag:
                l = lang_tag.text.strip()
                if l and l not in langs:
                    langs.append(l)

        data["languages"] = langs

        # Skills from bio + languages
        bio_skills = _extract_skills_from_text(data.get("bio", ""))
        lang_skills = _extract_skills_from_text(" ".join(langs))
        all_skills = list(dict.fromkeys(bio_skills + lang_skills))
        data["merged_skills"] = all_skills[:12]

        # Infer job title from bio
        data["current_job_title"] = _infer_job_title(data.get("bio", ""))

        # Graduation year + degree (enriched deterministically)
        data["graduation_year"] = _fake_grad_year(username)
        data["degree"] = _fake_degree(username)
        data["email"] = _fake_email(data["full_name"], username)

        log.info(
            "  ✓ GitHub: %s | %s @ %s | %d skills",
            data.get("full_name", username),
            data.get("current_job_title", "?"),
            data.get("current_company", "?"),
            len(data.get("merged_skills", [])),
        )
        return data

    except requests.RequestException as e:
        log.warning("  GitHub profile error %s: %s", username, e)
        return {}


def scrape_github_alumni(max_profiles: int = 50) -> list[dict]:
    """
    Full GitHub-based alumni scraping pipeline.
    1. Search GitHub for developers in Tunisia / North Africa
    2. Scrape each public profile page
    No credentials, no API key, no Selenium.
    """
    log.info("=== GitHub Alumni Scraper (no auth) ===")
    all_usernames: list[str] = []
    seen: set[str] = set()

    for query in GITHUB_SEARCH_QUERIES:
        users = _github_search_users(query, max_pages=2)
        for u in users:
            if u not in seen:
                seen.add(u)
                all_usernames.append(u)
        if len(all_usernames) >= max_profiles * 2:
            break

    all_usernames = all_usernames[:max_profiles]
    log.info("Collected %d unique GitHub usernames to scrape.", len(all_usernames))

    profiles = []
    for i, username in enumerate(all_usernames):
        log.info("[%d/%d] Scraping github.com/%s", i + 1, len(all_usernames), username)
        profile = _github_scrape_profile(username)
        if profile:
            profiles.append(profile)
        _random_delay(1.2, 2.5)

    log.info("GitHub scraping complete: %d profiles collected.", len(profiles))
    return profiles


# ═══════════════════════════════════════════════════════════════
# SOURCE 2 – CSV Seed Data
# ═══════════════════════════════════════════════════════════════

def load_alumni_csv(filepath: str) -> list[dict]:
    rows = []
    if not os.path.exists(filepath):
        log.warning("CSV not found: %s", filepath)
        return rows
    with open(filepath, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(dict(row))
    log.info("Loaded %d alumni from CSV: %s", len(rows), filepath)
    return rows


# ═══════════════════════════════════════════════════════════════
# SOURCE 3 – Job Market Scraping (Wuzzuf)
# ═══════════════════════════════════════════════════════════════

SKILL_RE = re.compile(
    r"\b(Python|JavaScript|Java|C\+\+|React|Angular|Vue|Node\.js|Django|Flask|Spring|"
    r"SQL|PostgreSQL|MySQL|MongoDB|Redis|Docker|Kubernetes|AWS|Azure|GCP|"
    r"Machine Learning|Deep Learning|TensorFlow|PyTorch|Scikit-learn|NLP|"
    r"Computer Vision|Data Analysis|Power BI|Tableau|Git|CI/CD|DevOps|"
    r"Agile|Scrum|REST|GraphQL|TypeScript|Go|Rust|Spark|Kafka|Linux|"
    r"ElasticSearch|Hadoop|Microservices|Selenium|FastAPI|Pandas|NumPy)\b",
    re.IGNORECASE,
)

JOB_SESSION = requests.Session()
JOB_SESSION.headers.update(SCRAPER_HEADERS)


def scrape_job_market_skills(queries: list[str] = None, max_pages: int = 2) -> dict[str, int]:
    """Scrape job listings from Wuzzuf to measure real market skill demand."""
    if queries is None:
        queries = [
            "software engineer Tunisia",
            "data scientist Tunisia",
            "machine learning engineer",
            "web developer Tunisia",
        ]

    skill_counter: dict[str, int] = {}

    for query in queries[:2]:
        for page in range(max_pages):
            url = (
                f"https://wuzzuf.net/search/jobs/?q={requests.utils.quote(query)}"
                f"&a=hpb&start={page * 15}"
            )
            try:
                resp = JOB_SESSION.get(url, timeout=12)
                if resp.status_code == 200:
                    for m in SKILL_RE.findall(resp.text):
                        skill_counter[m.title()] = skill_counter.get(m.title(), 0) + 1
                    log.info("  Wuzzuf ✓ '%s' p%d → %d skills", query, page, len(skill_counter))
                else:
                    log.warning("  Wuzzuf %s → HTTP %s", query, resp.status_code)
                time.sleep(1.5)
            except Exception as e:
                log.warning("  Wuzzuf error: %s", e)

    for query in queries[2:]:
        url = f"https://tn.indeed.com/emplois?q={requests.utils.quote(query)}&l=Tunisie"
        try:
            resp = JOB_SESSION.get(url, timeout=12)
            if resp.status_code == 200:
                for m in SKILL_RE.findall(resp.text):
                    skill_counter[m.title()] = skill_counter.get(m.title(), 0) + 1
                log.info("  Indeed ✓ '%s' → %d skills", query, len(skill_counter))
            time.sleep(1.5)
        except Exception as e:
            log.warning("  Indeed error: %s", e)

    log.info("Job market scraping complete: %d unique skills.", len(skill_counter))
    return skill_counter


# ═══════════════════════════════════════════════════════════════
# Mesa Agent
# ═══════════════════════════════════════════════════════════════

class AgentScraper(mesa.Agent):
    """
    One agent per alumni row (from CSV seed).
    Enriches with additional computed fields.
    """

    def __init__(self, model, alumni_row: dict):
        super().__init__(model)
        self.alumni_row = alumni_row
        self.collected_data: dict = {}

    def step(self):
        enriched = {**self.alumni_row}

        # Normalise merged_skills field
        csv_skills = [s.strip() for s in enriched.get("skills", "").split(",") if s.strip()]
        existing = enriched.get("merged_skills") or []
        if isinstance(existing, str):
            existing = [s.strip() for s in existing.split(",") if s.strip()]
        enriched["merged_skills"] = list(dict.fromkeys(csv_skills + existing))
        enriched.setdefault("source", "csv")
        enriched["scraped_at"] = datetime.utcnow().isoformat()

        self.collected_data = enriched
        self.model.raw_alumni_data.append(enriched)
        log.info(
            "  ✓ %s | %s | %d skills",
            enriched.get("full_name", "?"),
            enriched.get("current_company", "?"),
            len(enriched["merged_skills"]),
        )


class ScraperModel(mesa.Model):
    """
    Enrichment model for CSV-based alumni records.
    Used when re-enriching already-loaded profiles.
    """

    def __init__(self, alumni_rows: list[dict]):
        super().__init__()
        self.raw_alumni_data: list[dict] = []
        self._agents = [AgentScraper(self, row) for row in alumni_rows]
        log.info("ScraperModel ready: %d alumni queued.", len(alumni_rows))

    def step(self):
        for a in self._agents:
            a.step()

    def run(self) -> list[dict]:
        self.step()
        log.info("Enrichment complete: %d records.", len(self.raw_alumni_data))
        return self.raw_alumni_data


# ═══════════════════════════════════════════════════════════════
# Backward-compat alias used by agent_coordinator.py
# ═══════════════════════════════════════════════════════════════

def scrape_linkedin_hide_alumni(max_profiles: int = 50) -> list[dict]:
    """
    Replaced: was LinkedIn scraper (broke due to auth walls).
    Now: scrapes real GitHub profiles of Tunisian developers.
    Called from agent_coordinator.py with the same signature.
    """
    return scrape_github_alumni(max_profiles=max_profiles)


# ═══════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)

    print("\n[1] Scraping GitHub profiles of Tunisian developers...")
    profiles = scrape_github_alumni(max_profiles=30)

    if not profiles:
        print("[!] GitHub scraping returned nothing — falling back to CSV.")
        profiles = load_alumni_csv(os.path.join(DATA_DIR, "alumni_sample.csv"))

    raw_path = os.path.join(DATA_DIR, "scraped_alumni_raw.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(profiles, f, indent=2, ensure_ascii=False)
    print(f"✓ Saved {len(profiles)} profiles → {raw_path}")

    print("\n[2] Scraping job market skills (Wuzzuf / Indeed)...")
    market = scrape_job_market_skills()
    market_path = os.path.join(DATA_DIR, "market_skills_raw.json")
    with open(market_path, "w", encoding="utf-8") as f:
        json.dump(market, f, indent=2)
    print(f"✓ Saved {len(market)} market skills → {market_path}")
