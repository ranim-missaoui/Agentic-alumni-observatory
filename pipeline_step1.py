"""
pipeline_step1.py – Week 2 Pipeline Runner

Steps:
  1. Load alumni CSV
  2. Run AgentScraper (GitHub enrichment)
  3. Run AgentDataValidator (validation + normalisation)
  4. Persist valid records to SQLite
  5. Print summary report
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in [_HERE, os.path.join(_HERE, "agents"), os.path.join(_HERE, "db")]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from agent_scraper import ScraperModel, load_alumni_csv
from agent_data_validator import ValidatorModel
from db_persist import persist_alumni

DATA_DIR = os.path.join(_HERE, "data")
CSV_PATH = os.path.join(DATA_DIR, "alumni_sample.csv")


def run():
    print("=" * 55)
    print(" HIDE – Intelligent Alumni Observatory | Step 1")
    print("=" * 55)

    os.makedirs(DATA_DIR, exist_ok=True)

    # ── Step 1: Load CSV ──────────────────────────────────────
    rows = load_alumni_csv(CSV_PATH)
    print(f"\n[1] Loaded {len(rows)} alumni from CSV")

    # ── Step 2: Enrich ────────────────────────────────────────
    print("\n[2] Running AgentScraper (CSV enrichment)...")
    scraper_model = ScraperModel(rows)
    raw_data = scraper_model.run()

    raw_path = os.path.join(DATA_DIR, "scraped_alumni_raw.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(raw_data, f, indent=2, ensure_ascii=False)
    print(f"    Raw data saved → {raw_path}")

    # ── Step 3: Validate ──────────────────────────────────────
    print("\n[3] Running AgentDataValidator...")
    validator_model = ValidatorModel(raw_data)
    summary = validator_model.run()

    valid_path = os.path.join(DATA_DIR, "validated_alumni.json")
    invalid_path = os.path.join(DATA_DIR, "invalid_alumni.json")

    with open(valid_path, "w", encoding="utf-8") as f:
        json.dump([r["record"] for r in validator_model.valid_alumni], f, indent=2)
    with open(invalid_path, "w", encoding="utf-8") as f:
        json.dump(validator_model.invalid_alumni, f, indent=2)

    print(f"    Valid   → {valid_path}")
    print(f"    Invalid → {invalid_path}")

    # ── Step 4: Persist ───────────────────────────────────────
    print("\n[4] Persisting to SQLite...")
    valid_records = [r["record"] for r in validator_model.valid_alumni]
    n = persist_alumni(valid_records)

    # ── Step 5: Summary ───────────────────────────────────────
    print("\n" + "=" * 55)
    print(" SUMMARY")
    print("=" * 55)
    print(f"  Alumni loaded from CSV : {len(rows)}")
    print(f"  Records scraped        : {len(raw_data)}")
    print(f"  Valid records          : {summary['valid']}")
    print(f"  Invalid records        : {summary['invalid']}")
    print(f"  Duplicates detected    : {summary['duplicates']}")
    print(f"  Persisted to DB        : {n}")
    print("=" * 55)
    print("\n✓ Step 1 complete.")


if __name__ == "__main__":
    run()
