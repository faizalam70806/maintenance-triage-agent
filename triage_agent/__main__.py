"""Commands: demo, triage, review, log, score."""
import argparse
import sys

from .agent import run_agent
from .config import PROJECT_DIR
from .database import load_data, load_requests, open_database, open_read_only
from .demo import ANSWERS, fresh_demo_dir, scripted_ask
from .labels import find_label_errors, read_requests
from .offline_rules import OfflinePlanner
from .records import (decision_log, latest_run, run_proposals, undecided_requests,
                      waiting_proposals)
from .review import review_all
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


def show_log(db):
    print("Decision log")
    for row in decision_log(db):
        print(f"  {row['time']} | {row['reviewer']} | {row['request_id']} {row['action']} | "
              f"{row['decision']} | {row['reason'] or '-'} | {row['result']} | {row['model']} | "
              f"{row['input_tokens']} + {row['output_tokens']} tokens")


def triage(db, folder):
    """Propose something for every development request that has no decision yet."""
    load_data(db)
    load_requests(db, read_requests("dev"))
    requests = undecided_requests(db)
    if not requests:
        sys.exit("Every request has a decision. Delete agent.db to start again.")
    make_proposals(db, folder, OfflinePlanner(), requests)
    show_run(db)


def run_demo():
    folder = fresh_demo_dir()
    db = open_database(folder / "agent.db")
    load_data(db)
    load_requests(db, [row for row in read_requests("dev") if row["request_id"] in ANSWERS])
    print("Eight of the development requests:")
    for row in undecided_requests(db):
        print(f"  {row['request_id']} {row['text']}")
    print("\nProposals:", end=" ")
    make_proposals(db, folder, OfflinePlanner(), undecided_requests(db))
    show_run(db)
    print("\nReview. The answers here come from a script, so the demo needs no typing.")
    review_all(db, folder / "outbox", "demo script", ask=scripted_ask(waiting_proposals(db)))
    print()
    show_log(db)
    db.close()
    score()
    print(f"\n{OFFLINE_NOTE}. Files are in {folder.name}/. Nothing was ordered or sent.")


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
    commands.add_parser("demo", help="run the whole offline flow with scripted answers")
    commands.add_parser("triage", help="make one proposal for each request without a decision")
    review = commands.add_parser("review", help="approve, edit or reject the proposals")
    review.add_argument("--reviewer", help="your name for the decision log")
    commands.add_parser("log", help="show the decision log")
    commands.add_parser("score", help="compare the proposals with the labels")
    return parser.parse_args(argv)


def main(argv=None, folder=PROJECT_DIR):
    arguments = read_arguments(argv)
    if arguments.command == "demo":
        return run_demo()
    if arguments.command == "score":
        return score()

    db = open_database(folder / "agent.db")
    if arguments.command == "triage":
        return triage(db, folder)
    if latest_run(db) is None:
        sys.exit("There are no proposals yet. Run: python3 -m triage_agent triage")
    if arguments.command == "log":
        return show_log(db)
    reviewer = (arguments.reviewer or input("Your name: ")).strip()
    if not reviewer:
        sys.exit("A reviewer name is needed for the decision log.")
    return review_all(db, folder / "outbox", reviewer)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped. Decisions made so far are saved.")
    except FileExistsError as error:
        sys.exit(f"{error.filename} already exists and is never overwritten. "
                 "Move it away and review again. This decision was not logged.")
