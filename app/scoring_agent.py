import logging
import json
from app.compass_client import call_llm

logger = logging.getLogger('ScoringAgent')

def run(lead: dict, research: dict, conversation: dict, competitor: dict = {}) -> dict:
    """
    Scoring Agent — Makes final HOT/WARM/COLD decision
    """
    logger.info(f"=== Scoring Agent Started for {lead['name']} ===")

    name = lead['name']
    company = lead['company']
    designation = lead.get('designation', 'Unknown')
    budget_val = lead.get('budget', 'Unknown')
    timeline_val = lead.get('timeline', 'Unknown')
    key_answers = conversation.get('key_answers', {})
    memory_context = lead.get('memory_context', '')
    if memory_context and "No previous leads" not in memory_context:
        logger.info(f"[ScoringAgent] 🧠 Using shared memory from previous leads to calibrate scoring")
        logger.info(f"[ScoringAgent] Memory context: {memory_context[:200]}...")
    else:
        logger.info(f"[ScoringAgent] 🧠 No previous memory — scoring from scratch")

    prompt = f"""
    You are a senior cybersecurity sales qualification expert.
    
    Based on all information below, make a final qualification 
    decision for this lead.
    
    SHARED MEMORY FROM PREVIOUS LEADS:
    {memory_context}
    
    LEAD PROFILE:
    Name: {name}
    Company: {company}
    Designation: {designation}
    
    RESEARCH FINDINGS:
    Is Decision Maker: {research.get('is_decision_maker')}
    Decision Maker Reason: {research.get('decision_maker_reason')}
    Company Size: {research.get('company_size')}
    Urgency Level: {research.get('urgency_level')}
    Buying Signals: {research.get('buying_signals')}
    Recent Incidents: {research.get('recent_incidents')}
    Research Summary: {research.get('research_summary')}
    
    CONVERSATION ANSWERS:
    Actively Looking: {key_answers.get('actively_looking')}
    Budget Confirmed: {key_answers.get('budget_confirmed')}
    Budget Amount: {key_answers.get('budget_amount')}
    Timeline Confirmed: {key_answers.get('timeline_confirmed')}
    Timeline Details: {key_answers.get('timeline_details')}
    Decision Maker Confirmed: {key_answers.get('is_decision_maker')}
    Pain Points: {key_answers.get('current_pain_points')}

    COMPETITOR INTELLIGENCE:
    Current Tools: {competitor.get('current_tools', 'Unknown')}
    Primary Vendor: {competitor.get('primary_vendor', 'Unknown')}
    Displacement Risk: {competitor.get('displacement_risk', 'Unknown')}
    Approach: {competitor.get('approach', 'Unknown')}
    Confidence: {competitor.get('confidence', 0)}/100
    
    SCORING POINTS — CALCULATE FIRST:
    - Designation is Chief/CISO/CTO/CEO/CFO/CPO: 30 points
    - Designation is Head/Director/Manager/Lead: 20 points
    - Budget confirmed above $1M: 25 points
    - Budget approved but amount unclear: 15 points
    - Timeline within 3 months: 20 points
    - Actively looking: 15 points
    - Recent security incidents: 10 points

    CATEGORY RULES — APPLY AFTER SCORING:
    
    HOT — ALL must be true:
    - Score is 80 or above
    - Designation is Chief/CISO/CTO/CEO/CFO/CPO level
    - Budget confirmed above $1,000,000
    - Timeline within 3 months
    
    WARM — ALL must be true:
    - Score is between 50 and 79
    - Has decision making role (Head/Director/Manager/Lead)
    - Budget exists but exact amount unclear or under review
    - Timeline within 3 months
    - Actively looking
    
    COLD — assign if:
    - Score below 50
    - OR no decision making authority
    - OR no timeline
    - OR not actively looking

    CONCRETE EXAMPLES TO FOLLOW:
    Example 1: CISO + $2M budget + 1 month + actively looking = HOT (100 points)
    Example 2: Head of Security + budget unclear + 2-3 months + actively looking = WARM (70 points)
    Example 3: Junior Developer + $5000 + no timeline = COLD (15 points)

    IMPORTANT OVERRIDE RULE:
    - For decision maker status ALWAYS use the Designation field from LEAD PROFILE
    - NEVER use research findings for decision maker — research may find wrong person
    - NEVER use conversation answer for decision maker — people deflect in calls
    - CISO/Chief/Head = decision maker regardless of what research or conversation says
    - Only use conversation for budget and timeline confirmation
    - If LEAD PROFILE designation says "Head of Information Security" → IS a decision maker → WARM if budget unclear
    - If LEAD PROFILE designation says "Chief" → IS a decision maker → HOT if budget above $1M
    - Research finding wrong LinkedIn profile does NOT change the designation scoring
    - The Excel designation is ground truth — always trust it over research
    
    FOR THIS SPECIFIC LEAD:
    Designation is: "{designation}" — apply the correct points from the scoring table above.
    Budget is: "{budget_val}" — determine if this confirms above $1M, is unclear, or is below $1M.
    Timeline is: "{timeline_val}" — determine if this is within 3 months or not.
    Apply the OVERRIDE RULE: trust the designation field only — not research or conversation — for decision maker status.
    
    Respond ONLY in this exact JSON format:
    {{
        "score": <0-100>,
        "category": "<HOT or WARM or COLD>",
        "designation_level": "<Chief/Manager/Junior>",
        "budget_status": "<Confirmed above $1M / Confirmed below $1M / Unclear>",
        "timeline_status": "<Within 3 months / Beyond 3 months / No timeline>",
        "decision_maker_status": "<Confirmed / Unconfirmed>",
        "reasons": [
            "<reason 1>",
            "<reason 2>",
            "<reason 3>"
        ],
        "talking_points": [
            "<talking point 1>",
            "<talking point 2>",
            "<talking point 3>"
        ],
        "recommended_action": "<specific next action>",
        "urgency_note": "<urgent info for sales team>"
    }}
    """

    try:
        logger.info(f"[ScoringAgent] Sending all data to Compass for final scoring")

        response = call_llm(
            messages=[{"role": "user", "content": prompt}],
            use_reasoning=True,
            agent_name="ScoringAgent"
        )

        clean = response.strip().replace("```json", "").replace("```", "")
        score = json.loads(clean)

        logger.info(f"[ScoringAgent] {'='*50}")
        logger.info(f"[ScoringAgent] FINAL DECISION FOR {name}")
        logger.info(f"[ScoringAgent] Score: {score.get('score')}/100")
        logger.info(f"[ScoringAgent] Category: {score.get('category')}")
        logger.info(f"[ScoringAgent] Designation: {score.get('designation_level')}")
        logger.info(f"[ScoringAgent] Budget: {score.get('budget_status')}")
        logger.info(f"[ScoringAgent] Timeline: {score.get('timeline_status')}")
        logger.info(f"[ScoringAgent] Decision Maker: {score.get('decision_maker_status')}")
        logger.info(f"[ScoringAgent] Reasons: {score.get('reasons')}")
        logger.info(f"[ScoringAgent] Action: {score.get('recommended_action')}")
        logger.info(f"[ScoringAgent] {'='*50}")
        logger.info(f"=== Scoring Agent Complete for {name} ===")

        return score

    except Exception as e:
        logger.error(f"[ScoringAgent] Scoring failed: {e}")
        return {
            "score": 0,
            "category": "COLD",
            "designation_level": "Unknown",
            "budget_status": "Unknown",
            "timeline_status": "Unknown",
            "decision_maker_status": "Unconfirmed",
            "reasons": ["Scoring failed due to technical error"],
            "talking_points": [],
            "recommended_action": "Manual review required",
            "urgency_note": "System error — please review manually"
        }
