# AI Cybersecurity Lead Qualification System
### G42 Agentathon 2026 — Problem Statement #18: Customer Experience Intelligence

---

## Overview

An autonomous multi-agent AI system that qualifies cybersecurity sales leads end-to-end — from raw Excel data to prioritized HOT/WARM/COLD categories with AI-generated emails and full conversation transcripts.

Built on **Core42 Compass** (GPT-4.1 + GPT-5.1) with real-time web research via DuckDuckGo.

---

## How It Works

### 6-Agent Pipeline

```
Excel Input
    │
    ▼
[Agent 1] Ingestion Agent
    │  Reads Excel, normalises columns, deduplicates, validates emails
    ▼
[Agent 2] Research Agent (gpt-4.1 + DuckDuckGo)
    │  Searches web for company news, breaches, hiring signals
    │  Extracts: pain points, buying signals, urgency, confidence score
    ▼
[Orchestrator] Quality Review (gpt-5.1) ←─── retries if score < 60
    │  Reviews research quality 0-100, sends back to Agent 2 if low
    ▼
[Agent 3] Competitor Intelligence Agent (gpt-4.1 + DuckDuckGo)
    │  Searches for current security vendor stack
    │  Extracts: current tools, displacement risk, approach, key message
    ▼
[Orchestrator] Quality Review (gpt-5.1) ←─── retries if score < 60
    │  Reviews competitor quality, sends back to Agent 3 if low
    ▼
[Agent 4] Predictive Conversation Simulation Agent (gpt-4.1)
    │  Generates tailored qualification questions using research + competitor data
    │  Predicts customer responses based on profile
    │  Extracts: budget confirmed, timeline, decision maker status
    ▼
[Orchestrator] Quality Review (gpt-5.1) ←─── retries if score < 60
    │  Reviews conversation quality, sends back to Agent 4 if low
    ▼
[Agent 5] Scoring Agent (gpt-5.1 + Memory Store)
    │  Scores 0-100 using all agents' intelligence
    │  Applies OVERRIDE RULE: designation field is ground truth
    │  Calibrates against previously scored leads via shared memory
    │  Classifies: HOT / WARM / COLD
    ▼
[Agent 6] Output Router (gpt-4.1)
    │  Saves timestamped JSON files per category
    │  Generates AI-written sales email for HOT leads
    │  Generates AI-written nurture email for WARM leads
    ▼
Outputs: hot_leads_*.json, warm_leads_*.json, cold_leads_*.json
         emails/HOT_*.txt, emails/WARM_*.txt
```

### Qualification Criteria

| Category | Criteria | Score |
|----------|----------|-------|
| **HOT** | Chief-level + Budget >$1M + Timeline <3 months | 80+ |
| **WARM** | Head/Director level + Budget unclear + Timeline <3 months | 50-79 |
| **COLD** | No decision maker / No budget / No timeline | <50 |

### Scoring Breakdown
- Chief-level designation (CISO/CTO/CEO): **30 pts**
- Head/Director/Manager level: **20 pts**
- Budget confirmed above $1M: **25 pts**
- Budget unclear/under review: **15 pts**
- Timeline within 3 months: **20 pts**
- Actively looking: **15 pts**
- Recent security incidents: **10 pts**

### Feedback Loops
The Orchestrator uses **gpt-5.1** to review output quality after each agent. If quality score < 60, it sends the lead back for a retry with broader search terms. This ensures reliable qualification even for leads with limited online presence.

---

## Conversation Transcripts

Every lead gets a **full predictive conversation transcript** stored in the output JSON. The Conversation Agent operates in two stages:

1. **Question Generation** — reads research findings and generates tailored qualification questions specific to the lead's company, designation, pain points, and competitor landscape
2. **Response Prediction** — predicts how a customer of this specific profile would respond, based on their known designation, budget authority, urgency level, and recent incidents

This is a **predictive simulation** — responses are AI-predicted from the lead's profile, not a real recorded call. In a production deployment, this node would ingest real call transcripts from a CRM or voice agent (e.g. Gong, Chorus, or a live voice AI). For the hackathon, predictive simulation enables end-to-end qualification scoring without requiring live call data.

The `key_answers` output carries a `"simulated": true` flag so downstream agents and the scoring system are always aware of the data source.

Example transcript excerpt (from `output_examples/hot_leads_20260603_181814.json`):
```
Agent: "Given your high-profile breaches, what are the most critical gaps 
        in your current threat detection process?"

John Smith: "The major gap is the lag in identifying sophisticated threats —
             especially zero-days. Detection was delayed despite our controls,
             and we need better visibility across cloud and on-prem environments."

Agent: "Can you confirm who ultimately owns cybersecurity budget approval?"

John Smith: "Final sign-off comes from our CIO and the executive security 
             committee. I manage the portfolio but anything above $1M goes 
             through that group."
```

