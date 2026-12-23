"""Settings that more than one module needs."""
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

# This scale is the project's own. It is not a Dynamics 365 default.
SERVICE_LEVELS = {
    1: "Now: a safety problem, or an asset of High criticality has stopped",
    2: "Today: any other asset has stopped, or an asset of High criticality runs with a fault",
    3: "This week: any other asset runs with a fault",
    4: "Planned: service or inspection, no fault",
}

# A higher number in one request is more likely a mistake than a real need.
MAX_PART_QUANTITY = 20
MAX_TEXT_LENGTH = 200
