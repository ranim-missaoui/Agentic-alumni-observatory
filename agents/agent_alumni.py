"""
agent_alumni.py – Profiling Agent (AgentAlumni)

Builds a structured alumni profile from DB records,
computes career seniority, and enriches with trajectory metadata.
"""
import json
import logging
from datetime import datetime
import mesa

log = logging.getLogger("AgentAlumni")

SENIORITY_MAP = {
    "intern": 0, "junior": 1, "associate": 1,
    "mid": 2, "developer": 2, "engineer": 2, "analyst": 2,
    "senior": 3, "lead": 4, "principal": 4,
    "manager": 5, "director": 6, "vp": 7, "head": 7,
    "cto": 8, "ceo": 8,
}

def _infer_seniority(title: str) -> int:
    title_lower = (title or "").lower()
    for kw, level in SENIORITY_MAP.items():
        if kw in title_lower:
            return level
    return 2  # default mid-level


class AgentAlumni(mesa.Agent):
    """
    One agent per alumni. Enriches profile with computed fields.
    Output stored in self.profile dict.
    """

    def __init__(self, model, alumni_record: dict):
        super().__init__(model)
        self.raw = alumni_record
        self.profile: dict = {}

    def step(self):
        r = self.raw
        years_since_grad = datetime.now().year - int(r.get("graduation_year", datetime.now().year))

        self.profile = {
            "alumni_id":        r.get("alumni_id"),
            "full_name":        r.get("full_name"),
            "degree":           r.get("degree"),
            "graduation_year":  r.get("graduation_year"),
            "current_job_title": r.get("current_job_title", ""),
            "current_company":  r.get("current_company", ""),
            "location":         r.get("location", ""),
            "skills":           (
                [s.strip() for s in r["skills"].split(",") if s.strip()]
                if isinstance(r.get("skills"), str)
                else (r.get("skills") or [])
            ),
            "total_positions":  r.get("total_positions", 0),
            "years_experience": years_since_grad,
            "seniority_level":  _infer_seniority(r.get("current_job_title", "")),
            "seniority_label":  self._seniority_label(_infer_seniority(r.get("current_job_title", ""))),
        }
        self.model.profiles.append(self.profile)

    @staticmethod
    def _seniority_label(level: int) -> str:
        labels = {0:"Intern",1:"Junior",2:"Mid-Level",3:"Senior",4:"Lead",
                  5:"Manager",6:"Director",7:"VP/Head",8:"C-Level"}
        return labels.get(level, "Mid-Level")


class AlumniProfilerModel(mesa.Model):
    def __init__(self, alumni_records: list[dict]):
        super().__init__()
        self.profiles: list[dict] = []
        self._agents = [AgentAlumni(self, r) for r in alumni_records]

    def run(self) -> list[dict]:
        for a in self._agents:
            a.step()
        log.info("Profiled %d alumni.", len(self.profiles))
        return self.profiles