---

## Quick Start

### Option 1 — Python (Local)

```bash
# 1. Clone and install
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY (Core42 Compass key)

# 3. Run pipeline directly
python run.py

# 4. Or start API server
python run.py serve
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Option 2 — Docker

```bash
docker build -t lead-qualifier .
docker run -p 8000:8000 --env-file .env lead-qualifier
```

---

## Input Examples

This system is purpose-built for **cybersecurity sales qualification**. All prompts, scoring weights, and competitor intelligence are domain-specific to cybersecurity.

| File | Scenario | HOT | WARM | COLD |
|---|---|---|---|---|
| `sample_leads.xlsx` | Global cybersecurity | Microsoft CISO ($2M) | Accenture Head of InfoSec | Startup Junior Dev |
| `uae_cybersecurity_leads.xlsx` | UAE cybersecurity | du Telecom CTO ($3.5M) | Etisalat Head of Cybersecurity | Dubai SME IT Executive |
| `global_enterprise_leads.xlsx` | Global enterprise | Emirates NBD CISO ($5M) | Infosys Director of InfoSec | Local Startup Junior Dev |

---

## API Usage

### POST /run

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"excel_path": "data/sample_leads.xlsx", "mode": "sample"}'
```

**Response:**
```json
{
  "status": "success",
  "summary": {
    "hot_count": 1,
    "warm_count": 1,
    "cold_count": 1,
    "emails_generated": ["output_examples/emails/HOT_Microsoft_John_Smith.txt"],
    "files_saved": ["output_examples/hot_leads.json", ...]
  },
  "results": {"hot": 1, "warm": 1, "cold": 1}
}
```

---

## Project Structure

```
lead-qualifier/
├── app/
│   ├── ingestion.py            # Lead ingestion & normalization
│   ├── research_agent.py       # Web research + Compass analysis
│   ├── conversation_agent.py   # Predictive conversation simulation
│   ├── scoring_agent.py        # Lead scoring with gpt-5.1
│   ├── competitor_agent.py     # Competitor intelligence + positioning
│   ├── orchestrator.py         # Multi-agent coordination + feedback loops
│   ├── output_router.py        # JSON output + email generation
│   ├── compass_client.py       # Core42 Compass connection
│   └── api.py                  # FastAPI endpoints
├── data/
│   └── sample_leads.xlsx       # Sample input data
├── input_examples/             # 3 cybersecurity sector input scenarios
│   ├── sample_leads.xlsx           # Global cybersecurity leads
│   ├── uae_cybersecurity_leads.xlsx  # UAE cybersecurity leads
│   └── global_enterprise_leads.xlsx  # Global enterprise cybersecurity leads
├── output_examples/            # 3 sample outputs + HOT emails
│   └── emails/                 # Generated outreach emails
├── logs/
│   └── agent_logs.log          # Full agent interaction logs
├── run.py                      # Entry point
├── requirements.txt
├── Dockerfile
├── metadata.json
├── .env.example
└── README.md
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | Core42 Compass API key | Required |
| `OPENAI_BASE_URL` | Compass endpoint | `https://compass.core42.ai/v1` |
| `DEFAULT_MODEL` | Model for research/conversation | `gpt-4.1` |
| `REASONING_MODEL` | Model for scoring/orchestration | `gpt-5.1` |

---

## Limitations

- **Conversation simulation** — customer responses are AI-predicted based on lead profile, not real call transcripts. In production, replace with CRM/voice agent transcripts.
- **DuckDuckGo rate limits** — heavy parallel usage may trigger search throttling. The pipeline handles this gracefully with per-query try/except.
- **Unknown companies** — leads from companies with no web presence (small startups, fictional names) will score low confidence and likely classify as COLD.
- **Processing time** — approximately 60-90 seconds for 3 leads with quality gates enabled. Scales linearly with Compass API rate limits.
- **English only** — research queries and LLM prompts are English-only in current version.

---

## Tech Stack

- **LLM**: Core42 Compass (GPT-4.1 + GPT-5.1)
- **Web Search**: DuckDuckGo (ddgs) — no API key required
- **Async Processing**: asyncio.gather — all leads processed in parallel
- **API**: FastAPI + Uvicorn
- **Data**: Pandas + OpenAI SDK
- **Container**: Docker
