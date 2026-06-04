import logging
import json
import asyncio
import time
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from app.compass_client import call_llm
from app import research_agent
from app import conversation_agent
from app import scoring_agent
from app import memory_store
from app import competitor_agent

logger = logging.getLogger('Orchestrator')


# ============================================================
# LANGGRAPH STATE — Shared memory between all agents
# ============================================================
class AgentState(TypedDict):
    lead: dict
    research: dict
    competitor: dict
    conversation: dict
    score: dict
    research_approved: bool
    conversation_approved: bool
    competitor_approved: bool          # Gap 3 fix — competitor quality gate
    research_retries: int
    conversation_retries: int
    competitor_retries: int            # Gap 3 fix — competitor retry counter
    competitor_low_confidence: bool    # Gap 3 fix — competitor low confidence flag
    research_low_confidence: bool
    conversation_low_confidence: bool
    memory_context: str
    error: Optional[str]
    error_reason: Optional[str]


# ============================================================
# QUALITY REVIEW — Used by orchestrator nodes
# ============================================================
def review_quality(output: dict, stage: str) -> tuple:
    logger.info(f"[Orchestrator] Reviewing {stage} quality...")
    prompt = f"""
    You are a quality reviewer for a cybersecurity sales qualification system.
    Review this {stage} output and decide if it has enough information to proceed:
    {json.dumps(output, indent=2)}
    Respond ONLY in this exact JSON format:
    {{
        "quality_score": <number 0-100>,
        "approved": <true or false>,
        "missing": [<list of missing information>],
        "reason": "<brief reason>"
    }}
    Approve if quality_score is above 60. Reject if below 60.
    """
    try:
        response = call_llm(
            messages=[{"role": "user", "content": prompt}],
            use_reasoning=True,
            agent_name="Orchestrator"
        )
        clean = response.strip().replace("```json", "").replace("```", "")
        result = json.loads(clean)
        logger.info(f"[Orchestrator] {stage} quality score: {result['quality_score']}/100")
        logger.info(f"[Orchestrator] Approved: {result['approved']}")
        if not result['approved']:
            logger.info(f"[Orchestrator] Missing: {result['missing']}")
            logger.info(f"[Orchestrator] Reason: {result['reason']}")
        return result['approved'], result['quality_score']
    except Exception as e:
        logger.error(f"[Orchestrator] Quality review failed: {e} — failing safe (rejecting)")
        return False, 0  # Gap 13 fix — fail safe, not fail open


# ============================================================
# NODE 1 — Research Node
# ============================================================
def research_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    retries = state.get("research_retries", 0)
    logger.info(f"[Orchestrator] Sending {lead['name']} to Research Agent")
    research = research_agent.run(lead, retry=(retries > 0))
    return {**state, "research": research}

# ============================================================
# NODE 2 — Review Research Node (runs BEFORE competitor)
# ============================================================
def review_research_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    research = state["research"]
    retries = state.get("research_retries", 0)
    logger.info(f"[Orchestrator] Reviewing research quality for {lead['name']}")
    approved, score = review_quality(research, "research")
    if approved:
        logger.info(f"[Orchestrator] Research approved — moving to Conversation Agent")
    else:
        logger.info(f"[Orchestrator] Research quality low — sending back to Research Agent for retry")
    retries_used = retries + (0 if approved else 1)
    low_confidence = not approved and retries_used > 1
    if low_confidence:
        logger.warning(f"[Orchestrator] Research retries exhausted for {lead['name']} — proceeding with LOW CONFIDENCE flag")
    return {
        **state,
        "research_approved": approved,
        "research_retries": retries_used,
        "research_low_confidence": low_confidence
    }


# ============================================================
# NODE 3 — Competitor Intelligence Node (runs AFTER research approved)
# ============================================================
def competitor_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    research = state["research"]
    logger.info(f"[Orchestrator] Sending {lead['name']} to Competitor Intelligence Agent")
    competitor = competitor_agent.run(lead, research)
    return {**state, "competitor": competitor}


