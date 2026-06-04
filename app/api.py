import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    filename='logs/agent_logs.log',
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(message)s'
)

logger = logging.getLogger('API')

from run import main

app = FastAPI(
    title="AI Lead Qualification System",
    description="Multi-agent cybersecurity lead qualification system",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class RunRequest(BaseModel):
    excel_path: Optional[str] = "data/sample_leads.xlsx"
    mode: Optional[str] = "sample"

@app.get("/")
def root():
    return {
        "system": "AI Lead Qualification System",
        "version": "1.0.0",
        "status": "running"
    }

@app.post("/run")
def run_pipeline(request: RunRequest):
    """
    Main endpoint judges call to evaluate the system
    """
    logger.info(f"[API] POST /run called with mode={request.mode}")

    try:
        result = main(excel_path=request.excel_path)
        logger.info(f"[API] Pipeline complete: {result['results']}")
        return result

    except Exception as e:
        logger.error(f"[API] Pipeline failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "summary": {},
            "results": {}
        }