"""
agent_interface.py – Interface Agent (AgentInterface)

A proper Mesa agent that launches the Streamlit dashboard.
Satisfies the spec requirement that AgentInterface be part of the MAS.
"""
import logging
import os
import subprocess
import sys
import mesa

log = logging.getLogger("AgentInterface")


class AgentInterface(mesa.Agent):
    """
    Interface agent: launches the Streamlit web dashboard.
    In the MAS lifecycle, this agent is activated last (Phase 4)
    after all data collection, profiling, and recommendation phases.
    """

    def __init__(self, model):
        super().__init__(model)
        self.process = None
        self.url = "http://localhost:8501"

    def step(self):
        """Launch Streamlit as a subprocess."""
        app_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app.py")
        log.info("AgentInterface: launching Streamlit dashboard at %s", self.url)
        self.process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", app_path,
             "--server.headless", "true",
             "--server.port", "8501"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        log.info("Dashboard running. PID=%s. Open: %s", self.process.pid, self.url)
        self.model.dashboard_url = self.url
        self.model.dashboard_pid = self.process.pid

    def stop(self):
        if self.process:
            self.process.terminate()
            log.info("AgentInterface: dashboard stopped.")
