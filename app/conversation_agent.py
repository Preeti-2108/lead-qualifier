import logging
import json
from app.compass_client import call_llm

logger = logging.getLogger('ConversationAgent')

def run(lead: dict, research: dict, retry: bool = False, competitor: dict = {}) -> dict:
    """
    Predictive Conversation Simulation Agent

    Generates tailored qualification questions based on research intelligence,
    then predicts customer responses based on the lead's known profile.

    NOTE: This is a predictive simulation — responses are AI-predicted based on
    the lead's designation, budget, company profile and research findings.
    In production this node would process real call transcripts from a CRM
    or voice agent. The simulation predicts what a customer of this profile
    would likely say, enabling scoring without a real call having taken place.
    """
    logger.info(f"=== Predictive Conversation Simulation Started for {lead['name']} ===")

    if retry:
        logger.info(f"[ConversationAgent] Retry mode — asking deeper probing questions")

    name = lead['name']
    company = lead['company']
    product = lead['product_interest']
    is_decision_maker = research.get('is_decision_maker', False)
    urgency = research.get('urgency_level', 'Low')
    pain_points = research.get('cybersecurity_pain_points', [])
    recent_incidents = research.get('recent_incidents', 'None')
    designation = lead.get('designation', 'Unknown')
    budget = lead.get('budget', 'Unknown')
    timeline = lead.get('timeline', 'Unknown')

    # Retry mode uses a different, harder-probing question strategy
    if retry:
        question_style = """RETRY MODE — previous conversation was rejected for low quality.
    Ask DEEPER, more specific probing questions:
    - Push harder on exact budget figures — do not accept vague answers
    - Demand specific implementation dates, not ranges
    - Ask directly who signs the purchase order by name/role
    - Ask what happens if they don't solve this problem in 90 days
    - Ask which competitor they are currently evaluating
    - Be more direct and assertive in tone"""
    else:
        question_style = """- If decision maker is False, ask who owns cybersecurity budget
    - If recent incidents found, ask about urgency and current gaps
    - If budget is unclear, probe for budget range
    - If timeline is vague, ask for specific implementation date
    - Always ask about current cybersecurity solutions they use
    - Make questions specific to their company and situation
    - Sound natural and human
    - Start with warm greeting using their name"""

    # Build competitor context if available
    primary_vendor = competitor.get('primary_vendor', 'Unknown')
    current_tools  = competitor.get('current_tools', [])
    displacement_risk = competitor.get('displacement_risk', 'Unknown')
    competitor_context = (
        f"Primary Vendor: {primary_vendor} | "
        f"Current Tools: {', '.join(current_tools) if current_tools else 'Unknown'} | "
        f"Displacement Risk: {displacement_risk}"
    ) if primary_vendor != 'Unknown' else "No competitor data available"

    # Single combined LLM call — generates questions AND predicts responses together
    # Halves conversation agent LLM calls from 2 to 1 for better performance
    combined_prompt = f"""
    You are an expert cybersecurity sales qualification specialist.
    Complete TWO tasks in one response for this lead.

    LEAD DETAILS:
    Name: {name}
    Company: {company}
    Designation: {designation}
    Product Interest: {product}
    Budget: {budget}
    Timeline: {timeline}

    RESEARCH FINDINGS:
    Is Decision Maker: {is_decision_maker}
    Urgency Level: {urgency}
    Pain Points: {pain_points}
    Recent Security Incidents: {recent_incidents}

    COMPETITOR CONTEXT:
    {competitor_context}

    TASK 1 — Generate 5 tailored qualification questions:
    {question_style}
    - If competitor tools are known, ask about satisfaction with {primary_vendor}

    TASK 2 — Predict customer responses:
    Based on the lead profile above, predict how this specific customer would
    respond to each question. This is a PREDICTIVE SIMULATION based on their
    known designation, budget authority, urgency and company profile.

    PREDICTION RULES:
    - If budget above $1M respond positively and confirm exact amount
    - If budget below $1M or unclear — say "under board review" or "not yet confirmed"
    - Head/Director level never confirm exact budget in first call
    - If not decision maker mention needing approval
    - If recent incidents found show urgency
    - Mix positive and hesitant responses naturally

    Respond ONLY in this exact JSON format:
    {{
        "greeting": "<warm opening greeting to {name}>",
        "focus_area": "<what aspect you are focusing on and why>",
        "transcript": [
            {{"speaker": "Agent", "text": "<greeting>"}},
            {{"speaker": "Agent", "text": "<question 1>"}},
            {{"speaker": "{name}", "text": "<predicted response 1>"}},
            {{"speaker": "Agent", "text": "<question 2>"}},
            {{"speaker": "{name}", "text": "<predicted response 2>"}},
            {{"speaker": "Agent", "text": "<question 3>"}},
            {{"speaker": "{name}", "text": "<predicted response 3>"}},
            {{"speaker": "Agent", "text": "<question 4>"}},
            {{"speaker": "{name}", "text": "<predicted response 4>"}},
            {{"speaker": "Agent", "text": "<question 5>"}},
            {{"speaker": "{name}", "text": "<predicted response 5>"}}
        ],
        "key_answers": {{
            "actively_looking": <true or false>,
            "budget_confirmed": <true or false>,
            "budget_amount": "<amount or unclear>",
            "timeline_confirmed": <true or false>,
            "timeline_details": "<timeline mentioned>",
            "is_decision_maker": <true or false>,
            "decision_maker_details": "<who decides>",
            "current_pain_points": ["<pain point 1>", "<pain point 2>"],
            "simulated": true
        }}
    }}
    """

    logger.info(f"[ConversationAgent] Running combined question+simulation in single LLM call")

    try:
        response = call_llm(
            messages=[{"role": "user", "content": combined_prompt}],
            use_reasoning=False,
            agent_name="ConversationAgent"
        )

        clean = response.strip().replace("```json", "").replace("```", "")
        conversation = json.loads(clean)
        conversation['lead_name'] = name
        conversation['company'] = company
        conversation['questions_focus'] = conversation.get('focus_area', 'General qualification')
        conversation['simulation_type'] = 'predictive'

        key = conversation.get('key_answers', {})
        logger.info(f"[ConversationAgent] Actively looking: {key.get('actively_looking')}")
        logger.info(f"[ConversationAgent] Budget confirmed: {key.get('budget_confirmed')}")
        logger.info(f"[ConversationAgent] Budget amount: {key.get('budget_amount')}")
        logger.info(f"[ConversationAgent] Timeline confirmed: {key.get('timeline_confirmed')}")
        logger.info(f"[ConversationAgent] Decision maker: {key.get('is_decision_maker')}")
        logger.info(f"=== Predictive Conversation Simulation Complete for {name} ===")

        return conversation

    except Exception as e:
        logger.error(f"[ConversationAgent] Combined simulation failed: {e}")
        return {
            "transcript": [],
            "key_answers": {
                "actively_looking": False,
                "budget_confirmed": False,
                "budget_amount": "Unknown",
                "timeline_confirmed": False,
                "timeline_details": "Unknown",
                "is_decision_maker": False,
                "decision_maker_details": "Unknown",
                "current_pain_points": [],
                "simulated": True
            },
            "lead_name": name,
            "company": company,
            "questions_focus": "General qualification",
            "simulation_type": "predictive"
        }
