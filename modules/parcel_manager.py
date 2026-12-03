"""Parcel & Delivery Location CSV/JSON I/O, CRUD operations, and strict input validation."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config import VALID_STATUSES
from modules.models import DeliveryLocation, DeliveryPlan, Parcel


def validate_parcel_fields(
    parcel_id: str,
    parcel_name: str,
    destination: str,
    weight: Any,
    deadline: Any,
    priority: Any,
    value: Any,
    status: str = "Pending",
    valid_destinations: Optional[set[str]] = None,
) -> Parcel:
    """Validate and coerce parcel fields into a Parcel object, raising clear errors."""
    pid = str(parcel_id).strip()
    pname = str(parcel_name).strip()
    dest = str(destination).strip()
    st = str(status).strip() or "Pending"

    if not pid:
        raise ValueError("Parcel ID cannot be empty.")
    if not pname:
        raise ValueError(f"Parcel '{pid}': Parcel name cannot be empty.")
    if not dest:
        raise ValueError(f"Parcel '{pid}': Destination cannot be empty.")
    if valid_destinations is not None and dest not in valid_destinations:
        raise ValueError(
            f"Parcel '{pid}': Destination '{dest}' does not exist in delivery locations."
        )

    try:
        w = float(weight)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parcel '{pid}': Weight must be a valid number (got '{weight}').") from exc
    if w <= 0 or w > 10000:
        raise ValueError(f"Parcel '{pid}': Weight must be greater than 0 kg (got {w}).")

    try:
        dl = int(deadline)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parcel '{pid}': Deadline must be a whole number (got '{deadline}').") from exc
    if dl < 1:
        raise ValueError(f"Parcel '{pid}': Deadline must be at least 1 (got {dl}).")

    try:
        prio = int(priority)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parcel '{pid}': Priority must be an integer 1-5 (got '{priority}').") from exc
    if prio < 1 or prio > 5:
        raise ValueError(f"Parcel '{pid}': Priority must be between 1 and 5 (got {prio}).")

    try:
        val = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parcel '{pid}': Value must be numeric (got '{value}').") from exc
    if val < 0:
        raise ValueError(f"Parcel '{pid}': Value cannot be negative (got {val}).")

    if st not in VALID_STATUSES:
        raise ValueError(
            f"Parcel '{pid}': Status '{st}' is invalid. Allowed: {', '.join(VALID_STATUSES)}."
        )

    return Parcel(
        parcel_id=pid,
        parcel_name=pname,
        destination=dest,
        weight=round(w, 2),
        deadline=dl,
        priority=prio,
        value=round(val, 2),
        status=st,
    )


def validate_location_fields(
    location_id: str,
    location_name: str,
    x: Any,
    y: Any,
    is_depot: Any = False,
) -> DeliveryLocation:
    """Validate and coerce delivery location fields into a DeliveryLocation object."""
    lid = str(location_id).strip()
    lname = str(location_name).strip()
    if not lid:
        raise ValueError("Location ID cannot be empty.")
    if not lname:
        raise ValueError(f"Location '{lid}': Location name cannot be empty.")

    try:
        fx = float(x)
        fy = float(y)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Location '{lname}': X and Y coordinates must be numeric.") from exc

    if isinstance(is_depot, bool):
        depot_flag = is_depot
    else:
        depot_flag = str(is_depot).strip().lower() in ("true", "1", "yes", "y")

    return DeliveryLocation(
        location_id=lid,
        location_name=lname,
        x=round(fx, 2),
        y=round(fy, 2),
        is_depot=depot_flag,
    )


def parse_parcels_csv(
    csv_text: str,
    valid_destinations: Optional[set[str]] = None,
) -> List[Parcel]:
    """Parse and validate parcels from CSV text."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required = {"parcel_id", "parcel_name", "destination", "weight", "deadline", "priority", "value"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        missing = sorted(required - set(reader.fieldnames or []))
        raise ValueError(f"Parcels CSV is missing required columns: {', '.join(missing)}")

    parcels: List[Parcel] = []
    seen_ids: set[str] = set()
    for row_num, row in enumerate(reader, start=2):
        parcel = validate_parcel_fields(
            parcel_id=row.get("parcel_id", ""),
            parcel_name=row.get("parcel_name", ""),
            destination=row.get("destination", ""),
            weight=row.get("weight", ""),
            deadline=row.get("deadline", ""),
            priority=row.get("priority", ""),
            value=row.get("value", ""),
            status=row.get("status", "Pending") or "Pending",
            valid_destinations=valid_destinations,
        )
        if parcel.parcel_id in seen_ids:
            raise ValueError(f"Duplicate Parcel ID '{parcel.parcel_id}' found at CSV row {row_num}.")
        seen_ids.add(parcel.parcel_id)
        parcels.append(parcel)

    if not parcels:
        raise ValueError("Parcels CSV contains no parcel rows.")
    return parcels


def load_parcels_csv(
    path: Path,
    valid_destinations: Optional[set[str]] = None,
) -> List[Parcel]:
    """Load parcels from a CSV file on disk."""
    text = Path(path).read_text(encoding="utf-8")
    return parse_parcels_csv(text, valid_destinations=valid_destinations)


