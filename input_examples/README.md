# Input Examples

This folder contains 3 sample input files for the AI Lead Qualification System.

## Files

| File | Sector | Expected Output |
|---|---|---|
| `sample_leads.xlsx` | Cybersecurity (Global) | John Smith → HOT, Sarah Johnson → WARM, Mike Peters → COLD |
| `telecom_leads.xlsx` | Telecom (UAE) | Ahmed Al Rashidi → HOT, Fatima Al Zaabi → WARM, James Whitfield → COLD |
| `financial_leads.xlsx` | Financial Services (UAE) | Khalid Al Mansouri → HOT, Priya Sharma → WARM, Tom Brady → COLD |

## Input Format

All input files must be Excel `.xlsx` format with these columns:

| Column | Required | Description |
|---|---|---|
| `name` | Yes | Lead full name |
| `company` | Yes | Company name |
| `email` | Yes | Valid email address — invalid formats are rejected at ingestion |
| `phone` | No | Contact number |
| `product_interest` | No | Product they enquired about |
| `source` | No | Lead source (Website, LinkedIn, Referral, etc.) |
| `designation` | Yes | Job title — primary input for decision maker scoring |
| `budget` | No | Budget mentioned e.g. `$2,000,000` or `Unclear` |
| `timeline` | No | Implementation timeline e.g. `1 month`, `2 to 3 months`, `No timeline` |

## Scoring Logic Applied to Each File

| Designation | Budget | Timeline | Expected Category |
|---|---|---|---|
| CISO / CTO / CEO / CPO | Above $1M confirmed | Within 3 months | HOT |
| Head / Director / Manager | Unclear or under review | Within 3 months | WARM |
| Junior / Executive / Accountant | Below $1M or unknown | No timeline | COLD |

## How to Run With a Different Input File

```bash
# Local
python run.py

# Or via API
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"excel_path": "input_examples/telecom_leads.xlsx"}'
```
