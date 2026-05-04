"""
agent_matching.py – Recommendation Agent (AgentMatching)

Computes similarity scores between a student and alumni profiles
using Jaccard similarity on skills + degree alignment.
Returns ranked alumni mentors for each student.
"""
import logging
import mesa

log = logging.getLogger("AgentMatching")


def _jaccard(set_a: set, set_b: set) -> float:
    if not set_a and not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def _degree_match(student_program: str, alumni_degree: str) -> float:
    sp = student_program.lower()
    ad = (alumni_degree or "").lower()
    # Extract field keywords
    fields = ["computer science", "data science", "software", "ai", "network",
              "information systems", "mathematics", "electrical"]
    for f in fields:
        if f in sp and f in ad:
            return 1.0
    return 0.3  # partial match


class AgentMatching(mesa.Agent):
    def __init__(self, model, student: dict, alumni_profiles: list[dict]):
        super().__init__(model)
        self.student = student
        self.alumni_profiles = alumni_profiles
        self.matches: list[dict] = []

    def step(self):
        student_skills = set(
            s.strip().lower()
            for s in self.student.get("skills", "").split(",")
            if s.strip()
        )
        student_interests = set(
            s.strip().lower()
            for s in self.student.get("interests", "").split(",")
            if s.strip()
        )

        scored = []
        for alumni in self.alumni_profiles:
            alumni_skills = set(s.lower() for s in alumni.get("skills", []))
            skill_sim   = _jaccard(student_skills, alumni_skills)
            interest_sim = _jaccard(student_interests, alumni_skills)
            degree_sim   = _degree_match(
                self.student.get("program", ""),
                alumni.get("degree", "")
            )
            total_score = round(0.5 * skill_sim + 0.3 * interest_sim + 0.2 * degree_sim, 3)

            scored.append({
                "alumni_id":    alumni.get("alumni_id"),
                "alumni_name":  alumni.get("full_name"),
                "job_title":    alumni.get("current_job_title"),
                "company":      alumni.get("current_company"),
                "shared_skills": sorted(student_skills & alumni_skills),
                "score":        total_score,
            })

        # Return top 5 matches
        self.matches = sorted(scored, key=lambda x: x["score"], reverse=True)[:5]
        self.model.all_matches[self.student.get("student_id", self.unique_id)] = {
            "student": self.student.get("full_name"),
            "top_alumni_matches": self.matches,
        }
        log.info("Matching done for %s – top match: %s (%.2f)",
                 self.student.get("full_name"),
                 self.matches[0]["alumni_name"] if self.matches else "none",
                 self.matches[0]["score"] if self.matches else 0)


class MatchingModel(mesa.Model):
    def __init__(self, students: list[dict], alumni_profiles: list[dict]):
        super().__init__()
        self.all_matches: dict = {}
        self._agents = [AgentMatching(self, s, alumni_profiles) for s in students]

    def run(self) -> dict:
        for a in self._agents:
            a.step()
        return self.all_matches
