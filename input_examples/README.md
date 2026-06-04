# Input Examples

This folder contains 3 sample input files for the AI Lead Qualification System.
All examples are cybersecurity sector leads — matching the system's domain-specific prompts.

## Files

| File | Sector | Expected Output |
|---|---|---|
| `sample_leads.xlsx` | Global Cybersecurity | John Smith (Microsoft CISO) → HOT, Sarah Johnson (Accenture Head of InfoSec) → WARM, Mike Peters (Startup Junior Dev) → COLD |
| `uae_cybersecurity_leads.xlsx` | UAE Cybersecurity | Ahmed Al Rashidi (du Telecom CTO) → HOT, Fatima Al Zaabi (Etisalat Head of Cybersecurity) → WARM, James Whitfield (SME IT Executive) → COLD |
| `global_enterprise_leads.xlsx` | Global Enterprise Cybersecurity | Khalid Al Mansouri (Emirates NBD CISO) → HOT, Priya Sharma (Infosys Director of InfoSec) → WARM, Tom Brady (Startup Junior Dev) → COLD |

## Input Format

All input files must be Excel `.xlsx` format with these columns:

| Column | Required | Description |
|---|---|---|
| `name` | Yes | Lead full name |
| `company` | Yes | Company name |
| `email` | Yes | Valid email address — invalid formats are rejected at ingestion |
| `phone` | No | Contact number |
| `product_interest` | No | Cybersecurity product they enquired about |
| `source` | No | Lead source (Website, LinkedIn, Conference, Referral) |
| `designation` | Yes | Job title — primary input for decision maker scoring |
| `budget` | No | Budget mentioned e.g. `$2,000,000` or `Unclear` |
| `timeline` | No | Implementation timeline e.g. `1 month`, `2 to 3 months`, `No timeline` |

## Scoring Logic

| Designation | Budget | Timeline | Expected Category |
|---|---|---|---|
| CISO / CTO / CEO / CPO | Above $1M confirmed | Within 3 months | HOT |
| Head / Director / Manager | Unclear or under review | Within 3 months | WARM |
| Junior / IT Executive | Below $1M or unknown | No timeline | COLD |

## Domain

This system is purpose-built for **cybersecurity sales qualification**.
All prompts, scoring weights, and competitor intelligence are domain-specific to cybersecurity.
Product interests should relate to cybersecurity products such as:
- Enterprise Cybersecurity Platform
- Cloud Security Solution
- Zero Trust Security Platform
- Security Operations Center Platform
- Endpoint Security
- Network Security Platform

## How to Run

```bash
# Default — uses data/sample_leads.xlsx
python run.py

# Via API with specific input file
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"excel_path": "input_examples/uae_cybersecurity_leads.xlsx"}'
```
