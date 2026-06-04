"""
Competitor Intelligence Agent
Researches what cybersecurity tools the company currently uses
and generates competitive positioning strategy
"""

import logging
import json
from ddgs import DDGS
from app.compass_client import call_llm

logger = logging.getLogger('CompetitorAgent')


def run(lead: dict, research: dict) -> dict:
    """
    Competitor Intelligence Agent
    Input:  lead + research data
    Output: competitor tools + positioning strategy
    """
    logger.info(f"=== Competitor Intelligence Agent Started for {lead['name']} ===")

    company = lead['company']
    product_interest = lead.get('product_interest', '')
    pain_points = research.get('cybersecurity_pain_points', [])

    # Search for current tools
    queries = [
        f"{company} cybersecurity tools vendors stack",
        f"{company} security software CrowdStrike Palo Alto Microsoft Defender",
        f"{company} SIEM endpoint security platform"
    ]

    search_results = []
    with DDGS() as ddgs:
        for query in queries:
            try:
                logger.info(f"[CompetitorAgent] Searching: {query}")
                results = list(ddgs.text(query, max_results=3))
                search_results.extend(results)
                logger.info(f"[CompetitorAgent] Found {len(results)} results")
            except Exception as e:
                logger.error(f"[CompetitorAgent] Search failed: {e}")

    search_text = ""
    for r in search_results:
        search_text += f"Title: {r.get('title', '')}\n"
        search_text += f"Summary: {r.get('body', '')}\n\n"

    logger.info(f"[CompetitorAgent] Sending {len(search_results)} results to Compass for analysis")

    prompt = f"""
    You are a cybersecurity competitive intelligence analyst.
    
    Analyze what security tools {company} currently uses and provide 
    competitive positioning strategy for our sales team.
    
    COMPANY: {company}
    INTERESTED IN: {product_interest}
    KNOWN PAIN POINTS: {pain_points}
    
    WEB SEARCH RESULTS:
    {search_text}
    
    Provide competitive intelligence and respond ONLY in this exact JSON format:
    {{
        "company": "{company}",
        "current_tools": ["<tool 1>", "<tool 2>", "<tool 3>"],
        "primary_vendor": "<main cybersecurity vendor if identified>",
        "identified_gaps": ["<gap 1>", "<gap 2>"],
        "displacement_risk": "<High/Medium/Low — how hard to displace current vendor>",
        "positioning_strategy": "<1-2 sentences on how to position our solution>",
        "competitive_advantage": ["<advantage 1 over current tools>", "<advantage 2>"],
        "approach": "<Replace / Complement / Expand — recommended sales approach>",
        "key_message": "<one killer message to use in the sales call>",
        "confidence": <0-100>
    }}
    """

    try:
        response = call_llm(
            messages=[{"role": "user", "content": prompt}],
            use_reasoning=False,
            agent_name="CompetitorAgent"
        )

        clean = response.strip().replace("```json", "").replace("```", "")
        result = json.loads(clean)

        logger.info(f"[CompetitorAgent] Analysis complete for {company}")
        logger.info(f"[CompetitorAgent] Current tools: {result.get('current_tools')}")
        logger.info(f"[CompetitorAgent] Primary vendor: {result.get('primary_vendor')}")
        logger.info(f"[CompetitorAgent] Displacement risk: {result.get('displacement_risk')}")
        logger.info(f"[CompetitorAgent] Approach: {result.get('approach')}")
        logger.info(f"=== Competitor Intelligence Agent Complete for {company} ===")

        return result

    except Exception as e:
        logger.error(f"[CompetitorAgent] Analysis failed: {e}")
        return {
            "company": company,
            "current_tools": ["Unknown"],
            "primary_vendor": "Unknown",
            "identified_gaps": [],
            "displacement_risk": "Unknown",
            "positioning_strategy": "Unable to determine competitor landscape",
            "competitive_advantage": [],
            "approach": "Complement",
            "key_message": "Our platform addresses your specific security gaps",
            "confidence": 0
        }