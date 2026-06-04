import os
import json
import logging
from datetime import datetime
from app.compass_client import call_llm

logger = logging.getLogger('OutputRouter')

def run(results: dict) -> dict:
    """
    Output Router — Saves results and generates emails
    
    results — hot/warm/cold leads from Orchestrator
    
    Returns summary of what was saved
    """
    logger.info("=== Output Router Started ===")
    
    # Use output_examples folder as per rules
    os.makedirs('output_examples', exist_ok=True)
    os.makedirs('output_examples/emails', exist_ok=True)
    
    # Separate technical errors from genuine cold leads in summary
    error_leads = [l for l in results['cold'] if l.get('error_reason') == 'technical_error']
    genuine_cold = [l for l in results['cold'] if l.get('error_reason') != 'technical_error']

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    summary = {
        "timestamp": timestamp,
        "hot_count": len(results['hot']),
        "warm_count": len(results['warm']),
        "cold_count": len(genuine_cold),
        "error_count": len(error_leads),
        "emails_generated": [],
        "files_saved": []
    }

    # Save hot leads
    hot_path = f'output_examples/hot_leads_{timestamp}.json'
    with open(hot_path, 'w') as f:
        json.dump(results['hot'], f, indent=2)
    summary['files_saved'].append(hot_path)
    logger.info(f"[OutputRouter] Saved {len(results['hot'])} HOT leads to {hot_path}")

    # Save warm leads
    warm_path = f'output_examples/warm_leads_{timestamp}.json'
    with open(warm_path, 'w') as f:
        json.dump(results['warm'], f, indent=2)
    summary['files_saved'].append(warm_path)
    logger.info(f"[OutputRouter] Saved {len(results['warm'])} WARM leads to {warm_path}")

    # Save cold leads
    cold_path = f'output_examples/cold_leads_{timestamp}.json'
    with open(cold_path, 'w') as f:
        json.dump(results['cold'], f, indent=2)
    summary['files_saved'].append(cold_path)
    logger.info(f"[OutputRouter] Saved {len(results['cold'])} COLD leads to {cold_path}")

    
    # Generate AI-personalised email for each HOT lead
    for lead in results['hot']:
        score = lead.get('score', {})
        research = lead.get('research', {})
        competitor = lead.get('competitor_intelligence', {})
        conversation = lead.get('conversation', {})

        name = lead.get('name', '')
        company = lead.get('company', '')
        designation = lead.get('designation', '')
        email = lead.get('email', '')
        phone = lead.get('phone', '')
        budget = lead.get('budget', '')
        timeline = lead.get('timeline', '')

        # Build AI prompt using all available intelligence
        email_prompt = f"""
        You are a senior cybersecurity sales executive writing a personalised outreach email.

        Write a compelling internal sales alert email to the sales team about this HOT lead.
        The email must be specific, actionable, and use ALL the intelligence below.

        LEAD DETAILS:
        Name: {name} | Company: {company} | Designation: {designation}
        Email: {email} | Phone: {phone}
        Budget: {budget} | Timeline: {timeline}
        Qualification Score: {score.get('score')}/100

        RESEARCH INTELLIGENCE:
        Company Size: {research.get('company_size')}
        Urgency Level: {research.get('urgency_level')}
        Recent Incidents: {research.get('recent_incidents')}
        Buying Signals: {', '.join(research.get('buying_signals', []))}
        Pain Points: {', '.join(research.get('cybersecurity_pain_points', []))}
        Research Summary: {research.get('research_summary')}

        COMPETITOR INTELLIGENCE:
        Current Tools: {', '.join(competitor.get('current_tools', []))}
        Primary Vendor: {competitor.get('primary_vendor')}
        Displacement Risk: {competitor.get('displacement_risk')}
        Recommended Approach: {competitor.get('approach')}
        Key Message: {competitor.get('key_message')}
        Our Competitive Advantages: {', '.join(competitor.get('competitive_advantage', []))}

        SCORING SUMMARY:
        Budget Status: {score.get('budget_status')}
        Timeline Status: {score.get('timeline_status')}
        Decision Maker: {score.get('decision_maker_status')}
        Reasons HOT: {', '.join(score.get('reasons', []))}
        Recommended Action: {score.get('recommended_action')}
        Urgency Note: {score.get('urgency_note')}

        CONVERSATION HIGHLIGHTS:
        Pain Points from call: {', '.join(conversation.get('key_answers', {}).get('current_pain_points', []))}
        Budget confirmed: {conversation.get('key_answers', {}).get('budget_confirmed')}
        Timeline details: {conversation.get('key_answers', {}).get('timeline_details')}

        FORMAT THE EMAIL EXACTLY LIKE THIS:
        TO: sales-team@yourcompany.com
        FROM: ai-qualifier@yourcompany.com
        SUBJECT: HOT LEAD — [Score]/100 — [Name] at [Company]

        [Write a compelling 4-6 paragraph email that:
        1. Opens with why this lead is urgent and hot RIGHT NOW (use real data)
        2. Summarises the competitive context — what they use now and how we win
        3. Lists specific talking points tailored to their pain points and incidents
        4. Gives a clear recommended action with timeline
        5. Closes with urgency note]

        Do NOT add any extra headers or JSON. Just the email text.
        """

        try:
            logger.info(f"[OutputRouter] Generating AI email for {name} at {company}")
            email_content = call_llm(
                messages=[{"role": "user", "content": email_prompt}],
                use_reasoning=False,
                agent_name="OutputRouter"
            )
        except Exception as e:
            logger.error(f"[OutputRouter] AI email generation failed for {name}: {e} — falling back to template")
            email_content = _template_email(lead, score, research)

        # Save email to file
        email_filename = f"output_examples/emails/HOT_{company}_{name}.txt".replace(" ", "_")
        with open(email_filename, 'w', encoding='utf-8') as f:
            f.write(email_content)
            f.write(f"\n\n━" * 40)
            f.write(f"\nAI-generated by Lead Qualification System | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UAE Time")
            if lead.get('low_confidence'):
                f.write(f"\n[!] LOW CONFIDENCE FLAG: {lead.get('low_confidence_reason')}")

        summary['emails_generated'].append(email_filename)
        logger.info(f"[OutputRouter] AI email saved for {name} at {company} → {email_filename}")
    

    # Log WARM lead actions + generate nurture email
    for lead in results['warm']:
        name = lead.get('name', '')
        company = lead.get('company', '')
        low_conf = ' [LOW CONFIDENCE]' if lead.get('low_confidence') else ''
        logger.info(f"[OutputRouter] WARM lead {name} at {company} — generating nurture email{low_conf}")

        score    = lead.get('score', {})
        research = lead.get('research', {})
        pain_points = ', '.join(research.get('cybersecurity_pain_points', []))
        buying_signals = ', '.join(research.get('buying_signals', []))
        timeline = lead.get('timeline', 'Unknown')
        budget   = lead.get('budget', 'Unknown')

        warm_prompt = f"""
        You are a senior cybersecurity sales executive writing a warm nurture email.

        Write a short, friendly follow-up email to keep this WARM lead engaged.
        Do NOT pressure them. The goal is to add value and stay top of mind.

        LEAD:
        Name: {name} | Company: {company}
        Designation: {lead.get('designation', '')}
        Email: {lead.get('email', '')} | Budget: {budget} | Timeline: {timeline}
        Score: {score.get('score')}/100 — WARM

        CONTEXT:
        Pain Points: {pain_points}
        Buying Signals: {buying_signals}
        Recommended Action: {score.get('recommended_action', '')}

        FORMAT:
        TO: {name} <{lead.get('email', '')}>
        FROM: sales@yourcompany.com
        SUBJECT: [Write a relevant, non-salesy subject line]

        [Write a 2-3 paragraph nurture email that:
        1. Acknowledges their situation without being pushy
        2. Offers one specific piece of value (case study, insight, resource) relevant to their pain points
        3. Ends with a soft CTA — a question or low-commitment next step]

        Do NOT add any extra headers or JSON. Just the email text.
        """

        try:
            warm_email_content = call_llm(
                messages=[{"role": "user", "content": warm_prompt}],
                use_reasoning=False,
                agent_name="OutputRouter"
            )
        except Exception as e:
            logger.error(f"[OutputRouter] WARM email generation failed for {name}: {e}")
            warm_email_content = (
                f"TO: {name} <{lead.get('email', '')}>\n"
                f"FROM: sales@yourcompany.com\n"
                f"SUBJECT: Following up on your cybersecurity needs\n\n"
                f"Hi {name},\n\nThank you for your interest. "
                f"We would love to share some resources relevant to your security priorities.\n\n"
                f"Would a brief call next week work for you?\n\nBest regards"
            )

        warm_filename = f"output_examples/emails/WARM_{company}_{name}_{timestamp}.txt".replace(" ", "_")
        with open(warm_filename, 'w', encoding='utf-8') as f:
            f.write(warm_email_content)
            f.write("\n\n" + "━" * 40)
            f.write(f"\nAI-generated nurture email | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UAE Time")
            if lead.get('low_confidence'):
                f.write(f"\n[!] LOW CONFIDENCE FLAG: {lead.get('low_confidence_reason')}")

        summary['emails_generated'].append(warm_filename)
        logger.info(f"[OutputRouter] WARM nurture email saved → {warm_filename}")

    # Log genuine COLD lead actions
    for lead in genuine_cold:
        name = lead.get('name', '')
        company = lead.get('company', '')
        logger.info(f"[OutputRouter] COLD lead {name} at {company} — stays in CRM for nurturing")

    # Log technical error leads separately so they're visible
    for lead in error_leads:
        name = lead.get('name', '')
        company = lead.get('company', '')
        logger.error(f"[OutputRouter] TECHNICAL ERROR for {name} at {company}: {lead.get('error')} — MANUAL REVIEW REQUIRED")

    logger.info(f"=== Output Router Complete ===")
    logger.info(f"Files saved: {len(summary['files_saved'])}")
    logger.info(f"Emails generated: {len(summary['emails_generated'])}")

    return summary


def _template_email(lead: dict, score: dict, research: dict) -> str:
    """Fallback template email if AI generation fails."""
    name = lead.get('name', '')
    company = lead.get('company', '')
    designation = lead.get('designation', '')
    return (
        f"TO: sales-team@yourcompany.com\n"
        f"FROM: ai-qualifier@yourcompany.com\n"
        f"SUBJECT: HOT LEAD — {score.get('score')}/100 — {name} at {company}\n\n"
        f"QUALIFICATION SCORE: {score.get('score')}/100 — HOT LEAD\n\n"
        f"Name: {name} | Company: {company} | Designation: {designation}\n"
        f"Email: {lead.get('email')} | Phone: {lead.get('phone')}\n\n"
        f"Budget Status: {score.get('budget_status')}\n"
        f"Timeline Status: {score.get('timeline_status')}\n"
        f"Decision Maker: {score.get('decision_maker_status')}\n\n"
        f"WHY HOT:\n" + '\n'.join(f'  • {r}' for r in score.get('reasons', [])) + "\n\n"
        f"RECOMMENDED ACTION: {score.get('recommended_action')}\n"
        f"URGENCY: {score.get('urgency_note')}\n"
    )
