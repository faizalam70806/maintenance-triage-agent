"""Commands: demo, triage, review, log, score."""
import argparse
import contextlib
import sys

from .agent import run_agent
from .ai_planner import AiPlanner
from .config import MODEL, PRICES, PROJECT_DIR
from .database import load_data, load_requests, open_database, open_read_only
from .demo import ANSWERS, fresh_demo_dir, scripted_ask
from .labels import find_label_errors, read_requests
from .offline_rules import OfflinePlanner
from .records import (decision_log, latest_run, run_proposals, undecided_requests,
                      waiting_proposals)
from .review import review_all
from .scoring import (format_forecast, format_mistakes, format_score, format_usage,
                      run_on_sample_data, saved_ai_runs, score_offline)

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


def triage(db, folder, use_ai):
    """Propose something for every development request that has no decision yet."""
    load_data(db)
    load_requests(db, read_requests("dev"))
    requests = undecided_requests(db)
    if not requests:
        sys.exit("Every request has a decision. Delete agent.db to start again.")
    if use_ai:
        with paid_client(MODEL, len(requests)) as client:
            make_proposals(db, folder, AiPlanner(client), requests)
    else:
        make_proposals(db, folder, OfflinePlanner(), requests)
    show_run(db)


@contextlib.contextmanager
def paid_client(model, request_count):
    """Calls the paid API, so it asks first. An API error stops the run."""
    try:
        import anthropic  # only needed here, so offline mode runs without it
    except ImportError:
        sys.exit("AI mode needs the Anthropic SDK: pip install -r requirements-ai.txt")
    client = anthropic.Anthropic()
    if not (client.api_key or client.auth_token or client.credentials):
        sys.exit("No API sign-in or key found. See the README, AI mode. No API call was made.")
    answer = input(f"This calls the paid Claude API ({model}) for {request_count} requests. "
                   "Continue? [y/n] ")
    if answer.strip().lower() != "y":
        sys.exit("Stopped. No API call was made.")
    try:
        yield client
    except anthropic.AuthenticationError:
        sys.exit("The API did not accept your sign-in or key. See the README, AI mode.")
    except anthropic.RateLimitError:
        sys.exit("Rate limit reached. Try again later.")
    except anthropic.APIStatusError as error:
        sys.exit(f"The API returned an error ({error.status_code}): {error.message}")
    except anthropic.APIConnectionError:
        sys.exit("Could not reach the API. Check the internet connection.")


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
    show_scores(folder)
    print(f"\n{OFFLINE_NOTE}. Files are in {folder.name}/. Nothing was ordered or sent.")


def show_scores(folder):
    """The offline rules, next to every full AI run that was saved before."""
    for request_set in ("dev", "test"):
        labels = read_labels(request_set)
        if not labels:
            print("\nTest requests: data/test_requests.csv is not filled in yet, so only the "
                  "development requests are scored.\nThe rules were tuned on those, so this "
                  "score does not show how good they are on new requests.")
            continue
        print(f"\n{SET_NAMES[request_set]}: {len(labels)}")
        rules = OfflinePlanner()
        show_one_score(request_set, rules.model, labels,
                       score_offline(rules, request_set, labels))
        if (folder / "score.db").exists():
            db = open_database(folder / "score.db")
            for model, (run, rows) in saved_ai_runs(db, request_set, labels).items():
                title = f"{model} | {run['started_at']} | {format_usage(model, rows)}"
                show_one_score(request_set, title, labels, rows)
            db.close()


def show_one_score(request_set, title, labels, rows):
    print(f"\n{title}\n{format_score(labels, rows)}")
    if request_set == "dev":
        print(format_mistakes(labels, rows) or "  No mistakes")


def score_ai(folder, request_set, model, limit):
    """A paid run on the sample data. It is saved in score.db for the score command."""
    labels = read_labels(request_set)
    if not labels:
        sys.exit("data/test_requests.csv is not filled in yet. See docs/LABELLING.md.")
    db = open_database(folder / "score.db")
    if request_set == "test":
        if limit:
            sys.exit("The test requests are scored all at once. Use --limit with --set dev.")
        if model in saved_ai_runs(db, "test", labels):
            sys.exit(f"{model} was already scored on the test requests. Once is the rule, "
                     "so that nobody tunes on them. Run: python3 -m triage_agent score")
    chosen = labels[:limit]
    with paid_client(model, len(chosen)) as client:
        rows = run_on_sample_data(db, folder / "score.db", AiPlanner(client, model),
                                  request_set, chosen)
    db.close()
    show_one_score(request_set, f"{model} | {format_usage(model, rows)}", chosen, rows)
    if limit:
        print(format_forecast(rows, len(read_labels("test")) or len(read_labels("dev"))))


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
    propose = commands.add_parser("triage", help="make one proposal for each request")
    propose.add_argument("--ai", action="store_true", help="use Claude (paid) instead of the rules")
    review = commands.add_parser("review", help="approve, edit or reject the proposals")
    review.add_argument("--reviewer", help="your name for the decision log")
    commands.add_parser("log", help="show the decision log")
    scores = commands.add_parser("score", help="compare the proposals with the labels")
    scores.add_argument("--ai", action="store_true", help="run Claude (paid) and score it")
    scores.add_argument("--set", choices=("dev", "test"), default="dev", dest="request_set")
    scores.add_argument("--model", choices=tuple(PRICES), default=MODEL)
    scores.add_argument("--limit", type=int, help="only the first requests, for a cost estimate")
    return parser.parse_args(argv)


def main(argv=None, folder=PROJECT_DIR):
    arguments = read_arguments(argv)
    if arguments.command == "demo":
        return run_demo()
    if arguments.command == "score":
        if arguments.ai:
            return score_ai(folder, arguments.request_set, arguments.model, arguments.limit)
        return show_scores(folder)

    db = open_database(folder / "agent.db")
    if arguments.command == "triage":
        return triage(db, folder, arguments.ai)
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
