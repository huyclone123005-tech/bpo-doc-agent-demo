# BPO Document & Email AI Automation Pipeline

Hybrid deterministic + LLM-ready workflow automating BPO intake from **Emails (`.eml`/`.txt`), Scanned OCR forms, and Shared Folders** directly into **Excel/Google Sheets-ready CSV, SQLite CRM, and Daily Operations Reports**.

## Included Capabilities (Verified with `pytest`)
- **SHA-256 Deduplication:** Prevents duplicate invoices or tickets from corrupting spreadsheets/CRM records.
- **Structured Extraction + Confidence Scoring:** Parses Invoice/Ticket IDs, Vendor/Client names, Contact Emails, Amounts, and Due Dates with explicit confidence thresholds.
- **Human-in-the-Loop Exception Queue:** Clean records auto-sync (`AUTO_SYNCED`); incomplete or blurry scans automatically route to `NEEDS_REVIEW` with clear review reasons.
- **Zero-Touch Outputs:** Generates `bpo_master_ledger.csv` (Excel/Google Sheets ready), `bpo_crm.db`, and `bpo_daily_report.md`.

## Run Tests
```bash
pip install pytest
pytest test_bpo_pipeline.py -v
```
---

## Commercial Starter Kit & Fast Custom Deployment (24h Turnaround)

- **All-in-One Commercial Bundle ($25 USD, Agency License, 5/5 `pytest` PASSED):**  
  Get all 4 production Python engines (`OpenAI <-> MCP Bridge`, `29-Op Gmail Automation MCP`, `AI Marketing Intelligence`, `BPO Document Agent`) with `.env.example`, unified test runner, and commercial usage rights:  
  https://huyclone.gumroad.com/l/sixskt
- **Need custom integration, OAuth 2.0 setup, or a $25–$75 quick-fix delivered in 24h?**  
  - Freelancer: https://www.freelancer.com/u/hykalzik  
  - Direct Contact / PayPal Business: `huyfa0952@gmail.com`  
  - EVM Receive-Only (Base / Polygon / Arbitrum / ETH): `0x8C2c97795aaBbf63839d5C155b2C754db46D2ff6`
