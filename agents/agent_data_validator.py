"""
agent_data_validator.py – Observer Agent (AgentDataValidator)

Validates, normalises, and deduplicates raw alumni records
before persistence. Runs after AgentScraper.

Validation rules:
  - Required fields present
  - graduation_year plausible range
  - Email format
  - Skills deduplication / normalisation
  - Duplicate detection (same name + grad_year)
"""
import re
import json
import logging
from datetime import datetime
from typing import Optional

import mesa

log = logging.getLogger("AgentDataValidator")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")

CURRENT_YEAR = datetime.now().year
EMAIL_RE = re.compile(r"^[\w.+\-]+@[\w\-]+\.[a-zA-Z]{2,}$")

# Skill name normalisation map  (lowercase alias → canonical)
SKILL_ALIASES: dict[str, str] = {
    "ml":               "Machine Learning",
    "machine learning": "Machine Learning",
    "ai":               "Artificial Intelligence",
    "dl":               "Deep Learning",
    "js":               "JavaScript",
    "javascript":       "JavaScript",
    "py":               "Python",
    "python":           "Python",
    "react.js":         "React",
    "reactjs":          "React",
    "node.js":          "Node.js",
    "nodejs":           "Node.js",
    "postgresql":       "PostgreSQL",
    "postgres":         "PostgreSQL",
    "mysql":            "MySQL",
    "tf":               "TensorFlow",
    "tensorflow":       "TensorFlow",
    "sklearn":          "Scikit-learn",
    "scikit learn":     "Scikit-learn",
    "data analysis":    "Data Analysis",
    "data analytics":   "Data Analysis",
}


def _normalise_skill(raw: str) -> str:
    return SKILL_ALIASES.get(raw.strip().lower(), raw.strip().title())


def _normalise_skills(skills: list[str]) -> list[str]:
    seen, out = set(), []
    for s in skills:
        normed = _normalise_skill(s)
        if normed and normed.lower() not in seen:
            seen.add(normed.lower())
            out.append(normed)
    return sorted(out)


# ──────────────────────────────────────────────────────────────
# Validation result dataclass (plain dict for simplicity)
# ──────────────────────────────────────────────────────────────

