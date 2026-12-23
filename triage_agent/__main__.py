"""Commands: triage, score."""
import argparse
import sys

from .agent import run_agent
from .config import PROJECT_DIR
from .database import load_data, load_requests, open_database, open_read_only
from .labels import find_label_errors, read_requests
from .offline_rules import OfflinePlanner
from .records import latest_run, run_proposals, undecided_requests
from .scoring import format_mistakes, format_score, score_planner

OFFLINE_NOTE = "offline mode, no AI used"
SET_NAMES = {"dev": "Development requests", "test": "Test requests"}


def make_proposals(db, folder, planner, requests):
    read_db = open_read_only(folder / "agent.db")
    try:
        run_agent(db, read_db, planner, "dev", requests)
    finally:
        read_db.close()


def show_run(db):
    run = latest_run(db)
    print(OFFLINE_NOTE if run["mode"] == "offline" else f"AI mode, model {run['model']}")
    for row in run_proposals(db, run["run_id"]):
        print(f"  {'!' if row['safety'] else ' '} {row['request_id']:4} {describe(row)}")
    print("  ! = safety request")


def describe(row):
    """One short line for lists and the log."""
    if row["action"] == "new":
        return (f"new   {row['asset']}  {row['job_type']} / {row['trade']}, "
                f"level {row['service_level']}")
    if row["action"] == "link":
        return f"link  {row['asset']}  to {row['work_order']}"
    return f"{row['action']:5} {row['question'] or row['note']}"


def triage(folder):
    """Propose something for every development request that has no decision yet."""
    db = open_database(folder / "agent.db")
    load_data(db)
    load_requests(db, read_requests("dev"))
    requests = undecided_requests(db)
    if not requests:
        sys.exit("Every request has a decision. Delete agent.db to start again.")
    make_proposals(db, folder, OfflinePlanner(), requests)
    show_run(db)


def score():
    for request_set in ("dev", "test"):
        labels = read_labels(request_set)
        if not labels:
            print("\nTest requests: data/test_requests.csv is not filled in yet, so only the "
                  "development requests are scored.\nThe rules were tuned on those, so this "
                  "score does not show how good they are on new requests.")
            continue
        print(f"\n{SET_NAMES[request_set]}: {len(labels)}")
        planner = OfflinePlanner()
        rows = score_planner(planner, request_set, labels)
        print(f"\n{planner.model}\n{format_score(labels, rows)}")
        if request_set == "dev":
            print(format_mistakes(labels, rows) or "  No mistakes")


def read_labels(request_set):
    """The labelled requests. Stops if a label cannot be right."""
    labels = read_requests(request_set)
    db = open_database(":memory:")
    load_data(db)
    errors = find_label_errors(db, labels)
    db.close()
    if errors:
        sys.exit(f"Please correct data/{request_set}_requests.csv first:\n  "
                 + "\n  ".join(errors))
    return labels


def read_arguments(argv):
    parser = argparse.ArgumentParser(prog="python3 -m triage_agent", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("triage", help="make one proposal for each request without a decision")
    commands.add_parser("score", help="compare the proposals with the labels")
    return parser.parse_args(argv)


def main(argv=None, folder=PROJECT_DIR):
    arguments = read_arguments(argv)
    if arguments.command == "triage":
        return triage(folder)
    return score()


if __name__ == "__main__":
    main()
