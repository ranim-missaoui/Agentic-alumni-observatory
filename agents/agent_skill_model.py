"""
agent_skill_model.py – Profiling Agent (AgentSkillModel)

Analyses skill distributions across alumni profiles AND
real market demand data scraped from job platforms (Wuzzuf/Indeed).
Identifies true gaps between what alumni have vs what employers want.
"""
import json
import logging
import os
from collections import Counter
import mesa

log = logging.getLogger("AgentSkillModel")

_HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_HERE, "data") if os.path.isdir(os.path.join(_HERE, "data")) \
    else os.path.join(os.path.dirname(_HERE), "data")

# Fallback market skills if scraper couldn't reach job sites
FALLBACK_MARKET_SKILLS = {
    "Machine Learning": 45, "Docker": 38, "React": 35, "Node.Js": 32,
    "Kubernetes": 28, "Cloud Computing": 27, "Aws": 26, "Devops": 25,
    "Deep Learning": 24, "Tensorflow": 22, "Nlp": 20, "Ci/Cd": 19,
    "Microservices": 18, "Power Bi": 17, "Tableau": 16, "Agile": 15,
    "Mongodb": 14, "Spark": 13, "Kafka": 12, "Pytorch": 11,
}

CURRICULUM_SKILLS = {
    "Python", "Java", "C++", "SQL", "Data Structures", "Algorithms",
    "Operating Systems", "Networks", "Mathematics", "Object Oriented Programming",
}


class AgentSkillModel(mesa.Agent):
    """
    Compares alumni skills against real market demand from job scraping.
    Produces a true gap analysis.
    """

    def __init__(self, model, profiles: list[dict]):
        super().__init__(model)
        self.profiles = profiles
        self.analysis: dict = {}

    def _load_market_skills(self) -> dict[str, int]:
        """Load real market skills scraped from job platforms."""
        path = os.path.join(DATA_DIR, "market_skills_raw.json")
        if os.path.exists(path):
            with open(path) as f:
                data = json.load(f)
            if data:
                log.info("Loaded %d market skills from job scrape.", len(data))
                return data
        log.warning("No market_skills_raw.json found — using fallback market data.")
        return FALLBACK_MARKET_SKILLS

    def step(self):
        # Alumni skill distribution
        all_alumni_skills = []
        for p in self.profiles:
            all_alumni_skills.extend(p.get("skills", []))
        alumni_skill_counts = Counter(all_alumni_skills)

        # Real market demand
        market_skills = self._load_market_skills()
        market_skill_set = set(k.lower() for k in market_skills.keys())
        alumni_skill_set  = set(s.lower() for s in all_alumni_skills)

        # Gap = in market top 20 but NOT in alumni profiles
        top_market = sorted(market_skills, key=market_skills.get, reverse=True)[:20]
        market_gaps = [s for s in top_market if s.lower() not in alumni_skill_set]


        threshold = max(1, len(self.profiles) * 0.3)
        trending = [s for s, c in alumni_skill_counts.most_common(20)
                    if s.lower() in market_skill_set and c >= threshold]
        top_skills = alumni_skill_counts.most_common(15)

        self.analysis = {
            "total_unique_skills":         len(alumni_skill_counts),
            "top_skills":                  [{"skill": s, "count": c} for s, c in top_skills],
            "trending_skills":             trending[:8],
            "market_demanded_present":     sorted(set(all_alumni_skills) & set(market_skills.keys())),
            "curriculum_skills_not_seen":  sorted(CURRICULUM_SKILLS - set(all_alumni_skills)),
            "market_gaps":                 market_gaps[:10],
            "skill_frequency":             dict(alumni_skill_counts),
            "market_demand":               dict(list(sorted(market_skills.items(),
                                               key=lambda x: x[1], reverse=True))[:20]),
            "data_source":                 "job_platform_scrape" if os.path.exists(
                                               os.path.join(DATA_DIR, "market_skills_raw.json")) else "fallback",
        }
        self.model.skill_analysis = self.analysis
        log.info("Skill analysis complete. %d alumni skills | %d gaps found.",
                 len(alumni_skill_counts), len(market_gaps))


class SkillModelRunner(mesa.Model):
    def __init__(self, profiles: list[dict]):
        super().__init__()
        self.skill_analysis: dict = {}
        self._agent = AgentSkillModel(self, profiles)

    def run(self) -> dict:
        self._agent.step()
        return self.skill_analysis
