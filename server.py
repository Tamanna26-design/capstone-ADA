"""FastAPI Web Backend & Website Server for CourierIQ."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from algorithms.graph import graph_statistics
from algorithms.knapsack import OBJECTIVE_LABELS
from config import (
    BASE_DIR,
    BENCHMARK_LOCATION_SIZES,
    BENCHMARK_PARCEL_SIZES,
    BENCHMARK_TRIALS,
    CHARTS_DIR,
    DEFAULT_CONFIG_FILE,
    DEFAULT_DEPOT_NAME,
    DEFAULT_GRAPH_MODE,
    DEFAULT_KNN_K,
    DEFAULT_LOCATIONS_FILE,
    DEFAULT_MAX_CAPACITY_KG,
    DEFAULT_PARCELS_FILE,
    DEFAULT_VEHICLE_ID,
    LOCATION_BENCHMARK_FILE,
    PDF_REPORT_FILE,
    PERFORMANCE_RESULTS_FILE,
)
from modules.documentation import (
    ADVANTAGES,
    COMPLEXITY_SUMMARY,
    FUTURE_IMPROVEMENTS,
    LIMITATIONS,
    OPTIMIZATION_STRATEGIES,
    PHASE1_PROBLEM_DESIGN,
    PSEUDOCODE_BLOCKS,
    REFERENCES,
)
from modules.models import DeliveryLocation, DeliveryPlan, Parcel
from modules.parcel_manager import (
    add_parcel,
    delete_parcel,
    export_locations_csv,
    export_parcels_csv,
    export_plan_json,
    load_config_json,
    load_locations_csv,
    load_parcels_csv,
    parse_locations_csv,
    parse_parcels_csv,
    update_parcel,
    validate_location_fields,
    validate_parcel_fields,
)
from modules.performance import (
    generate_documentation_diagrams,
    generate_performance_charts,
    run_location_benchmarks,
    run_parcel_benchmarks,
)
from modules.report_generator import generate_pdf_report
from modules.route_planner import run_full_planning_pipeline

STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


class SettingsPayload(BaseModel):
    vehicle_id: str = Field(min_length=1)
    max_capacity: float = Field(gt=0, le=1000)
    starting_depot: str = Field(min_length=1)
    knapsack_objective: str = "priority_then_value"
    graph_mode: str = "knn"
    knn_k: int = Field(default=4, ge=1, le=20)
    return_to_depot: bool = True


class ParcelPayload(BaseModel):
    parcel_id: str
    parcel_name: str
    destination: str
    weight: float
    deadline: int
    priority: int
    value: float
    status: str = "Pending"


class LocationPayload(BaseModel):
    location_id: str
    location_name: str
    x: float
    y: float
    is_depot: bool = False


class BenchmarkRunPayload(BaseModel):
    trials: int = Field(default=BENCHMARK_TRIALS, ge=1, le=20)
    capacity: float = Field(default=40.0, gt=0, le=500)


class AppStateStore:
    """Thread-safe in-memory state container initialized from default CSV/JSON files."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.locations: List[DeliveryLocation] = []
        self.parcels: List[Parcel] = []
        self.settings: Dict[str, Any] = {}
        self.reset_defaults()

    def reset_defaults(self) -> None:
        self.locations = load_locations_csv(DEFAULT_LOCATIONS_FILE)
        valid_dests = {loc.location_name for loc in self.locations}
        self.parcels = load_parcels_csv(DEFAULT_PARCELS_FILE, valid_destinations=valid_dests)
        cfg = load_config_json(DEFAULT_CONFIG_FILE) if DEFAULT_CONFIG_FILE.exists() else {}
        self.settings = {
            "vehicle_id": cfg.get("vehicle_id", DEFAULT_VEHICLE_ID),
            "max_capacity": float(cfg.get("max_capacity", DEFAULT_MAX_CAPACITY_KG)),
            "starting_depot": cfg.get("starting_depot", DEFAULT_DEPOT_NAME),
            "knapsack_objective": cfg.get("knapsack_objective", "priority_then_value"),
            "graph_mode": cfg.get("graph_mode", DEFAULT_GRAPH_MODE),
            "knn_k": int(cfg.get("knn_k", DEFAULT_KNN_K)),
            "return_to_depot": bool(cfg.get("return_to_depot", True)),
        }

    def compute_plan(self) -> DeliveryPlan:
        return run_full_planning_pipeline(
            parcels=self.parcels,
            locations=self.locations,
            vehicle_id=self.settings["vehicle_id"],
            max_capacity=float(self.settings["max_capacity"]),
            starting_depot=self.settings["starting_depot"],
            knapsack_objective=self.settings["knapsack_objective"],
            graph_mode=self.settings["graph_mode"],
            knn_k=int(self.settings["knn_k"]),
            return_to_depot=bool(self.settings["return_to_depot"]),
        )


