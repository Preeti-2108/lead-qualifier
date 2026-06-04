from app.ingestion import run as ingest
from app.orchestrator import run as orchestrate
from app.output_router import run as route
from app import memory_store
import logging
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Setup logging first
logging.basicConfig(
    filename='logs/agent_logs.log',
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(message)s'
)

logger = logging.getLogger('Main')

def main(excel_path: str = "data/sample_leads.xlsx") -> dict:
    """
    Main entry point for the AI Lead Qualification System
    
    Input:  Excel file path
    Output: Qualification results
    """
    logger.info("=" * 60)
    logger.info("AI LEAD QUALIFICATION SYSTEM STARTED")
    logger.info("=" * 60)

    # Step 1 — Ingest leads
    logger.info("Step 1: Starting Lead Ingestion")
    leads = ingest(excel_path)

    if not leads:
        logger.error("No leads found. Exiting.")
        return {"error": "No leads found", "results": {}}

    logger.info(f"Step 1 Complete: {len(leads)} leads ingested")

    # Step 2 — Orchestrate
    logger.info("Step 2: Starting Orchestration")
    results = orchestrate(leads)
    logger.info("Step 2 Complete: All leads processed")

    # Step 3 — Route outputs
    logger.info("Step 3: Starting Output Routing")
    summary = route(results)
    logger.info("Step 3 Complete: Outputs saved")

    # Final summary
    logger.info("=" * 60)
    logger.info("AI LEAD QUALIFICATION SYSTEM COMPLETE")
    logger.info(f"HOT:  {summary['hot_count']}")
    logger.info(f"WARM: {summary['warm_count']}")
    logger.info(f"COLD: {summary['cold_count']}")
    logger.info("=" * 60)

    return {
    "status": "success",
    "summary": summary,
    "results": {
        "hot": len(results['hot']),
        "warm": len(results['warm']),
        "cold": len(results['cold'])
    },
    "leads": {
        "hot": results['hot'],
        "warm": results['warm'],
        "cold": results['cold']
    },
    "shared_memory": memory_store.get_stats()
}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        import uvicorn
        uvicorn.run("app.api:app", host="0.0.0.0", port=8000, reload=False)
    else:
        result = main()
        print(json.dumps(result, indent=2))