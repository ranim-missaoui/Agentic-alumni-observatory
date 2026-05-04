## Intelligent Alumni Observatory
### Multi-Agent Smart Career Center

---

## Quick Start

```bash
pip install -r requirements.txt

# Run full pipeline (all 9 agents)
python agents/agent_coordinator.py
```

---

## Project Structure

```
hide_project/
├── agents/
│   ├── agent_coordinator.py     # AgentCoordinator – master orchestrator
│   ├── agent_scraper.py         # AgentScraper – data collection
│   ├── agent_data_validator.py  # AgentDataValidator – validation
│   ├── agent_alumni.py          # AgentAlumni – profile builder
│   ├── agent_skill_model.py     # AgentSkillModel – skill gap analysis
│   ├── agent_analyse.py         # AgentAnalyse – trajectory analysis
│   ├── agent_coach.py           # AgentCoach – career recommendations
│   ├── agent_matching.py        # AgentMatching – Jaccard alumni-student matching
│   └── agent_interface.py       # AgentInterface – launches Streamlit (Mesa agent)
├── db/
│   ├── schema.sql               # Full relational schema (SQLite)
│   ├── db_init.py               # DB initialisation
│   └── db_persist.py            # Alumni + student + recommendation persistence
├── data/
│   └── alumni_sample.csv        # University-provided alumni list
├── app.py                       # Streamlit dashboard (4 pages, Plotly charts)
├── pipeline_step1.py            # Week 2 standalone runner
├── HIDE_Project_Report.docx     # Project report
└── requirements.txt
```

---

## Pipeline Phases

| Phase | Agents | Output |
|---|---|---|
| 1 – Collection | AgentScraper, AgentDataValidator | Validated alumni in SQLite |
| 2 – Profiling | AgentAlumni, AgentSkillModel, AgentAnalyse | JSON profiles + analysis |
| 3 – Recommendations | AgentCoach, AgentMatching | Recommendations in DB + JSON |
| 4 – Interface | AgentInterface | Streamlit running at localhost:8501 |
