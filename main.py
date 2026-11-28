"""
CLI Entry Point for the Intelligent Courier Planning System Capstone.

Runs:
    --demo       Execute the curated case study (Phases 1-3) and save output trace & route map.
    --benchmark  Execute Phase 4 multi-scale performance benchmarks and generate charts.
    --all        Execute both demo and benchmark (default when no flags are passed).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from courier_planner.benchmarks import (
    format_benchmark_summary,
    generate_route_map,
    generate_runtime_chart,
    run_scalability_benchmarks,
    save_benchmark_csv,
)
from courier_planner.datasets import create_sample_dataset
from courier_planner.planner import CourierPlanningSystem, format_pipeline_report


def run_demo(
    output_dir: Path,
    capacity_override: int | None = None,
    sort_mode: str = "deadline_then_priority",
) -> None:
    """Run Phases 1-3 on the curated sample dataset and save trace + route map."""
    graph, depot, parcels, default_capacity = create_sample_dataset()
    capacity = capacity_override if capacity_override is not None else default_capacity

    system = CourierPlanningSystem(graph=graph, depot=depot)
    result = system.plan_trip(
        parcels=parcels,
        capacity=capacity,
        sort_mode=sort_mode,
        keep_dp_table=True,
    )

    report_text = format_pipeline_report(graph=graph, result=result, include_dp_table=True)
    print(report_text)

    output_dir.mkdir(parents=True, exist_ok=True)
    trace_path = output_dir / "demo_trace.txt"
    trace_path.write_text(report_text, encoding="utf-8")

    route_map_path = output_dir / "route_map.png"
    generate_route_map(graph=graph, route_plan=result.route_plan, output_path=route_map_path)
    print(f"\nSaved demo trace to: {trace_path}")
    print(f"Saved route map to:  {route_map_path}")


def run_benchmark(output_dir: Path) -> None:
    """Run Phase 4 multi-scale benchmarks and save CSV, summary, and runtime chart."""
    records, sort_cmp = run_scalability_benchmarks()
    summary_text = format_benchmark_summary(records, sort_cmp)
    print("\n" + summary_text)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "benchmark_results.csv"
    save_benchmark_csv(records, csv_path)

    summary_path = output_dir / "benchmark_summary.txt"
    summary_path.write_text(summary_text, encoding="utf-8")

    chart_path = output_dir / "runtime_chart.png"
    generate_runtime_chart(records, sort_cmp, chart_path)
    print(f"\nSaved benchmark CSV to:     {csv_path}")
    print(f"Saved benchmark summary to: {summary_path}")
    print(f"Saved runtime chart to:     {chart_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Intelligent Courier Planning System (Capstone Prototype)"
    )
    parser.add_argument("--demo", action="store_true", help="Run curated Phases 1-3 demo")
    parser.add_argument("--benchmark", action="store_true", help="Run Phase 4 scalability benchmarks")
    parser.add_argument("--all", action="store_true", help="Run both demo and benchmarks")
    parser.add_argument("--capacity", type=int, default=None, help="Override vehicle capacity (kg)")
    parser.add_argument(
        "--sort-by",
        choices=["deadline_then_priority", "priority_then_deadline"],
        default="deadline_then_priority",
        help="Parcel prioritization rule",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory for generated traces, CSVs, and charts",
    )

    args = parser.parse_args()
    run_both = args.all or (not args.demo and not args.benchmark)

    if run_both or args.demo:
        run_demo(args.output_dir, capacity_override=args.capacity, sort_mode=args.sort_by)
    if run_both or args.benchmark:
        run_benchmark(args.output_dir)


if __name__ == "__main__":
    main()