# ============================================================
# NODE 3b — Review Competitor Node (Gap 3 fix)
# ============================================================
def review_competitor_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    competitor = state["competitor"]
    retries = state.get("competitor_retries", 0)
    logger.info(f"[Orchestrator] Reviewing competitor quality for {lead['name']}")
    approved, score = review_quality(competitor, "competitor")
    if approved:
        logger.info(f"[Orchestrator] Competitor intelligence approved — moving to Conversation Agent")
    else:
        logger.info(f"[Orchestrator] Competitor quality low — retrying")
    retries_used = retries + (0 if approved else 1)
    low_confidence = not approved and retries_used > 1
    if low_confidence:
        logger.warning(f"[Orchestrator] Competitor retries exhausted for {lead['name']} — proceeding with LOW CONFIDENCE flag")
    return {
        **state,
        "competitor_approved": approved,
        "competitor_retries": retries_used,
        "competitor_low_confidence": low_confidence
    }


# ============================================================
# NODE 4 — Conversation Node
# ============================================================
def conversation_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    research = state["research"]
    competitor = state["competitor"]  # Gap 6 fix — pass competitor to conversation
    retries = state.get("conversation_retries", 0)
    logger.info(f"[Orchestrator] Sending {lead['name']} to Conversation Agent")
    conversation = conversation_agent.run(lead, research, retry=(retries > 0), competitor=competitor)
    return {**state, "conversation": conversation}


# ============================================================
# NODE 5 — Review Conversation Node
# ============================================================
def review_conversation_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    conversation = state["conversation"]
    retries = state.get("conversation_retries", 0)
    logger.info(f"[Orchestrator] Reviewing conversation quality for {lead['name']}")
    approved, score = review_quality(conversation, "conversation")
    if approved:
        logger.info(f"[Orchestrator] Conversation approved — moving to Scoring Agent")
    else:
        logger.info(f"[Orchestrator] Conversation quality low — retrying")
    retries_used = retries + (0 if approved else 1)
    low_confidence = not approved and retries_used > 1
    if low_confidence:
        logger.warning(f"[Orchestrator] Conversation retries exhausted for {lead['name']} — proceeding with LOW CONFIDENCE flag")
    return {
        **state,
        "conversation_approved": approved,
        "conversation_retries": retries_used,
        "conversation_low_confidence": low_confidence
    }


# ============================================================
# NODE 6 — Scoring Node
# ============================================================
def scoring_node(state: AgentState) -> AgentState:
    lead = state["lead"]
    research = state["research"]
    conversation = state["conversation"]
    competitor = state["competitor"]  # Gap 5 fix — pass competitor to scoring
    memory_context = state.get("memory_context", "")
    logger.info(f"[Orchestrator] Sending {lead['name']} to Scoring Agent")

    # Inject shared memory context into scoring
    if memory_context:
        lead_with_memory = {**lead, "memory_context": memory_context}
    else:
        lead_with_memory = lead

    # Attach low-confidence flags so scoring agent and output can see them
    low_conf_research = state.get("research_low_confidence", False)
    low_conf_conversation = state.get("conversation_low_confidence", False)
    if low_conf_research or low_conf_conversation:
        lead_with_memory["low_confidence"] = True
        lead_with_memory["low_confidence_reason"] = (
            f"{'Research ' if low_conf_research else ''}"
            f"{'Conversation ' if low_conf_conversation else ''}quality below threshold after retries"
        ).strip()
        logger.warning(f"[Orchestrator] Scoring {lead['name']} with LOW CONFIDENCE flag set")

    score = scoring_agent.run(lead_with_memory, research, conversation, competitor)

    # Note: memory_store.record_lead is called sequentially in run() after all
    # parallel leads complete — to preserve memory calibration order

    category = score.get("category", "COLD").lower()
    logger.info(f"[Orchestrator] {lead['name']} classified as {category.upper()} with score {score.get('score')}/100")

    return {**state, "score": score}


# ============================================================
# CONDITIONAL EDGES — Routing logic
# ============================================================
def should_retry_competitor(state: AgentState) -> str:
    if not state.get("competitor_approved", True) and state.get("competitor_retries", 0) <= 2:
        return "retry_competitor"
    return "conversation"


def should_retry_research(state: AgentState) -> str:
    # Allow up to 2 retries (retries=0 means first attempt just failed)
    if not state.get("research_approved", True) and state.get("research_retries", 0) <= 2:
        return "retry_research"
    return "competitor"  # Proceed to competitor after research (approved or exhausted)


def should_retry_conversation(state: AgentState) -> str:
    # Allow up to 2 retries
    if not state.get("conversation_approved", True) and state.get("conversation_retries", 0) <= 2:
        return "retry_conversation"
    return "scoring"