store = AppStateStore()
app = FastAPI(title="CourierIQ Web API", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/charts", StaticFiles(directory=str(CHARTS_DIR)), name="charts")


def _serialize_plan(plan: DeliveryPlan) -> Dict[str, Any]:
    """Convert DeliveryPlan into a clean JSON-serializable response payload."""
    kr = plan.knapsack
    dp = kr.dp_table
    col_count = len(dp[0]) if dp else 0
    step = max(1, col_count // 28) if col_count > 0 else 1
    col_indices = list(range(0, col_count, step))
    if col_count > 0 and (col_count - 1) not in col_indices:
        col_indices.append(col_count - 1)

    row_labels = ["0 (Empty)"] + [f"{p.parcel_id} ({p.weight}kg)" for p in plan.sorting.sorted_parcels]
    col_labels = [f"{c / kr.scale:.1f}kg" for c in col_indices]
    dp_sampled = [[round(row[c], 2) for c in col_indices] for row in dp]

    edges: List[Dict[str, Any]] = []
    seen = set()
    for u, nbrs in plan.graph.items():
        for v, w in nbrs.items():
            pair = tuple(sorted((u, v)))
            if pair not in seen:
                seen.add(pair)
                edges.append({"from": pair[0], "to": pair[1], "weight": round(w, 4)})

    dijkstra_table = []
    for node, dist in sorted(plan.dijkstra.distances.items(), key=lambda kv: kv[1]):
        path = plan.dijkstra.paths[node]
        dijkstra_table.append(
            {
                "destination": node,
                "distance": round(dist, 4) if dist < float("inf") else None,
                "hops": max(0, len(path) - 1),
                "path": path,
            }
        )

    return {
        "vehicle": {
            "vehicle_id": plan.vehicle.vehicle_id,
            "max_capacity": plan.vehicle.max_capacity,
            "current_load": plan.vehicle.current_load,
            "remaining_capacity": plan.vehicle.remaining_capacity,
            "utilization_pct": plan.vehicle.utilization_pct,
            "starting_depot": plan.vehicle.starting_depot,
        },
        "sorting": {
            "algorithm_name": plan.sorting.algorithm_name,
            "execution_time_ms": round(plan.sorting.execution_time_ms, 4),
            "comparisons": plan.sorting.comparisons,
            "time_complexity": plan.sorting.time_complexity,
            "space_complexity": plan.sorting.space_complexity,
            "original_parcels": [p.to_dict() for p in plan.sorting.original_parcels],
            "sorted_parcels": [p.to_dict() for p in plan.sorting.sorted_parcels],
        },
        "knapsack": {
            "selected_parcels": [p.to_dict() for p in kr.selected_parcels],
            "rejected_parcels": [p.to_dict() for p in kr.rejected_parcels],
            "total_weight": kr.total_weight,
            "total_priority": kr.total_priority,
            "total_value": kr.total_value,
            "capacity": kr.capacity,
            "scale": kr.scale,
            "objective": kr.objective,
            "objective_label": OBJECTIVE_LABELS[kr.objective],
            "execution_time_ms": round(kr.execution_time_ms, 4),
            "table_shape": [len(dp), col_count],
            "dp_row_labels": row_labels,
            "dp_col_labels": col_labels,
            "dp_matrix": dp_sampled,
            "backtrack_steps": kr.backtrack_steps,
        },
        "graph": {
            "mode": plan.graph_mode,
            "build_time_ms": round(plan.graph_time_ms, 4),
            "stats": graph_statistics(plan.graph),
            "edges": edges,
        },
        "dijkstra": {
            "start_node": plan.dijkstra.start_node,
            "execution_time_ms": round(plan.dijkstra.execution_time_ms, 4),
            "distances": {
                k: (round(v, 4) if v < float("inf") else None)
                for k, v in plan.dijkstra.distances.items()
            },
            "paths": plan.dijkstra.paths,
            "table": dijkstra_table,
            "steps": plan.dijkstra.steps,
        },
        "tsp": {
            "depot": plan.tsp.depot,
            "visit_order": plan.tsp.visit_order,
            "total_distance": plan.tsp.total_distance,
            "returned_to_depot": plan.tsp.returned_to_depot,
            "execution_time_ms": round(plan.tsp.execution_time_ms, 4),
            "segments": [
                {
                    "step": s.step,
                    "from_node": s.from_node,
                    "to_node": s.to_node,
                    "distance": s.distance,
                    "cumulative_distance": s.cumulative_distance,
                    "via_path": s.via_path,
                }
                for s in plan.tsp.segments
            ],
        },
        "target_destinations": plan.target_destinations,
        "total_execution_time_ms": round(plan.total_execution_time_ms, 4),
    }


def _state_response() -> Dict[str, Any]:
    plan = store.compute_plan()
    return {
        "settings": dict(store.settings),
        "objectives": OBJECTIVE_LABELS,
        "parcels": [p.to_dict() for p in store.parcels],
        "locations": [l.to_dict() for l in store.locations],
        "plan": _serialize_plan(plan),
    }


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_file = STATIC_DIR / "index.html"
    if not html_file.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return HTMLResponse(content=html_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "CourierIQ Web"}


@app.get("/api/state")
def get_state() -> Dict[str, Any]:
    with store.lock:
        try:
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/settings")
def update_settings(payload: SettingsPayload) -> Dict[str, Any]:
    with store.lock:
        old = dict(store.settings)
        store.settings = payload.model_dump()
        try:
            return _state_response()
        except ValueError as exc:
            store.settings = old
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/reset")
def reset_data() -> Dict[str, Any]:
    with store.lock:
        store.reset_defaults()
        return _state_response()


@app.post("/api/parcels")
def create_parcel(payload: ParcelPayload) -> Dict[str, Any]:
    with store.lock:
        valid_dests = {l.location_name for l in store.locations}
        try:
            parcel = validate_parcel_fields(
                payload.parcel_id,
                payload.parcel_name,
                payload.destination,
                payload.weight,
                payload.deadline,
                payload.priority,
                payload.value,
                payload.status,
                valid_destinations=valid_dests,
            )
            store.parcels = add_parcel(store.parcels, parcel)
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/parcels/{parcel_id}")
def edit_parcel(parcel_id: str, payload: ParcelPayload) -> Dict[str, Any]:
    with store.lock:
        valid_dests = {l.location_name for l in store.locations}
        try:
            updated = validate_parcel_fields(
                parcel_id,
                payload.parcel_name,
                payload.destination,
                payload.weight,
                payload.deadline,
                payload.priority,
                payload.value,
                payload.status,
                valid_destinations=valid_dests,
            )
            store.parcels = update_parcel(store.parcels, updated)
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/parcels/{parcel_id}")
def remove_parcel(parcel_id: str) -> Dict[str, Any]:
    with store.lock:
        if len(store.parcels) <= 1:
            raise HTTPException(status_code=400, detail="At least 1 parcel must remain in the batch.")
        try:
            store.parcels = delete_parcel(store.parcels, parcel_id)
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/parcels/import")
async def import_parcels_csv_endpoint(file: UploadFile = File(...)) -> Dict[str, Any]:
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Uploaded file must be UTF-8 encoded CSV.") from exc

    with store.lock:
        valid_dests = {l.location_name for l in store.locations}
        try:
            imported = parse_parcels_csv(text, valid_destinations=valid_dests)
            store.parcels = imported
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/parcels/export")
def export_parcels_csv_endpoint() -> Response:
    with store.lock:
        csv_text = export_parcels_csv(store.parcels)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=parcels_export.csv"},
    )


@app.post("/api/locations")
def create_location(payload: LocationPayload) -> Dict[str, Any]:
    with store.lock:
        try:
            new_loc = validate_location_fields(
                payload.location_id, payload.location_name, payload.x, payload.y, payload.is_depot
            )
            if any(
                l.location_id == new_loc.location_id or l.location_name == new_loc.location_name
                for l in store.locations
            ):
                raise ValueError("Location ID and Location Name must be unique.")
            store.locations = [*store.locations, new_loc]
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/locations/{location_name}")
def remove_location(location_name: str) -> Dict[str, Any]:
    with store.lock:
        if location_name == store.settings["starting_depot"]:
            raise HTTPException(status_code=400, detail="Cannot delete the active starting depot.")
        in_use = [p.parcel_id for p in store.parcels if p.destination == location_name]
        if in_use:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete '{location_name}'; referenced by parcels: {', '.join(in_use)}.",
            )
        remaining = [l for l in store.locations if l.location_name != location_name]
        if len(remaining) == len(store.locations):
            raise HTTPException(status_code=404, detail=f"Location '{location_name}' not found.")
        if len(remaining) < 2:
            raise HTTPException(status_code=400, detail="At least 2 delivery locations must remain.")
        store.locations = remaining
        return _state_response()


