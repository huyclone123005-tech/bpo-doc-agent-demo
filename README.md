# BPO Document & Invoice AI Automation Pipeline

Deterministic + confidence-gated Python ingestion pipeline for BPO back-office teams processing email invoices (`.eml`), OCR scans (`.txt`), and vendor statements — featuring **SHA-256 deduplication**, **automatic confidence routing (`AUTO_SYNCED` vs `NEEDS_REVIEW`)**, **SQLite WAL persistence**, and **CSV + Executive Markdown reporting**.

## Architecture

```mermaid
flowchart LR
    Intake["Intake Folder (.eml / .txt / OCR)"] --> Hash["SHA-256 Deduplication Gate"]
    Hash -->|Duplicate| Skip["Skip & Audit Log"]
    Hash -->|Unique| Extract["Field Extractor (Vendor, Invoice #, Due Date, Amount)"]
    Extract --> Gate{"Confidence >= 0.80?"}
    Gate -->|Yes| Sync["AUTO_SYNCED -> SQLite + CSV Ledger"]
    Gate -->|No| Queue["NEEDS_REVIEW Exception Queue"]
    Sync --> Report["Executive Markdown Digest"]
    Queue --> Report
```

## Quickstart & Automated Verification (7/7 `pytest` Verified)

```bash
pip install -r requirements.txt
pytest test_bpo_pipeline.py -v
```

---

## Commercial Starter Kit & Fast Custom Deployment (24h Turnaround)

- **Live Portfolio & Interactive Demo:** https://huyclone123005-tech.github.io/
- **All-in-One Commercial Starter Kit ($25 USD, Agency License, 28/28 `pytest` PASSED):**  
  https://huyclone.gumroad.com/l/sixskt
- **Hire Dinh Huy:** Freelancer https://www.freelancer.com/u/hykalzik | Email/PayPal `huyfa0952@gmail.com` | EVM `0x8C2c97795aaBbf63839d5C155b2C754db46D2ff6`
