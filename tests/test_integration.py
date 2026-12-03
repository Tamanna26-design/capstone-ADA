"""Integration tests for CSV I/O, validation, full planning pipeline, benchmarks, PDF report, and FastAPI website."""
from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from config import DEFAULT_DEPOT_NAME, DEFAULT_LOCATIONS_FILE, DEFAULT_PARCELS_FILE
from modules.parcel_manager import (
    export_locations_csv,
    export_parcels_csv,
    export_plan_json,
    load_locations_csv,
    load_parcels_csv,
    parse_locations_csv,
    parse_parcels_csv,
    validate_parcel_fields,
)
from modules.performance import run_location_benchmarks, run_parcel_benchmarks
from modules.report_generator import generate_pdf_report
from modules.route_planner import run_full_planning_pipeline
from server import app


def test_sample_datasets_and_end_to_end_pipeline():
    locations = load_locations_csv(DEFAULT_LOCATIONS_FILE)
    loc_names = {l.location_name for l in locations}
    parcels = load_parcels_csv(DEFAULT_PARCELS_FILE, valid_destinations=loc_names)

    assert len(locations) >= 11
    assert len(parcels) >= 20

    plan = run_full_planning_pipeline(
        parcels=parcels,
        locations=locations,
        vehicle_id="TEST-VAN",
        max_capacity=35.0,
        starting_depot=DEFAULT_DEPOT_NAME,
    )

    assert plan.knapsack.total_weight <= 35.0
    assert len(plan.knapsack.selected_parcels) > 0
    assert plan.tsp.visit_order[0] == DEFAULT_DEPOT_NAME
    assert plan.tsp.visit_order[-1] == DEFAULT_DEPOT_NAME
    assert set(plan.target_destinations).issubset(set(plan.tsp.visit_order))

    json_out = export_plan_json(plan)
    assert "TEST-VAN" in json_out


def test_csv_roundtrip_and_validation_errors():
    locations = load_locations_csv(DEFAULT_LOCATIONS_FILE)
    loc_csv = export_locations_csv(locations)
    parsed_locs = parse_locations_csv(loc_csv)
    assert len(parsed_locs) == len(locations)

    parcels = load_parcels_csv(DEFAULT_PARCELS_FILE)
    parcel_csv = export_parcels_csv(parcels)
    parsed_parcels = parse_parcels_csv(parcel_csv)
    assert len(parsed_parcels) == len(parcels)

    with pytest.raises(ValueError):
        validate_parcel_fields("P99", "Bad Weight", "Civic Center", -2.0, 1, 3, 100.0)
    with pytest.raises(ValueError):
        validate_parcel_fields("P99", "Bad Dest", "Mars Colony", 2.0, 1, 3, 100.0, valid_destinations={"Civic Center"})
    with pytest.raises(ValueError):
        parse_parcels_csv("parcel_id,weight\nP1,2.0\n")


def test_benchmarks_and_pdf_generation(tmp_path: Path):
    locations = load_locations_csv(DEFAULT_LOCATIONS_FILE)
    parcels = load_parcels_csv(DEFAULT_PARCELS_FILE)
    plan = run_full_planning_pipeline(parcels, locations, "VAN-01", 35.0, DEFAULT_DEPOT_NAME)

    p_csv = tmp_path / "perf.csv"
    l_csv = tmp_path / "loc_perf.csv"
    p_df = run_parcel_benchmarks(sizes=[10, 50], num_locations=8, trials=2, save_csv=True, output_path=p_csv)
    l_df = run_location_benchmarks(location_counts=[5, 10], num_parcels=20, trials=2, save_csv=True, output_path=l_csv)

    assert p_csv.exists()
    assert l_csv.exists()
    assert len(p_df) == 2

    pdf_path = generate_pdf_report(
        parcels=parcels,
        locations=locations,
        plan=plan,
        parcel_bench_df=p_df,
        location_bench_df=l_df,
        output_path=tmp_path / "report.pdf",
        charts_dir=tmp_path / "charts",
    )
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 10_000


def test_website_api_endpoints():
    client = TestClient(app)

    home = client.get("/")
    assert home.status_code == 200
    assert "CourierIQ" in home.text

    state_res = client.get("/api/state")
    assert state_res.status_code == 200
    payload = state_res.json()
    assert len(payload["parcels"]) >= 20
    assert payload["plan"]["knapsack"]["total_weight"] <= payload["settings"]["max_capacity"]

    # Dynamic capacity change
    upd = client.post(
        "/api/settings",
        json={
            "vehicle_id": "CIQ-VAN-01",
            "max_capacity": 15.0,
            "starting_depot": DEFAULT_DEPOT_NAME,
            "knapsack_objective": "priority_then_value",
            "graph_mode": "knn",
            "knn_k": 4,
            "return_to_depot": True,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["plan"]["knapsack"]["total_weight"] <= 15.0

    # Add -> Edit -> Delete parcel via API
    add_res = client.post(
        "/api/parcels",
        json={
            "parcel_id": "PCL-TEST",
            "parcel_name": "API Test Parcel",
            "destination": "Civic Center",
            "weight": 2.0,
            "deadline": 1,
            "priority": 5,
            "value": 3000.0,
            "status": "Pending",
        },
    )
    assert add_res.status_code == 200
    assert any(p["parcel_id"] == "PCL-TEST" for p in add_res.json()["parcels"])

    del_res = client.delete("/api/parcels/PCL-TEST")
    assert del_res.status_code == 200
    assert all(p["parcel_id"] != "PCL-TEST" for p in del_res.json()["parcels"])

    # Reset back to default state
    reset_res = client.post("/api/reset")
    assert reset_res.status_code == 200
    assert client.get("/api/documentation").status_code == 200
    assert client.get("/api/benchmarks").status_code == 200
    assert client.get("/api/plan/export").status_code == 200
