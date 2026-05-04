"""
agent_analyse.py – Profiling Agent (AgentAnalyse)

Analyses career trajectories:
  - Common career paths by degree
  - Sector distribution
  - Geographic mobility
  - Time-to-first-job estimation
"""
import logging
from collections import defaultdict, Counter
import mesa

log = logging.getLogger("AgentAnalyse")

SECTORS = {
    "Tech":     ["google","microsoft","amazon","meta","apple","startup","software","tech"],
    "Telecom":  ["orange","tunisie telecom","ooredoo","telecom"],
    "Consulting":["capgemini","accenture","deloitte","mckinsey","sofrecom"],
    "Finance":  ["bank","finance","insurance","bnp","société générale"],
    "Industry": ["stmicroelectronics","leoni","renault","vermeg"],
}

def _classify_sector(company: str) -> str:
    c = (company or "").lower()
    for sector, keywords in SECTORS.items():
        if any(kw in c for kw in keywords):
            return sector
    return "Other"


class AgentAnalyse(mesa.Agent):
    def __init__(self, model, profiles: list[dict]):
        super().__init__(model)
        self.profiles = profiles
        self.trajectory_report: dict = {}

    def step(self):
        by_degree: dict = defaultdict(list)
        sectors = []
        locations = []
        seniority_dist = Counter()
        exp_buckets = Counter()

        for p in self.profiles:
            by_degree[p.get("degree", "Unknown")].append(p.get("current_job_title", ""))
            sectors.append(_classify_sector(p.get("current_company", "")))
            if p.get("location"):
                locations.append(p["location"])
            seniority_dist[p.get("seniority_label", "Mid-Level")] += 1
            yoe = p.get("years_experience", 0)
            bucket = "0-2 yrs" if yoe <= 2 else ("3-5 yrs" if yoe <= 5 else "6+ yrs")
            exp_buckets[bucket] += 1

        # Most common job per degree
        common_jobs = {}
        for degree, jobs in by_degree.items():
            common_jobs[degree] = Counter(jobs).most_common(3)

        self.trajectory_report = {
            "total_alumni_analysed": len(self.profiles),
            "sector_distribution": dict(Counter(sectors)),
            "top_locations": Counter(locations).most_common(10),
            "seniority_distribution": dict(seniority_dist),
            "experience_buckets": dict(exp_buckets),
            "common_jobs_by_degree": {
                deg: [{"title": j, "count": c} for j, c in jobs]
                for deg, jobs in common_jobs.items()
            },
        }
        self.model.trajectory_report = self.trajectory_report
        log.info("Trajectory analysis complete for %d alumni.", len(self.profiles))


class AnalysisRunner(mesa.Model):
    def __init__(self, profiles: list[dict]):
        super().__init__()
        self.trajectory_report: dict = {}
        self._agent = AgentAnalyse(self, profiles)

    def run(self) -> dict:
        self._agent.step()
        return self.trajectory_report
