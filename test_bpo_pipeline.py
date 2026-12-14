"""Automated verification for BPO Document & Email AI Extraction Pipeline."""

from __future__ import annotations

from pathlib import Path

from bpo_pipeline import BPODocumentPipeline


def test_bpo_end_to_end_extraction_dedup_and_reporting(tmp_path: Path) -> None:
    intake = tmp_path / "intake"
    intake.mkdir()

    # 1. Clean invoice email
    (intake / "01_invoice_acme.eml").write_text(
        "From: Acme Logistics Pty Ltd <billing@acmelogistics.com.au>\n"
        "Subject: Invoice #INV-2026-884\n"
        "Due Date: 2026-12-30\n"
        "Amount Due: $1,250.50 USD\n",
        encoding="utf-8",
    )
    # 2. Exact duplicate invoice (must be caught by SHA-256 dedup!)
    (intake / "02_invoice_acme_duplicate.eml").write_text(
        "From: Acme Logistics Pty Ltd <billing@acmelogistics.com.au>\n"
        "Subject: Invoice #INV-2026-884\n"
        "Due Date: 2026-12-30\n"
        "Amount Due: $1,250.50 USD\n",
        encoding="utf-8",
    )
    # 3. Incomplete scanned invoice missing amount (must route to NEEDS_REVIEW!)
    (intake / "03_blurry_scan.txt").write_text(
        "Vendor: Horizon Freight\nInvoice ID: INV-991\n(Scanned total unreadable)\n",
        encoding="utf-8",
    )

    pipe = BPODocumentPipeline(tmp_path / "out")
    res = pipe.ingest_folder(intake)

    assert res["ok"] is True
    assert res["auto_synced"] == 1
    assert res["needs_review"] == 1
    assert res["duplicates_skipped"] == 1
    assert pipe.csv_path.is_file()
    assert pipe.report_path.is_file()

    report_md = pipe.report_path.read_text(encoding="utf-8")
    assert "INV-2026-884" in report_md
    assert "$1,250.50" in report_md
    assert "NEEDS_REVIEW" in report_md
