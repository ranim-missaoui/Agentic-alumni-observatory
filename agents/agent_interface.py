"""
agent_interface.py – Interface Agent (AgentInterface)
"""
import logging
import os
import subprocess
import sys
import mesa

log = logging.getLogger("AgentInterface")


class AgentInterface(mesa.Agent):
    def __init__(self, model):
        super().__init__(model)
        self.process = None
        self.url = "http://localhost:8501"

    def step(self):
        """Launch Streamlit as a subprocess."""
        _agent_dir = os.path.dirname(os.path.abspath(__file__))
        # Support both flat layout (app.py next to agents) and subdirectory layout
        if os.path.exists(os.path.join(_agent_dir, "app.py")):
            _project_root = _agent_dir
        else:
            _project_root = os.path.dirname(_agent_dir)
        app_path = os.path.join(_project_root, "app.py")

        if not os.path.exists(app_path):
            log.error("app.py not found at %s — dashboard not launched.", app_path)
            return

        log.info("AgentInterface: launching Streamlit at %s", self.url)
        self.process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", app_path,
             "--server.headless", "true",
             "--server.port", "8501"],
            cwd=_project_root,
        )
        log.info("Dashboard running. PID=%s. Open: %s", self.process.pid, self.url)
        self.model.dashboard_url = self.url
        self.model.dashboard_pid = self.process.pid