@app.post("/api/locations/import")
async def import_locations_csv_endpoint(file: UploadFile = File(...)) -> Dict[str, Any]:
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Uploaded file must be UTF-8 encoded CSV.") from exc

    with store.lock:
        try:
            locs = parse_locations_csv(text)
            store.locations = locs
            loc_names = {l.location_name for l in locs}
            if store.settings["starting_depot"] not in loc_names:
                depot_loc = next((l for l in locs if l.is_depot), locs[0])
                store.settings["starting_depot"] = depot_loc.location_name
            return _state_response()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/locations/export")
def export_locations_csv_endpoint() -> Response:
    with store.lock:
        csv_text = export_locations_csv(store.locations)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=locations_export.csv"},
    )


@app.get("/api/plan/export")
def export_plan_json_endpoint() -> Response:
    with store.lock:
        plan = store.compute_plan()
        json_text = export_plan_json(plan)
    return Response(
        content=json_text,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=courieriq_delivery_plan.json"},
    )


@app.get("/api/benchmarks")
def get_benchmarks() -> Dict[str, Any]:
    if not PERFORMANCE_RESULTS_FILE.exists() or not LOCATION_BENCHMARK_FILE.exists():
        p_df = run_parcel_benchmarks(save_csv=True)
        l_df = run_location_benchmarks(save_csv=True)
        generate_performance_charts(p_df, l_df, charts_dir=CHARTS_DIR)
    else:
        p_df = pd.read_csv(PERFORMANCE_RESULTS_FILE)
        l_df = pd.read_csv(LOCATION_BENCHMARK_FILE)

    return {
        "parcel_benchmarks": p_df.to_dict(orient="records"),
        "location_benchmarks": l_df.to_dict(orient="records"),
        "complexity_summary": COMPLEXITY_SUMMARY,
        "optimization_strategies": OPTIMIZATION_STRATEGIES,
    }


