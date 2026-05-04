"""
agent_coach.py – Recommendation Agent (AgentCoach)

Generates personalised career recommendations for students
by analysing alumni trajectories and skill gaps.
"""
import logging
from collections import Counter
import mesa

log = logging.getLogger("AgentCoach")

CERTIFICATIONS = {
    "Machine Learning":  ["Google ML Certificate", "AWS ML Specialty", "DeepLearning.AI TensorFlow"],
    "Data Science":      ["IBM Data Science", "Google Data Analytics", "Coursera Data Science"],
    "Deep Learning":     ["DeepLearning.AI Specialization", "Fast.ai Practical DL"],
    "Cloud Computing":   ["AWS Solutions Architect", "Google Cloud ACE", "Azure AZ-900"],
    "DevOps":            ["Docker Certified Associate", "CKA (Kubernetes)", "AWS DevOps Engineer"],
    "Web Development":   ["Meta Frontend Developer", "freeCodeCamp Full Stack"],
    "Data Analysis":     ["Google Data Analytics", "Microsoft PL-300 Power BI"],
    "Project Management":["PMP", "PRINCE2", "PMI-ACP Agile"],
}

INTERNSHIP_DOMAINS = {
    "Machine Learning":  ["AI Research Internship", "Data Science Intern", "ML Engineering Intern"],
    "Web Development":   ["Frontend Intern", "Full Stack Intern", "UX/UI Intern"],
    "Data Analysis":     ["Business Intelligence Intern", "Data Analyst Intern"],
    "DevOps":            ["Cloud Intern", "Platform Engineering Intern"],
    "Networks":          ["Network Engineering Intern", "Security Intern"],
}


def _recommend_for_student(student: dict, alumni_profiles: list[dict], skill_gaps: list[str]) -> dict:
    student_skills = set(s.strip() for s in student.get("skills", "").split(",") if s.strip())
    student_interests = set(s.strip() for s in student.get("interests", "").split(",") if s.strip())
    program = student.get("program", "")

    # Find alumni with similar background
    similar_alumni = [
        p for p in alumni_profiles
        if program.lower() in (p.get("degree") or "").lower()
        or bool(student_skills & set(p.get("skills", [])))
    ]

    # Most common job titles among similar alumni
    similar_jobs = Counter(
        p.get("current_job_title", "") for p in similar_alumni
        if p.get("current_job_title")
    ).most_common(3)

    # Missing skills (student vs alumni)
    alumni_skill_pool = set()
    for p in similar_alumni:
        alumni_skill_pool.update(p.get("skills", []))
    missing_skills = list(alumni_skill_pool - student_skills)[:5]

    # Certifications
    certs = []
    for interest in list(student_interests) + missing_skills:
        for domain, domain_certs in CERTIFICATIONS.items():
            if domain.lower() in interest.lower() or interest.lower() in domain.lower():
                certs.extend(domain_certs)
    certs = list(dict.fromkeys(certs))[:4]  # deduplicate, limit 4

    # Internships
    internships = []
    for interest in list(student_interests) + missing_skills:
        for domain, opts in INTERNSHIP_DOMAINS.items():
            if domain.lower() in interest.lower() or interest.lower() in domain.lower():
                internships.extend(opts)
    internships = list(dict.fromkeys(internships))[:3]

    return {
        "student_id":        student.get("student_id"),
        "student_name":      student.get("full_name"),
        "program":           program,
        "suggested_careers": [{"title": j, "alumni_count": c} for j, c in similar_jobs],
        "missing_skills":    missing_skills,
        "certifications":    certs if certs else ["Google IT Support Certificate"],
        "internships":       internships if internships else ["General Software Engineering Intern"],
        "similar_alumni_count": len(similar_alumni),
        "score":             round(min(1.0, len(similar_alumni) / max(1, len(alumni_profiles))), 2),
    }


class AgentCoach(mesa.Agent):
    def __init__(self, model, student: dict, alumni_profiles: list[dict], skill_gaps: list[str]):
        super().__init__(model)
        self.student = student
        self.alumni_profiles = alumni_profiles
        self.skill_gaps = skill_gaps
        self.recommendation: dict = {}

    def step(self):
        self.recommendation = _recommend_for_student(
            self.student, self.alumni_profiles, self.skill_gaps
        )
        self.model.recommendations.append(self.recommendation)
        log.info("Recommendation generated for %s", self.student.get("full_name"))


class CoachModel(mesa.Model):
    def __init__(self, students: list[dict], alumni_profiles: list[dict], skill_gaps: list[str]):
        super().__init__()
        self.recommendations: list[dict] = []
        self._agents = [
            AgentCoach(self, s, alumni_profiles, skill_gaps)
            for s in students
        ]

    def run(self) -> list[dict]:
        for a in self._agents:
            a.step()
        return self.recommendations
