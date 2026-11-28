"""Tests for ReportLab PDF generation (confirm guard, unique filenames, multi-page footer) & CLI."""

import re
import pytest

from main import SmartLifePlannerCLI
from pdf.pdf_generator import PDFGenerator
from services.budget_manager import MonthlyBudgetManager
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager
from utils.validators import ValidationError


def test_pdf_refuses_unconfirmed_trip_and_budget(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)
    draft = planner.create_trip(
        budget=50000,
        travellers=2,
        destination_name="Murree",
        departure_city="Islamabad",
        days=2,
        nights=1,
    )
    pdf_gen = PDFGenerator(dm)
    with pytest.raises(ValidationError):
        pdf_gen.generate_trip_pdf(draft)

    mgr = MonthlyBudgetManager(dm)
    mgr.create_budget("2026-11", "Home & Kitchen", 40000)
    with pytest.raises(ValidationError):
        pdf_gen.generate_budget_pdf(mgr)


def test_pdf_unique_filenames_and_multipage_footer_on_every_page(tmp_path, monkeypatch):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)
    planner.create_trip(
        budget=350000,
        travellers=2,
        destination_name="Hunza",
        departure_city="Lahore",
        days=25,
        nights=24,
    )
    confirmed_trip = planner.confirm_trip()
    # Expand itinerary items so ReportLab renders at least 2 pages
    confirmed_trip.itinerary = [
        f"Day {i}: Extensive sightseeing, hiking, fort exploration, lake boating, and dinner in Hunza Valley."
        for i in range(1, 45)
    ]

    pdf_gen = PDFGenerator(dm)
    footer_calls = []
    original_draw_footer = pdf_gen._draw_footer

    def tracked_footer(canvas, doc):
        footer_calls.append(doc.page)
        original_draw_footer(canvas, doc)

    monkeypatch.setattr(pdf_gen, "_draw_footer", tracked_footer)

    pdf_1 = pdf_gen.generate_trip_pdf(confirmed_trip)
    pdf_2 = pdf_gen.generate_trip_pdf(confirmed_trip)

    assert pdf_1.exists() and pdf_2.exists()
    assert pdf_1.name != pdf_2.name
    assert pdf_1.read_bytes().startswith(b"%PDF")
    # Multi-page check: footer rendered on page 1, page 2, etc.
    assert footer_calls.count(1) == 2
    assert any(p >= 2 for p in footer_calls)

    # Also test confirmed budget PDF export
    mgr = MonthlyBudgetManager(dm)
    mgr.create_budget("2026-11", "Home & Kitchen", 80000)
    mgr.add_expense(1, "Groceries", 15000, "Monthly kitchen groceries", "2026-11-03")
    mgr.confirm_budget()
    budget_pdf = pdf_gen.generate_budget_pdf(mgr)
    assert budget_pdf.exists()
    assert re.match(r"budget_2026_11_home_kitchen_\d{8}_\d{6}_[a-f0-9]{6}\.pdf", budget_pdf.name)


def test_cli_developer_info_and_exit_gracefully(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    inputs = iter(["99", "4", "3", "5"])
    outputs = []
    cli = SmartLifePlannerCLI(
        data_manager=dm,
        input_func=lambda prompt: next(inputs),
        output_func=outputs.append,
    )
    cli.run()
    joined = "\n".join(outputs)
    assert "Input Error:" in joined
    assert "harisghaffar92" in joined
    assert "Goodbye!" in joined
