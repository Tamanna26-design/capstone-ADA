"""Central configuration constants and paths for CourierIQ."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
STATIC_DIR = BASE_DIR / "static"

DEFAULT_PARCELS_FILE = DATA_DIR / "parcels.csv"
DEFAULT_LOCATIONS_FILE = DATA_DIR / "locations.csv"
DEFAULT_CONFIG_FILE = DATA_DIR / "config_default.json"
PERFORMANCE_RESULTS_FILE = REPORTS_DIR / "performance_results.csv"
LOCATION_BENCHMARK_FILE = REPORTS_DIR / "location_performance_results.csv"
PDF_REPORT_FILE = REPORTS_DIR / "CourierIQ_Project_Report.pdf"

DEFAULT_VEHICLE_ID = "CIQ-VAN-01"
DEFAULT_MAX_CAPACITY_KG = 35.0
DEFAULT_DEPOT_NAME = "Central Depot"
WEIGHT_SCALE = 10  # 0.1 kg granularity for 0/1 Knapsack DP table

DEFAULT_GRAPH_MODE = "knn"  # 'knn' (k-nearest connected graph) or 'complete'
DEFAULT_KNN_K = 4

BENCHMARK_PARCEL_SIZES = [10, 50, 100, 250, 500]
BENCHMARK_LOCATION_SIZES = [5, 10, 20, 35, 50]
BENCHMARK_TRIALS = 5

VALID_STATUSES = ("Pending", "Selected", "Rejected", "In Transit", "Delivered")
PRIORITY_LABELS = {
    5: "5 - Critical",
    4: "4 - High",
    3: "3 - Medium",
    2: "2 - Low",
    1: "1 - Standard",
}
