"""CLI utility to run the full CourierIQ pipeline, benchmarks, charts, and PDF report."""
from __future__ import annotations

import argparse

from config import (
    BENCHMARK_LOCATION_SIZES,
    BENCHMARK_PARCEL_SIZES,
    BENCHMARK_TRIALS,
    CHARTS_DIR,
    DEFAULT_DEPOT_NAME,
    DEFAULT_LOCATIONS_FILE,
    DEFAULT_MAX_CAPACITY_KG,
    DEFAULT_PARCELS_FILE,
    DEFAULT_VEHICLE_ID,
    LOCATION_BENCHMARK_FILE,
    PDF_REPORT_FILE,
    PERFORMANCE_RESULTS_FILE,
)
from modules.parcel_manager import load_locations_csv, load_parcels_csv
from modules.performance import (
    generate_performance_charts,
    run_location_benchmarks,
    run_parcel_benchmarks,
)
from modules.report_generator import generate_pdf_report
from modules.route_planner import run_full_planning_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="CourierIQ CLI Runner & Benchmark Suite")
    parser.add_argument("--capacity", type=float, default=DEFAULT_MAX_CAPACITY_KG, help="Vehicle capacity in kg")
    parser.add_argument("--depot", type=str, default=DEFAULT_DEPOT_NAME, help="Starting depot name")
    parser.add_argument("--trials", type=int, default=BENCHMARK_TRIALS, help="Benchmark trials per size")
    parser.add_argument("--skip-benchmarks", action="store_true", help="Skip benchmark suite")
    args = parser.parse_args()

    locations = load_locations_csv(DEFAULT_LOCATIONS_FILE)
    parcels = load_parcels_csv(DEFAULT_PARCELS_FILE, valid_destinations={l.location_name for l in locations})

    plan = run_full_planning_pipeline(
        parcels=parcels,
        locations=locations,
        vehicle_id=DEFAULT_VEHICLE_ID,
        max_capacity=args.capacity,
        starting_depot=args.depot,
    )

    print("=== CourierIQ Delivery Plan Summary ===")
    print(f"Vehicle       : {plan.vehicle.vehicle_id} (Capacity: {plan.vehicle.max_capacity:.1f} kg)")
    print(f"Parcels       : {len(plan.knapsack.selected_parcels)} selected / {len(plan.knapsack.rejected_parcels)} rejected")
    print(f"Total Weight  : {plan.vehicle.current_load:.1f} kg ({plan.vehicle.utilization_pct:.1f}%)")
    print(f"Total Priority: {plan.knapsack.total_priority} | Total Value: {plan.knapsack.total_value:,.2f}")
    print(f"TSP Route     : {' -> '.join(plan.tsp.visit_order)}")
    print(f"Route Distance: {plan.tsp.total_distance:.2f} units")
    print(f"Runtime       : {plan.total_execution_time_ms:.4f} ms")

    if not args.skip_benchmarks:
        print("\nRunning empirical benchmarks (10, 50, 100, 250, 500 parcels)...")
        parcel_df = run_parcel_benchmarks(
            sizes=list(BENCHMARK_PARCEL_SIZES),
            trials=args.trials,
            save_csv=True,
            output_path=PERFORMANCE_RESULTS_FILE,
        )
        location_df = run_location_benchmarks(
            location_counts=list(BENCHMARK_LOCATION_SIZES),
            trials=args.trials,
            save_csv=True,
            output_path=LOCATION_BENCHMARK_FILE,
        )
        generate_performance_charts(parcel_df, location_df, charts_dir=CHARTS_DIR)
        pdf_path = generate_pdf_report(parcels, locations, plan, parcel_df, location_df, output_path=PDF_REPORT_FILE)
        print("\n=== Parcel Benchmark Results (ms) ===")
        print(parcel_df.to_string(index=False))
        print("\n=== Location Benchmark Results (ms) ===")
        print(location_df.to_string(index=False))
        print(f"\nPDF Report saved to: {pdf_path}")


if __name__ == "__main__":
    main()
