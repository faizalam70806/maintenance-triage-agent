"""The read-only tools. Both planners, offline and AI, use exactly these."""
import inspect

from .lookup import find_allowed_trades, find_asset, find_job_type, find_open_work_orders
from .words import find, plain_words


class ToolError(ValueError):
    """The tool was called with something it cannot use."""


def search_assets(db, words):
    """Assets that match at least one of the words, best match first."""
    found = []
    for asset in db.execute("SELECT * FROM assets ORDER BY asset"):
        searched = plain_words(" ".join(asset[column] for column in (
            "asset", "name", "asset_type", "functional_location")))
        matched = [word for word in words if plain_words(word)
                   and find(plain_words(word), searched)]
        if matched:
            found.append({**dict(asset), "matched": matched})
    found.sort(key=lambda asset: -len(asset["matched"]))
    return {"assets": found}


def allowed_job_types(db, asset):
    trades = find_allowed_trades(db, get_asset(db, asset)["asset_type"])
    jobs = []
    for job_type, allowed in trades.items():
        job = find_job_type(db, job_type)
        jobs.append({"job_type": job_type, "name": job["name"], "use_when": job["use_when"],
                     "trades": allowed})
    return {"job_types": jobs}


def open_work_orders(db, asset):
    get_asset(db, asset)
    return {"work_orders": [
        {"work_order": order["work_order"], "job_type": order["job_type"],
         "description": order["description"]}
        for order in find_open_work_orders(db, asset)
    ]}


def spare_parts(db, asset):
    rows = db.execute("SELECT part, name, in_stock FROM spare_parts WHERE asset_type = ? "
                      "ORDER BY part", (get_asset(db, asset)["asset_type"],))
    return {"parts": [dict(row) for row in rows]}


def get_asset(db, asset):
    row = find_asset(db, asset)
    if row is None:
        raise ToolError(f"There is no asset {asset!r}. Use search_assets to find the code")
    return row


TOOLS = {"search_assets": search_assets, "allowed_job_types": allowed_job_types,
         "open_work_orders": open_work_orders, "spare_parts": spare_parts}


class ToolBox:
    """Runs a tool by name and logs the call and its result."""

    def __init__(self, db, log):
        self.db = db
        self.log = log

    def call(self, name, arguments):
        self.log("tool_call", {"tool": name, "arguments": arguments})
        try:
            result = self.run(name, arguments)
        except ToolError as error:
            self.log("tool_error", {"tool": name, "error": str(error)})
            raise
        self.log("tool_result", {"tool": name, "result": result})
        return result

    def run(self, name, arguments):
        if name not in TOOLS:
            raise ToolError(f"There is no tool called {name}")
        try:
            inspect.signature(TOOLS[name]).bind(self.db, **arguments)
        except TypeError as error:
            raise ToolError(f"Wrong arguments for {name}: {error}") from None
        return TOOLS[name](self.db, **arguments)
