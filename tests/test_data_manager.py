"""Tests for JSON persistence and corrupted/missing file resilience in DataManager."""

import json

from utils.data_manager import DataManager


def test_data_manager_seeds_destinations_and_creates_reports_dir(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    assert not dm.destinations_file.exists()
    data = dm.load_destinations()
    assert dm.destinations_file.exists()
    names = {d["name"] for d in data["destinations"]}
    for required in [
        "Murree",
        "Nathiagali",
        "Swat",
        "Kalam",
        "Hunza",
        "Skardu",
        "Naran",
        "Lahore",
        "Islamabad",
    ]:
        assert required in names

    assert not dm.reports_dir.exists()
    reports_dir = dm.ensure_reports_dir()
    assert reports_dir.exists() and reports_dir.is_dir()


def test_data_manager_handles_corrupted_and_empty_json_safely(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    dm.data_dir.mkdir(parents=True, exist_ok=True)
    dm.config_dir.mkdir(parents=True, exist_ok=True)

    dm.trips_file.write_text("{broken json!!!", encoding="utf-8")
    dm.budgets_file.write_text("   ", encoding="utf-8")
    dm.developer_file.write_text("{not valid", encoding="utf-8")

    assert dm.load_trips() == []
    assert dm.load_budgets() == []
    dev = dm.load_developer_config()
    assert dev["developer_name"]
    assert dev["github_username"]
    assert dev["email"]


def test_data_manager_roundtrip_trips_and_budgets(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    sample_trips = [{"trip_id": "T1", "destination": "Hunza"}]
    assert dm.save_trips(sample_trips) is True
    assert dm.load_trips() == sample_trips

    sample_budgets = [{"month": "2026-11", "budget_type": "Home & Kitchen"}]
    assert dm.save_budgets(sample_budgets) is True
    assert dm.load_budgets() == sample_budgets
    assert json.loads(dm.trips_file.read_text(encoding="utf-8"))["trips"] == sample_trips
