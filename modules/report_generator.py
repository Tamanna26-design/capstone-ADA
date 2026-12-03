"""Phase 5: Automated Academic PDF Report Generator using ReportLab."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import CHARTS_DIR, PDF_REPORT_FILE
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
from modules.performance import generate_documentation_diagrams, generate_performance_charts


def _styled_table(data: List[List[str]], col_widths=None) -> Table:
    """Create a consistently styled academic report table."""
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#0f172a")),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def generate_pdf_report(
    parcels: List[Parcel],
    locations: List[DeliveryLocation],
    plan: DeliveryPlan,
    parcel_bench_df: pd.DataFrame,
    location_bench_df: pd.DataFrame,
    output_path: Path = PDF_REPORT_FILE,
    charts_dir: Path = CHARTS_DIR,
) -> Path:
    """
    Generate the complete Phase 5 CourierIQ Capstone PDF report containing all
    19 required sections, benchmark tables, charts, pseudocode, and outputs.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    perf_charts = generate_performance_charts(parcel_bench_df, location_bench_df, charts_dir=charts_dir)
    doc_diagrams = generate_documentation_diagrams(locations, plan, charts_dir=charts_dir)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CourierTitle",
        parent=styles["Title"],
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=10,
    )
    subtitle_style = ParagraphStyle(
        "CourierSub",
        parent=styles["Normal"],
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#0284c7"),
        spaceAfter=14,
    )
    h1 = ParagraphStyle(
        "CourierH1",
        parent=styles["Heading1"],
        fontSize=13.5,
        leading=17,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "CourierBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
    )
    code_style = ParagraphStyle(
        "CourierCode",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=7.5,
        leading=9.5,
        backColor=colors.HexColor("#f1f5f9"),
        borderPadding=6,
        spaceAfter=8,
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="CourierIQ - Intelligent Courier Planning & Optimization System",
        author="BCA Capstone Project",
    )

    story = []

    # Cover Header
    story.append(Paragraph("CourierIQ: Intelligent Courier Planning & Optimization System", title_style))
    story.append(
        Paragraph(
            "BCA Capstone Project Report | Design and Analysis of Algorithms (DAA) | "
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            subtitle_style,
        )
    )
    story.append(Spacer(1, 6))

    # 1. Project Introduction
    story.append(Paragraph("1. Project Introduction", h1))
    story.append(
        Paragraph(
            "CourierIQ is a modular Python decision-support and route optimization platform built to demonstrate "
            "practical applications of Design and Analysis of Algorithms (DAA) in courier logistics. It integrates "
            "Merge Sort prioritization, 0/1 Knapsack Dynamic Programming, weighted graph modeling, Dijkstra's "
            "single-source shortest-path algorithm, and Nearest Neighbor TSP approximation inside a responsive "
            "dark-themed FastAPI + HTML/CSS/JS website.",
            body,
        )
    )

    # 2. Problem Statement
    story.append(Paragraph("2. Problem Statement", h1))
    story.append(Paragraph(str(PHASE1_PROBLEM_DESIGN["problem_statement"]), body))

    # 3. Objectives
    story.append(Paragraph("3. Objectives", h1))
    for obj in PHASE1_PROBLEM_DESIGN["objectives"]:
        story.append(Paragraph(f"&bull; {obj}", body))

    # 4. Technology Stack
    story.append(Paragraph("4. Technology Stack", h1))
    tech_rows = [
        ["Layer", "Technologies Used", "Role"],
        ["Backend & Algorithms", "Python 3.14, Pure-Python DAA Implementations", "Merge Sort, 0/1 Knapsack DP, Graph, Dijkstra, TSP"],
        ["Data & Numerics", "Pandas, NumPy, CSV, JSON", "Dataset validation, benchmark stats, DP/table transforms"],
        ["Web Backend & API", "FastAPI, Uvicorn, Pydantic", "REST API endpoints & static website serving"],
        ["Website Frontend", "HTML5, CSS3, JavaScript, Plotly.js", "Responsive dark web UI, interactive maps & charts"],
        ["Graph & Reporting", "NetworkX (utilities), Matplotlib, ReportLab", "Charts, diagrams, automated PDF report generation"],
        ["Testing & Profiling", "Pytest, HTTPX2, time.perf_counter()", "Algorithm/API verification & high-resolution timing"],
    ]
    story.append(_styled_table(tech_rows, col_widths=[1.5 * inch, 2.5 * inch, 3.0 * inch]))

    # 5. System Architecture
    story.append(Paragraph("5. System Architecture", h1))
    story.append(
        Paragraph(
            "CourierIQ follows a four-tier separation of concerns: Website Presentation (HTML/CSS/JS + Plotly.js + FastAPI), Application "
            "Orchestration (parcel_manager, route_planner, performance, report_generator), Core DAA Algorithms "
            "(isolated pure-Python implementations), and Data/Reporting Storage (CSV, JSON, PNG, PDF).",
            body,
        )
    )
    story.append(Image(str(doc_diagrams["architecture_diagram"]), width=6.9 * inch, height=3.15 * inch))

    story.append(PageBreak())

    # 6. Algorithm Explanations
    story.append(Paragraph("6. Algorithm Explanations", h1))
    for algo_title, reason in PHASE1_PROBLEM_DESIGN["algorithm_justifications"]:
        story.append(Paragraph(f"<b>{algo_title}:</b> {reason}", body))

    # 7. Pseudocode
    story.append(Paragraph("7. Pseudocode", h1))
    for name, code in PSEUDOCODE_BLOCKS.items():
        story.append(Paragraph(f"<b>{name}</b>", body))
        story.append(Preformatted(code, code_style))

    # 8. Flowchart
    story.append(Paragraph("8. System Workflow Flowchart", h1))
    story.append(Image(str(doc_diagrams["flowchart_diagram"]), width=7.0 * inch, height=1.8 * inch))

    # 9. Data Structures Used
    story.append(Paragraph("9. Data Structures Used", h1))
    ds_rows = [["Data Structure", "Purpose in CourierIQ"]]
    for ds_name, ds_desc in PHASE1_PROBLEM_DESIGN["data_structures"]:
        ds_rows.append([ds_name, ds_desc])
    story.append(_styled_table(ds_rows, col_widths=[2.4 * inch, 4.6 * inch]))

    # 10. Implementation Details
    story.append(Paragraph("10. Implementation Details", h1))
    story.append(
        Paragraph(
            "Weights in 0/1 Knapsack are discretized to 0.1 kg integer units (scale=10) using ceiling rounding for "
            "parcel weights and floor rounding for capacity, guaranteeing total selected load never exceeds vehicle "
            "capacity. Dijkstra uses a binary min-heap (heapq) without relying on NetworkX's shortest-path solver. "
            "Nearest Neighbor TSP uses Dijkstra shortest paths between unvisited delivery stops and returns to the depot.",
            body,
        )
    )

    story.append(PageBreak())

    # 11. Sample Input Datasets
    story.append(Paragraph("11. Sample Input Datasets", h1))
    story.append(
        Paragraph(
            f"Sample dataset comprises {len(parcels)} parcels and {len(locations)} locations "
            f"(including depot '{plan.vehicle.starting_depot}'). First 10 parcels shown below:",
            body,
        )
    )
    parcel_rows = [["ID", "Name", "Destination", "Wt (kg)", "Deadline", "Priority", "Value"]]
    for p in parcels[:10]:
        parcel_rows.append([p.parcel_id, p.parcel_name, p.destination, f"{p.weight:.1f}", str(p.deadline), str(p.priority), f"{p.value:.0f}"])
    story.append(_styled_table(parcel_rows, col_widths=[0.7 * inch, 1.75 * inch, 1.45 * inch, 0.7 * inch, 0.75 * inch, 0.75 * inch, 0.9 * inch]))
    story.append(Spacer(1, 8))

    loc_rows = [["Location ID", "Location Name", "X Coord", "Y Coord", "Role"]]
    for l in locations:
        loc_rows.append([l.location_id, l.location_name, f"{l.x:.1f}", f"{l.y:.1f}", "Depot" if l.is_depot else "Delivery"])
    story.append(_styled_table(loc_rows, col_widths=[1.0 * inch, 2.3 * inch, 1.1 * inch, 1.1 * inch, 1.5 * inch]))

    # 12. Output Visual Snapshots & Generated Plan
    story.append(Paragraph("12. Sample Output & Route Snapshot", h1))
    story.append(
        Paragraph(
            f"<b>Vehicle:</b> {plan.vehicle.vehicle_id} | <b>Capacity:</b> {plan.vehicle.max_capacity:.1f} kg | "
            f"<b>Load:</b> {plan.vehicle.current_load:.1f} kg ({plan.vehicle.utilization_pct:.1f}%) | "
            f"<b>Selected:</b> {len(plan.knapsack.selected_parcels)} / {len(parcels)} parcels | "
            f"<b>Total Priority:</b> {plan.knapsack.total_priority} | "
            f"<b>Total Route Distance:</b> {plan.tsp.total_distance:.2f} units",
            body,
        )
    )
    story.append(Paragraph(f"<b>Delivery Tour:</b> {' -> '.join(plan.tsp.visit_order)}", body))
    story.append(Image(str(doc_diagrams["sample_route_snapshot"]), width=6.2 * inch, height=4.0 * inch))

    story.append(PageBreak())

    # 13. Algorithm Complexity Analysis
    story.append(Paragraph("13. Algorithm Complexity Analysis", h1))
    comp_rows = [["Algorithm", "Best", "Average", "Worst", "Space", "Notes"]]
    for item in COMPLEXITY_SUMMARY:
        comp_rows.append([item["Algorithm"], item["Best"], item["Average"], item["Worst"], item["Space"], item["Notes"]])
    story.append(_styled_table(comp_rows, col_widths=[1.55 * inch, 0.8 * inch, 0.85 * inch, 0.9 * inch, 0.75 * inch, 2.15 * inch]))

    # 14. Performance Testing Results
    story.append(Paragraph("14. Performance Testing Results (Measured via time.perf_counter)", h1))
    bench_rows = [["Parcels (n)", "Locations", "Sort (ms)", "Knapsack (ms)", "Graph (ms)", "Dijkstra (ms)", "TSP (ms)", "Total (ms)"]]
    for _, r in parcel_bench_df.iterrows():
        bench_rows.append(
            [
                str(int(r["parcel_count"])),
                str(int(r["location_count"])),
                f"{r['sorting_ms']:.4f}",
                f"{r['knapsack_ms']:.4f}",
                f"{r['graph_ms']:.4f}",
                f"{r['dijkstra_ms']:.4f}",
                f"{r['tsp_ms']:.4f}",
                f"{r['total_ms']:.4f}",
            ]
        )
    story.append(_styled_table(bench_rows, col_widths=[0.85 * inch, 0.8 * inch, 0.85 * inch, 0.95 * inch, 0.85 * inch, 0.9 * inch, 0.85 * inch, 0.95 * inch]))
    story.append(Spacer(1, 8))
    story.append(Image(str(perf_charts["parcel_scaling_chart"]), width=6.9 * inch, height=2.7 * inch))
    story.append(Spacer(1, 6))
    story.append(Image(str(perf_charts["location_scaling_chart"]), width=5.6 * inch, height=3.0 * inch))

    story.append(Paragraph("<b>Identified Bottlenecks & Optimization Techniques:</b>", body))
    opt_rows = [["Bottleneck", "Observed Impact", "Optimization Technique"]]
    for o in OPTIMIZATION_STRATEGIES:
        opt_rows.append([o["Bottleneck"], o["Impact"], o["Mitigation"]])
    story.append(_styled_table(opt_rows, col_widths=[1.9 * inch, 2.4 * inch, 2.7 * inch]))

    # 15. Advantages
    story.append(Paragraph("15. Advantages", h1))
    for adv in ADVANTAGES:
        story.append(Paragraph(f"&bull; {adv}", body))

    # 16. Limitations
    story.append(Paragraph("16. Limitations", h1))
    for lim in LIMITATIONS:
        story.append(Paragraph(f"&bull; {lim}", body))

    # 17. Future Improvements
    story.append(Paragraph("17. Future Improvements", h1))
    for fut in FUTURE_IMPROVEMENTS:
        story.append(Paragraph(f"&bull; {fut}", body))

    # 18. Conclusion
    story.append(Paragraph("18. Conclusion", h1))
    story.append(
        Paragraph(
            "CourierIQ successfully bridges theoretical Design and Analysis of Algorithms concepts with a working "
            "logistics planning application. Empirical testing confirms expected asymptotic trends: Merge Sort scales "
            "near-linearly (O(n log n)), 0/1 Knapsack DP dominates runtime linearly in n and W (O(nW)), and "
            "Dijkstra + Nearest Neighbor TSP compute practical delivery sequences within milliseconds.",
            body,
        )
    )

    # 19. References
    story.append(Paragraph("19. References", h1))
    for idx, ref in enumerate(REFERENCES, start=1):
        story.append(Paragraph(f"[{idx}] {ref}", body))

    doc.build(story)
    return output_path
