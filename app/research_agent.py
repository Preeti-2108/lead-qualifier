import logging
import json
from ddgs import DDGS
from app.compass_client import call_llm

logger = logging.getLogger('ResearchAgent')

def run(lead: dict, retry: bool = False) -> dict:
    """
    Research Agent — Finds intelligence on each lead
    """
    logger.info(f"=== Research Agent Started for {lead['name']} ===")
    
    if retry:
        logger.info(f"[ResearchAgent] Retry mode — searching with broader terms")
    
    name = lead['name']
    company = lead['company']
    product = lead['product_interest']

    if retry:
        queries = [
            f"{company} cybersecurity",
            f"{company} data breach security incident",
            f"{company} CEO CTO CISO leadership"
        ]
    else:
        queries = [
            f"{name} {company} LinkedIn",
            f"{company} cybersecurity news 2026",
            f"{company} security breach incident 2026",
            f"{company} hiring security jobs"
        ]

    search_results = []
    with DDGS() as ddgs:
        for query in queries:
            try:
                logger.info(f"[ResearchAgent] Searching: {query}")
                results = list(ddgs.text(query, max_results=3))
                search_results.extend(results)
                logger.info(f"[ResearchAgent] Found {len(results)} results for: {query}")
            except Exception as e:
                logger.error(f"[ResearchAgent] Search failed for '{query}': {e}")

    search_text = ""
    for r in search_results:
        search_text += f"Title: {r.get('title', '')}\n"
        search_text += f"Summary: {r.get('body', '')}\n"
        search_text += f"URL: {r.get('href', '')}\n\n"

    logger.info(f"[ResearchAgent] Sending {len(search_results)} results to Compass for analysis")

    prompt = f"""
    You are a cybersecurity sales intelligence analyst.
    
    Analyse this information about a potential lead and extract key intelligence.
    
    LEAD DETAILS:
    Name: {name}
    Company: {company}
    Product Interest: {product}
    
    WEB SEARCH RESULTS:
    {search_text}
    
    Extract and respond ONLY in this exact JSON format:
    {{
        "name": "{name}",
        "company": "{company}",
        "title": "<job title if found, else Unknown>",
        "is_decision_maker": <true or false>,
        "decision_maker_reason": "<why you think they are or are not a decision maker>",
        "company_size": "<Small/Medium/Large/Enterprise>",
        "cybersecurity_pain_points": ["<pain point 1>", "<pain point 2>"],
        "buying_signals": ["<signal 1>", "<signal 2>"],
        "recent_incidents": "<any recent breach or security incident>",
        "urgency_level": "<High/Medium/Low>",
        "confidence_score": <number 0-100>,
        "research_summary": "<2-3 sentence summary of findings>"
    }}
    """

    try:
        response = call_llm(
            messages=[{"role": "user", "content": prompt}],
            use_reasoning=False,
            agent_name="ResearchAgent"
        )

        clean = response.strip().replace("```json", "").replace("```", "")
        research = json.loads(clean)

        # Gap 2 fix — cast confidence_score to int to prevent TypeError in quality review
        research['confidence_score'] = int(research.get('confidence_score', 0))
        
        logger.info(f"[ResearchAgent] Analysis complete for {name}")
        logger.info(f"[ResearchAgent] Decision maker: {research.get('is_decision_maker')}")
        logger.info(f"[ResearchAgent] Confidence: {research.get('confidence_score')}/100")
        logger.info(f"[ResearchAgent] Urgency: {research.get('urgency_level')}")
        logger.info(f"[ResearchAgent] Buying signals: {research.get('buying_signals')}")
        
        return research

    except Exception as e:
        logger.error(f"[ResearchAgent] Analysis failed: {e}")
        return {
            "name": name,
            "company": company,
            "title": "Unknown",
            "is_decision_maker": False,
            "decision_maker_reason": "Research failed",
            "company_size": "Unknown",
            "cybersecurity_pain_points": [],
            "buying_signals": [],
            "recent_incidents": "None found",
            "urgency_level": "Low",
            "confidence_score": 0,
            "research_summary": "Research failed — insufficient data"
        }