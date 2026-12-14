"""BPO Document & Email AI Extraction Workflow (Deterministic + LLM-Ready Hybrid Engine).

Built specifically for BPO operations handling:
  - Incoming Emails, Scanned OCR Text/PDFs, and Shared Folder Intake
  - Structured field extraction (Invoice/Ticket ID, Vendor/Client, Amount, Due Date, Priority)
  - SHA-256 Deduplication + Confidence Scoring + Human-in-the-Loop Exception Queue
  - Automated output to CSV/Excel-ready ledger, SQLite CRM, and Daily Operations Summary Report
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExtractedDocument:
    doc_hash: str
    source_file: str
    doc_type: str
    reference_id: str
    sender_or_vendor: str
    contact_email: str
    amount_usd: float | None
    due_date: str
    confidence: float
    status: str  # AUTO_SYNCED | NEEDS_REVIEW | DUPLICATE
    review_reason: str
    processed_at: str


class BPODocumentPipeline:
    """End-to-end BPO intake -> extract -> validate -> deduplicate -> export pipeline."""

    def __init__(self, workspace_dir: Path) -> None:
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.workspace_dir / "bpo_crm.db"
        self.csv_path = self.workspace_dir / "bpo_master_ledger.csv"
        self.report_path = self.workspace_dir / "bpo_daily_report.md"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_docs (
                    doc_hash TEXT PRIMARY KEY,
                    source_file TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    reference_id TEXT NOT NULL,
                    sender_or_vendor TEXT NOT NULL,
                    contact_email TEXT NOT NULL,
                    amount_usd REAL,
                    due_date TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    status TEXT NOT NULL,
                    review_reason TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def extract_fields(text: str, source_file: str) -> ExtractedDocument:
        """Hybrid deterministic parser (fast, $0 token cost) — pluggable with OpenAI/Gemini Vision for raw scanned PDFs."""
        doc_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        low = text.lower()
        doc_type = "INVOICE" if ("invoice" in low or "amount due" in low or "total:" in low) else ("SUPPORT_TICKET" if "ticket" in low or "urgent" in low else "GENERAL_FORM")

        ref_m = re.search(r"(?:invoice|inv|ticket|ref|order)\s*(?:#|no\.?|id)?\s*[:#-]?\s*([A-Z0-9-]{3,24})", text, re.I)
        vendor_m = re.search(r"(?:from|vendor|company|client)\s*:\s*([^\n<]{2,60})", text, re.I)
        email_m = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", text)
        amt_m = re.search(r"(?:total|amount(?:\s+due)?|budget)\s*[:=]?\s*(?:USD|AUD|\$)?\s*\$?\s*([\d,]+(?:\.\d{1,2})?)", text, re.I)
        date_m = re.search(r"(?:due\s*date|deadline|date)\s*:\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", text, re.I)

        ref_id = ref_m.group(1).strip() if ref_m else "MISSING"
        vendor = vendor_m.group(1).strip() if vendor_m else "Unknown"
        email = email_m.group(1).strip() if email_m else ""
        amount = float(amt_m.group(1).replace(",", "")) if amt_m else None
        due_date = date_m.group(1).strip() if date_m else ""

        # Confidence scoring & automatic exception routing
        score = 0.0
        reasons: list[str] = []
        if ref_id != "MISSING":
            score += 0.30
        else:
            reasons.append("Missing reference/invoice ID")
        if vendor != "Unknown":
            score += 0.25
        else:
            reasons.append("Missing vendor/client name")
        if email:
            score += 0.20
        if doc_type == "INVOICE":
            if amount is not None:
                score += 0.25
            else:
                reasons.append("Invoice missing numeric total amount")
        else:
            score += 0.25

        status = "AUTO_SYNCED" if (score >= 0.75 and not reasons) else "NEEDS_REVIEW"
        return ExtractedDocument(
            doc_hash=doc_hash,
            source_file=source_file,
            doc_type=doc_type,
            reference_id=ref_id,
            sender_or_vendor=vendor,
            contact_email=email,
            amount_usd=amount,
            due_date=due_date,
            confidence=round(score, 2),
            status=status,
            review_reason="; ".join(reasons),
            processed_at=utc_now(),
        )

    def ingest_folder(self, intake_dir: Path) -> dict[str, Any]:
        """Process all .txt/.eml/.md files in a shared intake folder, deduplicate, sync CRM, and export CSV + Markdown report."""
        intake = Path(intake_dir)
        synced = review = duplicates = 0
        results: list[dict[str, Any]] = []

        for fp in sorted(intake.glob("*")):
            if not fp.is_file() or fp.suffix.lower() not in {".txt", ".eml", ".md"}:
                continue
            raw = fp.read_text(encoding="utf-8", errors="replace")
            rec = self.extract_fields(raw, fp.name)
            with self._connect() as conn:
                exists = conn.execute("SELECT 1 FROM processed_docs WHERE doc_hash = ?", (rec.doc_hash,)).fetchone()
                if exists:
                    rec.status = "DUPLICATE"
                    rec.review_reason = "Exact content already processed (SHA-256 match)"
                    duplicates += 1
                    results.append(asdict(rec))
                    continue
                conn.execute(
                    """
                    INSERT INTO processed_docs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        rec.doc_hash, rec.source_file, rec.doc_type, rec.reference_id,
                        rec.sender_or_vendor, rec.contact_email, rec.amount_usd, rec.due_date,
                        rec.confidence, rec.status, rec.review_reason, rec.processed_at,
                    ),
                )
            if rec.status == "AUTO_SYNCED":
                synced += 1
            else:
                review += 1
            results.append(asdict(rec))

        self._export_csv_and_report()
        return {"ok": True, "auto_synced": synced, "needs_review": review, "duplicates_skipped": duplicates, "records": results}

    def _export_csv_and_report(self) -> None:
        with self._connect() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM processed_docs ORDER BY processed_at DESC").fetchall()]

        # 1. Excel / Google Sheets Ready CSV
        fieldnames = ["reference_id", "doc_type", "sender_or_vendor", "contact_email", "amount_usd", "due_date", "confidence", "status", "review_reason", "source_file", "doc_hash"]
        with self.csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r.get(k, "") for k in fieldnames})

        # 2. Daily BPO Operations Summary Report
        total_amt = sum(float(r["amount_usd"] or 0) for r in rows if r["status"] == "AUTO_SYNCED")
        needs_rev = [r for r in rows if r["status"] == "NEEDS_REVIEW"]
        lines = [
            f"# BPO Daily Automation Report ({utc_now()[:10]})",
            "",
            f"- **Total Unique Documents Processed:** {len(rows)}",
            f"- **Auto-Synced to CRM/Excel:** {len(rows) - len(needs_rev)}",
            f"- **Flagged for Human Review:** {len(needs_rev)}",
            f"- **Verified Invoice Total:** ${total_amt:,.2f}",
            "",
            "| Ref ID | Type | Vendor/Client | Amount | Confidence | Status |",
            "| :--- | :--- | :--- | ---: | ---: | :--- |",
        ]
        for r in rows:
            amt_s = f"${r['amount_usd']:,.2f}" if r["amount_usd"] is not None else "—"
            lines.append(f"| `{r['reference_id']}` | {r['doc_type']} | {r['sender_or_vendor']} | {amt_s} | {int(r['confidence']*100)}% | {r['status']} |")
        self.report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
