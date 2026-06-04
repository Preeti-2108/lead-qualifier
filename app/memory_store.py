"""
Shared Memory Store — persists lead patterns across all agents and runs
Thread-safe via filelock to prevent corruption from concurrent runs
"""
import json
import os
import logging
from datetime import datetime
try:
    from filelock import FileLock
    _FILELOCK_AVAILABLE = True
except ImportError:
    _FILELOCK_AVAILABLE = False

logger = logging.getLogger('MemoryStore')
MEMORY_FILE = "logs/memory_store.json"
LOCK_FILE = "logs/memory_store.lock"


def _get_lock():
    if _FILELOCK_AVAILABLE:
        return FileLock(LOCK_FILE, timeout=10)
    import contextlib
    return contextlib.nullcontext()


def _load() -> dict:
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {
        "total_leads_processed": 0,
        "hot_count": 0,
        "warm_count": 0,
        "cold_count": 0,
        "patterns": {
            "hot_designations": [],
            "warm_designations": [],
            "cold_designations": [],
            "hot_companies": [],
            "common_buying_signals": []
        },
        "leads_history": [],
        "last_updated": None
    }


def _save(memory: dict):
    try:
        os.makedirs("logs", exist_ok=True)
        memory["last_updated"] = datetime.now().isoformat()
        with open(MEMORY_FILE, 'w') as f:
            json.dump(memory, f, indent=2)
    except Exception as e:
        logger.error(f"[MemoryStore] Failed to save: {e}")


def _load_safe() -> dict:
    """Load with file lock held — use inside write operations."""
    return _load()


def get_context() -> str:
    memory = _load()
    if memory["total_leads_processed"] == 0:
        return "No previous leads in memory — this is the first lead being processed."
    hot_designations = list(set(memory['patterns']['hot_designations'][-10:]))
    warm_designations = list(set(memory['patterns']['warm_designations'][-10:]))
    hot_companies = list(set(memory['patterns']['hot_companies'][-5:]))
    buying_signals = list(set(memory['patterns']['common_buying_signals'][-10:]))
    context = f"""
SHARED MEMORY — PATTERNS FROM {memory['total_leads_processed']} PREVIOUSLY SCORED LEADS:
- HOT: {memory['hot_count']} | WARM: {memory['warm_count']} | COLD: {memory['cold_count']}
- Designations that scored HOT: {', '.join(hot_designations) or 'None yet'}
- Designations that scored WARM: {', '.join(warm_designations) or 'None yet'}
- Companies that were HOT: {', '.join(hot_companies) or 'None yet'}
- Common buying signals from HOT leads: {', '.join(buying_signals) or 'None yet'}
Use these patterns to calibrate your scoring for the current lead.
"""
    logger.info(f"[MemoryStore] Providing context from {memory['total_leads_processed']} previous leads")
    return context


def record_lead(lead: dict, research: dict, score: dict):
    with _get_lock():
        _record_lead_locked(lead, research, score)


def _record_lead_locked(lead: dict, research: dict, score: dict):
    memory = _load_safe()
    category = score.get("category", "COLD").upper()
    designation = lead.get("designation", "Unknown")
    company = lead.get("company", "Unknown")
    buying_signals = research.get("buying_signals", [])
    memory["total_leads_processed"] += 1
    if category == "HOT":
        memory["hot_count"] += 1
        memory["patterns"]["hot_designations"].append(designation)
        memory["patterns"]["hot_companies"].append(company)
        memory["patterns"]["common_buying_signals"].extend(buying_signals)
    elif category == "WARM":
        memory["warm_count"] += 1
        memory["patterns"]["warm_designations"].append(designation)
    else:
        memory["cold_count"] += 1
        memory["patterns"]["cold_designations"].append(designation)
    memory["leads_history"].append({
        "name": lead.get("name"),
        "company": company,
        "designation": designation,
        "category": category,
        "score": score.get("score"),
        "timestamp": datetime.now().isoformat()
    })
    memory["leads_history"] = memory["leads_history"][-50:]
    _save(memory)
    logger.info(f"[MemoryStore] Recorded {lead.get('name')} → {category} | Total: {memory['total_leads_processed']}")
    logger.info(f"[MemoryStore] 📚 Memory updated — HOT patterns: {memory['patterns']['hot_designations']} | WARM patterns: {memory['patterns']['warm_designations']}")

def get_stats() -> dict:
    memory = _load()
    return {
        "total_leads_processed": memory["total_leads_processed"],
        "hot_count": memory["hot_count"],
        "warm_count": memory["warm_count"],
        "cold_count": memory["cold_count"],
        "last_updated": memory["last_updated"],
        "recent_leads": memory["leads_history"][-5:]
    }