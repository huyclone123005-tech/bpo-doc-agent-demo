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
