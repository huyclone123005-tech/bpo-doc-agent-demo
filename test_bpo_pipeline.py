"""Comprehensive 7-test suite for BPO Document & Invoice AI Extraction Pipeline."""

from __future__ import annotations

import csv
from pathlib import Path

from bpo_pipeline import BPODocumentPipeline


def test_bpo_end_to_end_extraction_dedup_and_reporting(tmp_path: Path) -> None:
    intake = tmp_path / "intake"
    intake.mkdir()

    (intake / "01_invoice_acme.eml").write_text(
        "From: Acme Logistics Pty Ltd <billing@acmelogistics.com.au>\n"
        "Subject: Invoice #INV-2026-884\n"
        "Due Date: 2026-12-30\n"
        "Amount Due: $1,250.50 USD\n",
        encoding="utf-8",
    )
    (intake / "02_invoice_acme_duplicate.eml").write_text(
        "From: Acme Logistics Pty Ltd <billing@acmelogistics.com.au>\n"
        "Subject: Invoice #INV-2026-884\n"
        "Due Date: 2026-12-30\n"
        "Amount Due: $1,250.50 USD\n",
        encoding="utf-8",
    )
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


def test_extract_fields_parses_vendor_invoice_date_and_amount(tmp_path: Path) -> None:
    pipe = BPODocumentPipeline(tmp_path / "ext_ok")
    doc = pipe.extract_fields(
        "Vendor: Pacific Supply Co\nInvoice #INV-2026-101\nDue Date: 2026-12-31\nTotal: $890.00\n",
        "sample.txt",
    )
    assert "Pacific Supply" in doc.sender_or_vendor
    assert doc.reference_id == "INV-2026-101"
    assert doc.amount_usd == 890.0
    assert doc.confidence >= 0.8
    assert doc.status == "AUTO_SYNCED"


def test_low_confidence_document_routes_to_needs_review(tmp_path: Path) -> None:
    pipe = BPODocumentPipeline(tmp_path / "ext_low")
    doc = pipe.extract_fields("Unreadable OCR scan with no totals or vendor header", "bad_scan.txt")
    assert doc.status == "NEEDS_REVIEW"
    assert doc.confidence < 0.85


def test_empty_intake_folder_succeeds_cleanly(tmp_path: Path) -> None:
    intake = tmp_path / "empty_intake"
    intake.mkdir()
    pipe = BPODocumentPipeline(tmp_path / "out_empty")
    res = pipe.ingest_folder(intake)
    assert res["ok"] is True
    assert res["auto_synced"] == 0
    assert res["needs_review"] == 0
    assert res["duplicates_skipped"] == 0


def test_re_ingesting_same_folder_is_fully_idempotent(tmp_path: Path) -> None:
    intake = tmp_path / "idem"
    intake.mkdir()
    (intake / "inv1.txt").write_text(
        "Vendor: Vertex Cloud\nInvoice #INV-550\nDue Date: 2026-12-28\nAmount Due: $420.00\n",
        encoding="utf-8",
    )
    pipe = BPODocumentPipeline(tmp_path / "out_idem")
    first = pipe.ingest_folder(intake)
    second = pipe.ingest_folder(intake)
    assert first["auto_synced"] == 1
    assert second["auto_synced"] == 0
    assert second["duplicates_skipped"] == 1


def test_csv_export_contains_expected_headers_and_rows(tmp_path: Path) -> None:
    intake = tmp_path / "csv_in"
    intake.mkdir()
    (intake / "inv_a.txt").write_text(
        "Vendor: Orion Labs\nInvoice #INV-700\nDue Date: 2026-12-29\nAmount Due: $2,100.00\n",
        encoding="utf-8",
    )
    pipe = BPODocumentPipeline(tmp_path / "csv_out")
    pipe.ingest_folder(intake)
    with pipe.csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["reference_id"] == "INV-700"
    assert float(rows[0]["amount_usd"]) == 2100.0


def test_batch_of_five_distinct_invoices_all_processed(tmp_path: Path) -> None:
    intake = tmp_path / "batch5"
    intake.mkdir()
    for i in range(1, 6):
        (intake / f"inv_{i}.txt").write_text(
            f"Vendor: Supplier {i}\nInvoice #INV-900{i}\nDue Date: 2026-12-2{i}\nAmount Due: ${i * 100}.00\n",
            encoding="utf-8",
        )
    pipe = BPODocumentPipeline(tmp_path / "batch5_out")
    res = pipe.ingest_folder(intake)
    assert res["auto_synced"] == 5
    assert res["duplicates_skipped"] == 0