def _make_result(record: dict, is_valid: bool, errors: list[str], warnings: list[str]) -> dict:
    return {
        "record": record,
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "validated_at": datetime.utcnow().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
# Mesa Agent
# ──────────────────────────────────────────────────────────────

class AgentDataValidator(mesa.Agent):
    """
    Validates one raw alumni record per step().
    Valid, normalised records are pushed to model.valid_alumni.
    Invalid records go to model.invalid_alumni with error details.
    """

    def __init__(self, model: "ValidatorModel", raw_record: dict):
        super().__init__(model)
        self.raw = raw_record
        self.result: Optional[dict] = None

    def step(self):
        record = dict(self.raw)
        errors: list[str] = []
        warnings: list[str] = []

        # ── 1. Required fields ────────────────────────────────
        for field in ["full_name", "degree", "graduation_year"]:
            if not record.get(field):
                errors.append(f"Missing required field: '{field}'")

        # ── 2. Graduation year range ──────────────────────────
        try:
            grad_year = int(record.get("graduation_year", 0))
            if not (1970 <= grad_year <= CURRENT_YEAR):
                errors.append(
                    f"graduation_year {grad_year} out of range [1970–{CURRENT_YEAR}]"
                )
            record["graduation_year"] = grad_year
        except (ValueError, TypeError):
            errors.append("graduation_year must be an integer")

        # ── 3. Email format ───────────────────────────────────
        email = record.get("email", "").strip()
        if email and not EMAIL_RE.match(email):
            warnings.append(f"Email format suspicious: '{email}'")
        record["email"] = email.lower() if email else None

        # ── 4. Name normalisation ─────────────────────────────
        record["full_name"] = record.get("full_name", "").strip().title()

        # ── 5. Skills normalisation ───────────────────────────
        raw_skills = record.get("merged_skills") or record.get("skills", "")
        if isinstance(raw_skills, str):
            raw_skills = [s.strip() for s in raw_skills.split(",") if s.strip()]
        record["merged_skills"] = _normalise_skills(raw_skills)

        if not record["merged_skills"]:
            warnings.append("No skills found for this alumni")

        # ── 6. Degree normalisation ───────────────────────────
        record["degree"] = record.get("degree", "").strip()

        # ── 7. Location ───────────────────────────────────────
        loc = (
            record.get("location")
            or record.get("github_location")
            or ""
        ).strip()
        record["location"] = loc or None

        # ── 8. Job title / company fallback ───────────────────
        if not record.get("current_job_title"):
            warnings.append("No current job title found")
        if not record.get("current_company"):
            warnings.append("No current company found")

        # ── Final ─────────────────────────────────────────────
        is_valid = len(errors) == 0
        self.result = _make_result(record, is_valid, errors, warnings)

        if is_valid:
            # Duplicate check within session
            key = (record["full_name"].lower(), record.get("graduation_year"))
            if key in self.model.seen_keys:
                warnings.append("Possible duplicate (same name + grad year)")
                self.model.duplicate_alumni.append(self.result)
            else:
                self.model.seen_keys.add(key)
                self.model.valid_alumni.append(self.result)
        else:
            self.model.invalid_alumni.append(self.result)
            log.warning(
                "Invalid record '%s': %s",
                record.get("full_name", "?"),
                "; ".join(errors),
            )


# ──────────────────────────────────────────────────────────────
# Mesa Model
# ──────────────────────────────────────────────────────────────

class ValidatorModel(mesa.Model):
    """
    Runs all AgentDataValidator agents.
    Outputs: valid_alumni, invalid_alumni, duplicate_alumni lists.
    """

    def __init__(self, raw_records: list[dict]):
        super().__init__()
        self.valid_alumni: list[dict] = []
        self.invalid_alumni: list[dict] = []
        self.duplicate_alumni: list[dict] = []
        self.seen_keys: set = set()
        self._agents_list: list[AgentDataValidator] = []

        for record in raw_records:
            agent = AgentDataValidator(self, record)
            self._agents_list.append(agent)

        log.info("ValidatorModel ready: %d records to validate.", len(raw_records))

    def run(self) -> dict:
        for agent in self._agents_list:
            agent.step()
        summary = {
            "total":      len(self.valid_alumni) + len(self.invalid_alumni),
            "valid":      len(self.valid_alumni),
            "invalid":    len(self.invalid_alumni),
            "duplicates": len(self.duplicate_alumni),
        }
        log.info(
            "Validation done → valid=%d  invalid=%d  duplicates=%d",
            summary["valid"], summary["invalid"], summary["duplicates"],
        )
        return summary


# ──────────────────────────────────────────────────────────────
# CLI entry point
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys, os

    raw_path = sys.argv[1] if len(sys.argv) > 1 else "data/scraped_alumni_raw.json"

    if not os.path.exists(raw_path):
        print(f"[!] Raw JSON not found: {raw_path}")
        sys.exit(1)

    with open(raw_path) as f:
        raw_records = json.load(f)

    model = ValidatorModel(raw_records)
    summary = model.run()
    print("\nValidation Summary:", json.dumps(summary, indent=2))

    # Save validated output
    os.makedirs("data", exist_ok=True)
    with open("data/validated_alumni.json", "w", encoding="utf-8") as f:
        json.dump([r["record"] for r in model.valid_alumni], f, indent=2)

    with open("data/invalid_alumni.json", "w", encoding="utf-8") as f:
        json.dump(model.invalid_alumni, f, indent=2)

    print("✓ Saved → data/validated_alumni.json")
    print("✓ Saved → data/invalid_alumni.json")