# ============================================================
# BUILD LANGGRAPH
# ============================================================
def build_graph():
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("research", research_node)
    graph.add_node("review_research", review_research_node)
    graph.add_node("competitor", competitor_node)
    graph.add_node("review_competitor", review_competitor_node)
    graph.add_node("conversation", conversation_node)
    graph.add_node("review_conversation", review_conversation_node)
    graph.add_node("scoring", scoring_node)

    # PRODUCTION MODE — quality gates active
    # Each agent is reviewed by the orchestrator before proceeding
    # Low quality output triggers retry with different strategy (up to 2 retries)
    graph.set_entry_point("research")
    graph.add_edge("research", "review_research")
    graph.add_conditional_edges("review_research", should_retry_research,
        {"retry_research": "research", "competitor": "competitor"})
    graph.add_edge("competitor", "review_competitor")
    graph.add_conditional_edges("review_competitor", should_retry_competitor,
        {"retry_competitor": "competitor", "conversation": "conversation"})
    graph.add_edge("conversation", "review_conversation")
    graph.add_conditional_edges("review_conversation", should_retry_conversation,
        {"retry_conversation": "conversation", "scoring": "scoring"})
    graph.add_edge("scoring", END)

    return graph.compile()


# ============================================================
# MAIN RUN FUNCTION — Called by run.py
# ============================================================
async def _process_lead(app, lead: dict, index: int, total: int) -> dict:
    """
    Process a single lead through the full LangGraph pipeline.
    Returns a result dict with lead + final_state or error info.
    """
    logger.info(f"--- Processing Lead {index + 1}/{total}: {lead['name']} from {lead['company']} ---")
    try:
        memory_context = memory_store.get_context()
        initial_state: AgentState = {
            "lead": lead,
            "research": {},
            "competitor": {},
            "conversation": {},
            "score": {},
            "research_approved": False,
            "conversation_approved": False,
            "competitor_approved": False,
            "research_retries": 0,
            "conversation_retries": 0,
            "competitor_retries": 0,
            "research_low_confidence": False,
            "conversation_low_confidence": False,
            "competitor_low_confidence": False,
            "memory_context": memory_context,
            "error": None,
            "error_reason": None
        }
        final_state = await asyncio.get_event_loop().run_in_executor(
            None, app.invoke, initial_state
        )
        return {"lead": lead, "final_state": final_state, "error": None}
    except Exception as e:
        logger.error(f"[Orchestrator] Failed to process {lead['name']}: {e}")
        return {"lead": lead, "final_state": None, "error": str(e)}


def run(leads: list) -> dict:
    """
    Main entry point — processes all leads in parallel using asyncio.
    Each lead's LangGraph pipeline runs concurrently.
    Memory store writes happen sequentially after all leads complete
    to preserve calibration order.
    """
    logger.info("=== Orchestrator Started (LangGraph — Async Parallel) ===")
    logger.info(f"Processing {len(leads)} leads in parallel")

    start_time = time.time()
    app = build_graph()

    async def run_all():
        tasks = [
            _process_lead(app, lead, i, len(leads))
            for i, lead in enumerate(leads)
        ]
        return await asyncio.gather(*tasks)

    # Run all leads concurrently
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        all_results = loop.run_until_complete(run_all())
    finally:
        loop.close()

    elapsed = round(time.time() - start_time, 1)
    logger.info(f"[Orchestrator] All {len(leads)} leads processed in {elapsed}s (parallel)")

    # Collect results — write memory store sequentially to preserve order
    results = {"hot": [], "warm": [], "cold": []}

    for result in all_results:
        lead = result["lead"]
        final_state = result["final_state"]
        error = result["error"]

        if error or final_state is None:
            lead["error"] = error
            lead["error_reason"] = "technical_error"
            results["cold"].append(lead)
            continue

        score        = final_state.get("score", {})
        research     = final_state.get("research", {})
        competitor   = final_state.get("competitor", {})
        conversation = final_state.get("conversation", {})
        category     = score.get("category", "COLD").lower()

        lead["research"]              = research
        lead["competitor_intelligence"] = competitor
        lead["conversation"]          = conversation
        lead["score"]                 = score
        results[category].append(lead)

        # Write to memory store sequentially
        memory_store.record_lead(lead, research, score)

    logger.info(f"=== Orchestrator Complete ===")
    logger.info(f"HOT: {len(results['hot'])} | WARM: {len(results['warm'])} | COLD: {len(results['cold'])} | Time: {elapsed}s")

    return results