def export_parcels_csv(parcels: List[Parcel]) -> str:
    """Serialize parcels list to a CSV string."""
    output = io.StringIO()
    fieldnames = [
        "parcel_id",
        "parcel_name",
        "destination",
        "weight",
        "deadline",
        "priority",
        "value",
        "status",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for p in parcels:
        writer.writerow(p.to_dict())
    return output.getvalue()


def save_parcels_csv(parcels: List[Parcel], path: Path) -> None:
    """Write parcels list to disk as CSV."""
    Path(path).write_text(export_parcels_csv(parcels), encoding="utf-8")


def parse_locations_csv(csv_text: str) -> List[DeliveryLocation]:
    """Parse and validate delivery locations from CSV text."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required = {"location_id", "location_name", "x", "y"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        missing = sorted(required - set(reader.fieldnames or []))
        raise ValueError(f"Locations CSV is missing required columns: {', '.join(missing)}")

    locations: List[DeliveryLocation] = []
    seen_ids: set[str] = set()
    seen_names: set[str] = set()

    for row_num, row in enumerate(reader, start=2):
        loc = validate_location_fields(
            location_id=row.get("location_id", ""),
            location_name=row.get("location_name", ""),
            x=row.get("x", ""),
            y=row.get("y", ""),
            is_depot=row.get("is_depot", "false"),
        )
        if loc.location_id in seen_ids:
            raise ValueError(f"Duplicate Location ID '{loc.location_id}' at row {row_num}.")
        if loc.location_name in seen_names:
            raise ValueError(f"Duplicate Location name '{loc.location_name}' at row {row_num}.")
        seen_ids.add(loc.location_id)
        seen_names.add(loc.location_name)
        locations.append(loc)

    if len(locations) < 2:
        raise ValueError("At least 2 locations (a depot and 1 delivery location) are required.")
    return locations


def load_locations_csv(path: Path) -> List[DeliveryLocation]:
    """Load delivery locations from a CSV file on disk."""
    text = Path(path).read_text(encoding="utf-8")
    return parse_locations_csv(text)


def export_locations_csv(locations: List[DeliveryLocation]) -> str:
    """Serialize delivery locations to a CSV string."""
    output = io.StringIO()
    fieldnames = ["location_id", "location_name", "x", "y", "is_depot"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for loc in locations:
        row = loc.to_dict()
        row["is_depot"] = "true" if loc.is_depot else "false"
        writer.writerow(row)
    return output.getvalue()


def save_locations_csv(locations: List[DeliveryLocation], path: Path) -> None:
    """Write delivery locations to disk as CSV."""
    Path(path).write_text(export_locations_csv(locations), encoding="utf-8")


def add_parcel(parcels: List[Parcel], new_parcel: Parcel) -> List[Parcel]:
    """Add a parcel after checking ID uniqueness."""
    if any(p.parcel_id == new_parcel.parcel_id for p in parcels):
        raise ValueError(f"Parcel ID '{new_parcel.parcel_id}' already exists.")
    return [*parcels, new_parcel]


def update_parcel(parcels: List[Parcel], updated: Parcel) -> List[Parcel]:
    """Replace an existing parcel matching `updated.parcel_id`."""
    found = False
    result: List[Parcel] = []
    for p in parcels:
        if p.parcel_id == updated.parcel_id:
            result.append(updated)
            found = True
        else:
            result.append(p)
    if not found:
        raise ValueError(f"Parcel ID '{updated.parcel_id}' was not found for editing.")
    return result


def delete_parcel(parcels: List[Parcel], parcel_id: str) -> List[Parcel]:
    """Remove a parcel by ID."""
    remaining = [p for p in parcels if p.parcel_id != parcel_id]
    if len(remaining) == len(parcels):
        raise ValueError(f"Parcel ID '{parcel_id}' does not exist.")
    return remaining


def filter_parcels(
    parcels: List[Parcel],
    search_query: str = "",
    destinations: Optional[List[str]] = None,
    priorities: Optional[List[int]] = None,
    max_deadline: Optional[int] = None,
    statuses: Optional[List[str]] = None,
) -> List[Parcel]:
    """Filter parcels by text search, destination, priority, deadline, and status."""
    query = search_query.strip().lower()
    results: List[Parcel] = []
    for p in parcels:
        if query and query not in p.parcel_id.lower() and query not in p.parcel_name.lower() and query not in p.destination.lower():
            continue
        if destinations and p.destination not in destinations:
            continue
        if priorities and p.priority not in priorities:
            continue
        if max_deadline is not None and p.deadline > max_deadline:
            continue
        if statuses and p.status not in statuses:
            continue
        results.append(p)
    return results


def export_plan_json(plan: DeliveryPlan) -> str:
    """Serialize a full DeliveryPlan summary into formatted JSON."""
    payload: Dict[str, Any] = {
        "vehicle": {
            "vehicle_id": plan.vehicle.vehicle_id,
            "max_capacity_kg": plan.vehicle.max_capacity,
            "current_load_kg": plan.vehicle.current_load,
            "utilization_pct": plan.vehicle.utilization_pct,
            "starting_depot": plan.vehicle.starting_depot,
        },
        "summary": {
            "total_parcels": len(plan.sorting.original_parcels),
            "selected_parcels": len(plan.knapsack.selected_parcels),
            "rejected_parcels": len(plan.knapsack.rejected_parcels),
            "total_priority": plan.knapsack.total_priority,
            "total_value": plan.knapsack.total_value,
            "route_distance": plan.tsp.total_distance,
            "total_execution_time_ms": round(plan.total_execution_time_ms, 4),
        },
        "selected_parcels": [p.to_dict() for p in plan.knapsack.selected_parcels],
        "rejected_parcels": [p.to_dict() for p in plan.knapsack.rejected_parcels],
        "tsp_route": plan.tsp.visit_order,
        "route_segments": [
            {
                "step": seg.step,
                "from": seg.from_node,
                "to": seg.to_node,
                "distance": seg.distance,
                "cumulative_distance": seg.cumulative_distance,
                "via_path": seg.via_path,
            }
            for seg in plan.tsp.segments
        ],
    }
    return json.dumps(payload, indent=2)


def load_config_json(path: Path) -> Dict[str, Any]:
    """Load saved JSON configuration."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