@app.post("/api/benchmarks/run")
def run_benchmarks_endpoint(payload: BenchmarkRunPayload) -> Dict[str, Any]:
    with store.lock:
        mode = store.settings["graph_mode"]
    p_df = run_parcel_benchmarks(
        sizes=list(BENCHMARK_PARCEL_SIZES),
        capacity=float(payload.capacity),
        trials=int(payload.trials),
        graph_mode=mode,
        save_csv=True,
    )
    l_df = run_location_benchmarks(
        location_counts=list(BENCHMARK_LOCATION_SIZES),
        capacity=float(payload.capacity),
        trials=int(payload.trials),
        graph_mode=mode,
        save_csv=True,
    )
    generate_performance_charts(p_df, l_df, charts_dir=CHARTS_DIR)
    return {
        "parcel_benchmarks": p_df.to_dict(orient="records"),
        "location_benchmarks": l_df.to_dict(orient="records"),
        "complexity_summary": COMPLEXITY_SUMMARY,
        "optimization_strategies": OPTIMIZATION_STRATEGIES,
    }


@app.get("/api/benchmarks/csv")
def download_benchmark_csv() -> FileResponse:
    if not PERFORMANCE_RESULTS_FILE.exists():
        run_parcel_benchmarks(save_csv=True)
    return FileResponse(
        path=str(PERFORMANCE_RESULTS_FILE),
        media_type="text/csv",
        filename="performance_results.csv",
    )


@app.get("/api/documentation")
def get_documentation() -> Dict[str, Any]:
    with store.lock:
        plan = store.compute_plan()
        generate_documentation_diagrams(store.locations, plan, charts_dir=CHARTS_DIR)

    return {
        "problem_design": PHASE1_PROBLEM_DESIGN,
        "pseudocode": PSEUDOCODE_BLOCKS,
        "complexity_summary": COMPLEXITY_SUMMARY,
        "optimization_strategies": OPTIMIZATION_STRATEGIES,
        "advantages": ADVANTAGES,
        "limitations": LIMITATIONS,
        "future_improvements": FUTURE_IMPROVEMENTS,
        "references": REFERENCES,
        "diagrams": {
            "architecture": "/charts/architecture_diagram.png",
            "flowchart": "/charts/flowchart_diagram.png",
            "route_snapshot": "/charts/sample_route_snapshot.png",
        },
        "pdf_ready": PDF_REPORT_FILE.exists(),
    }


@app.post("/api/report/generate")
def generate_report_endpoint() -> Dict[str, Any]:
    with store.lock:
        plan = store.compute_plan()
        parcels = list(store.parcels)
        locations = list(store.locations)

    p_df = (
        pd.read_csv(PERFORMANCE_RESULTS_FILE)
        if PERFORMANCE_RESULTS_FILE.exists()
        else run_parcel_benchmarks(save_csv=True)
    )
    l_df = (
        pd.read_csv(LOCATION_BENCHMARK_FILE)
        if LOCATION_BENCHMARK_FILE.exists()
        else run_location_benchmarks(save_csv=True)
    )
    pdf_path = generate_pdf_report(parcels, locations, plan, p_df, l_df)
    return {"status": "ok", "filename": pdf_path.name, "download_url": "/api/report/download"}


@app.get("/api/report/download")
def download_report_endpoint() -> FileResponse:
    if not PDF_REPORT_FILE.exists():
        generate_report_endpoint()
    return FileResponse(
        path=str(PDF_REPORT_FILE),
        media_type="application/pdf",
        filename="CourierIQ_Project_Report.pdf",
    )
