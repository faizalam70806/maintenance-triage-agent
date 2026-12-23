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

# AI mode. Change MODEL here to switch, for example to "claude-haiku-5-5".
MODEL = "claude-opus-5-6"
EFFORT = "medium"
MAX_TOKENS = 16000

# Replies per request, the retry included. A normal request needs about five.
MAX_TOOL_ROUNDS = 10

# US dollars per million tokens (input, output), checked on 2026-12-24.
# https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-opus-5-6": (4.00, 20.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
