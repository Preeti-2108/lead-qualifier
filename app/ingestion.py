import pandas as pd
import logging
import os
import re
import json
from datetime import datetime

logging.basicConfig(
    filename='logs/agent_logs.log',
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(message)s'
)
logger = logging.getLogger('Agent1-Ingestion')

def run(excel_path: str = "data/sample_leads.xlsx") -> list:
    logger.info("=== Agent 1 Started: Lead Ingestion ===")

    if not os.path.exists(excel_path):
        logger.error(f"Excel file not found: {excel_path}")
        return []

    try:
        df = pd.read_excel(excel_path)
        logger.info(f"Successfully read {len(df)} rows from Excel")
    except Exception as e:
        logger.error(f"Failed to read Excel: {e}")
        return []

    df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]
    logger.info(f"Columns found: {list(df.columns)}")

    before = len(df)
    df = df.drop_duplicates(subset=["email"])
    after = len(df)
    if before != after:
        logger.info(f"Removed {before - after} duplicate leads by email")

    # Gap 11 fix — also deduplicate by name+company to catch same person with two emails
    before = len(df)
    df['_name_company_key'] = df['name'].str.lower().str.strip() + '|' + df['company'].str.lower().str.strip()
    df = df.drop_duplicates(subset=['_name_company_key'])
    df = df.drop(columns=['_name_company_key'])
    after = len(df)
    if before != after:
        logger.info(f"Removed {before - after} duplicate leads by name+company")

    before = len(df)
    df = df.dropna(subset=["name", "email"])
    after = len(df)
    if before != after:
        logger.info(f"Removed {before - after} incomplete leads")

    leads = []
    invalid_email_count = 0
    for _, row in df.iterrows():
        email = str(row.get("email", "")).strip()

        # Gap 12 fix — validate email format before processing
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            logger.warning(f"[Agent1] Skipping row — invalid email format: '{email}'")
            invalid_email_count += 1
            continue

        lead = {
            "name": str(row.get("name", "")).strip(),
            "company": str(row.get("company", "Unknown")).strip(),
            "email": email,
            "phone": str(row.get("phone", "")).strip(),
            "product_interest": str(row.get("product_interest", "")).strip(),
            "source": str(row.get("source", "Unknown")).strip(),
            "designation": str(row.get("designation", "Unknown")).strip(),
            "budget": str(row.get("budget", "Unknown")).strip(),
            "timeline": str(row.get("timeline", "Unknown")).strip(),
            "status": "new",
            "ingested_at": datetime.now().isoformat()
        }
        leads.append(lead)
        logger.info(f"Lead ingested: {lead['name']} from {lead['company']}")

    logger.info(f"=== Agent 1 Complete: {len(leads)} leads ready for Agent 2 ===")
    if invalid_email_count > 0:
        logger.warning(f"[Agent1] {invalid_email_count} leads skipped due to invalid email format")
    return leads

if __name__ == "__main__":
    leads = run()
    print(json.dumps(leads, indent=2))