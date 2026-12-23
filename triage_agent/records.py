"""Saves and reads runs, steps and proposals."""
import json
from datetime import datetime, timezone

# What a planner may fill in for each action. Anything else in its answer is dropped.
ACTION_FIELDS = {
    "new": ("asset", "job_type", "trade", "service_level", "parts", "summary"),
    "link": ("asset", "work_order"),
    "ask": ("question",),
    "manual": ("note",),
}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def start_run(db, request_set, planner):
    with db:
        return db.execute(
            "INSERT INTO runs (started_at, request_set, mode, model) VALUES (?, ?, ?, ?)",
            (now(), request_set, planner.mode, planner.model)).lastrowid


def save_step(db, run_id, request_id, kind, detail):
    with db:
        db.execute("INSERT INTO steps (run_id, request_id, time, kind, detail) "
                   "VALUES (?, ?, ?, ?, ?)",
                   (run_id, request_id, now(), kind, json.dumps(detail)))


def save_proposal(db, **columns):
    """The column names come from agent.py and ACTION_FIELDS, never from the AI."""
    columns["parts"] = json.dumps(columns.get("parts", []))
    names = ", ".join(columns)
    marks = ", ".join(f":{name}" for name in columns)
    with db:
        return db.execute(f"INSERT INTO proposals ({names}) VALUES ({marks})", columns).lastrowid


def read_proposal(row):
    """A saved row in the proposal format of checks.py."""
    proposal = {field: row[field] for field in ACTION_FIELDS[row["action"]]}
    if "parts" in proposal:
        proposal["parts"] = json.loads(row["parts"])
    return {"action": row["action"], **proposal}


def latest_run(db):
    return db.execute("SELECT * FROM runs ORDER BY run_id DESC LIMIT 1").fetchone()


def run_proposals(db, run_id):
    return db.execute("SELECT * FROM proposals WHERE run_id = ? ORDER BY proposal_id",
                      (run_id,)).fetchall()


def undecided_requests(db):
    return db.execute("SELECT * FROM requests ORDER BY rowid").fetchall()
