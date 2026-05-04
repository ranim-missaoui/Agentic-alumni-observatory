import os
import re

files_to_fix = [
    "agents/agent_scraper.py",
    "agents/agent_coordinator.py",
    "agents/agent_data_validator.py",
    "pipeline_step1.py",
]

for filepath in files_to_fix:
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace open(..., "w") with open(..., "w", encoding="utf-8")
    fixed = re.sub(
        r'open\(([^)]+),\s*"w"\)',
        r'open(\1, "w", encoding="utf-8")',
        content
    )
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(fixed)
    
    print(f"Fixed: {filepath}")

print("Done!")