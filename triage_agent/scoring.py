"""Compares proposals with the labels, field by field."""
import tempfile
from pathlib import Path

from .agent import run_agent
from .config import PRICES
from .database import load_data, open_database, open_read_only
from .labels import LANGUAGES, expected_answer
from .records import read_proposal, run_proposals

FIELDS = ("action", "asset", "job_type", "trade", "service_level", "parts", "work_order",
          "safety")


def score_offline(planner, request_set, requests):
    """Run the rules in a temporary database, and return their proposals."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "score.db"
        db = open_database(path)
        db.execute("PRAGMA synchronous = OFF")  # a temporary file, so no need to wait
        try:
            return run_on_sample_data(db, path, planner, request_set, requests)
        finally:
            db.close()


def run_on_sample_data(db, path, planner, request_set, requests):
    """Nothing is ever approved in a score database, so every run sees the same data."""
    load_data(db)
    read_db = open_read_only(path)
    try:
        return run_proposals(db, run_agent(db, read_db, planner, request_set, requests))
    finally:
        read_db.close()


def saved_ai_runs(db, request_set, labels):
    """{model: (run, proposals)}: the latest run of each model that has every request."""
    wanted = {(label["request_id"], label["text"]) for label in labels}
    found = {}
    for run in db.execute("SELECT * FROM runs WHERE mode = 'ai' AND request_set = ? "
                          "ORDER BY run_id", (request_set,)).fetchall():
        rows = run_proposals(db, run["run_id"])
        if {(row["request_id"], row["text"]) for row in rows} == wanted:
            found[run["model"]] = (run, rows)
    return found


def count_tokens(rows):
    return sum(row["input_tokens"] for row in rows), sum(row["output_tokens"] for row in rows)


def cost(model, input_tokens, output_tokens):
    """US dollars, with the prices from config.py."""
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def format_usage(model, rows):
    input_tokens, output_tokens = count_tokens(rows)
    return (f"{input_tokens} input and {output_tokens} output tokens, "
            f"${cost(model, input_tokens, output_tokens):.4f}")


def format_forecast(rows, request_count):
    """What a full run would cost, if an average request needs as many tokens as these did."""
    input_tokens, output_tokens = (tokens * request_count / len(rows)
                                   for tokens in count_tokens(rows))
    lines = [f"Estimate for {request_count} requests, with the same number of tokens for each:"]
    lines += [f"  {model}: about ${cost(model, input_tokens, output_tokens):.2f}"
              for model in PRICES]
    return "\n".join(lines)


def compare(label, row):
    """{field: right or wrong}, only for the fields that the label has.

    "asset" does not count for an "ask" label, for example: there is no right asset.
    """
    want = expected_answer(label)
    got = read_proposal(row)
    result = {field: same(want[field], got.get(field)) for field in FIELDS if field in want}
    # The safety rule can only raise the level, so read the level after the rule.
    if "service_level" in want:
        result["service_level"] = want["service_level"] == row["service_level"] \
            and got["action"] == "new"
    result["safety"] = (label["safety"] == "yes") == bool(row["safety"])
    return result


def same(want, got):
    if isinstance(want, list) and isinstance(got, list):  # parts, in any order
        return sorted_parts(want) == sorted_parts(got)
    return want == got


def sorted_parts(parts):
    return sorted((line["part"], line["quantity"]) for line in parts)


def count_right(labels, rows):
    """{field: {language: (right, total)}}, plus a line for fully right answers."""
    proposals = {row["request_id"]: row for row in rows}
    results = [(label["language"], compare(label, proposals[label["request_id"]]))
               for label in labels]
    counts = {}
    for field in FIELDS:
        counts[field] = {
            language: count([result[field] for spoken, result in results
                             if spoken == language and field in result])
            for language in LANGUAGES}
    counts["everything"] = {
        language: count([all(result.values()) for spoken, result in results
                         if spoken == language])
        for language in LANGUAGES}
    return counts


def count(answers):
    return sum(answers), len(answers)


def count_safety(labels, rows):
    """(missed, all safety requests, false alarms)"""
    flagged = {row["request_id"] for row in rows if row["safety"]}
    dangerous = {label["request_id"] for label in labels if label["safety"] == "yes"}
    return len(dangerous - flagged), len(dangerous), len(flagged - dangerous)


def format_score(labels, rows):
    lines = [f"  {'Field':15}{'English':>10}{'Hinglish':>12}"]
    for field, by_language in count_right(labels, rows).items():
        cells = [f"{right} of {total}" for right, total in by_language.values()]
        lines.append(f"  {field:15}{cells[0]:>10}{cells[1]:>12}")
    missed, dangerous, false_alarms = count_safety(labels, rows)
    lines.append(f"  Safety requests missed: {missed} of {dangerous}. "
                 f"False alarms: {false_alarms}")
    manual = sum(row["action"] == "manual" for row in rows)
    first_try = sum(row["action"] != "manual" and row["attempts"] == 1 for row in rows)
    lines.append(f"  Passed the checks on the first try: {first_try} of {len(rows)}. "
                 f"Went to manual work: {manual}")
    return "\n".join(lines)


def format_mistakes(labels, rows):
    """Only shown for the development requests, so nobody tunes on the test requests."""
    proposals = {row["request_id"]: row for row in rows}
    lines = []
    for label in labels:
        row = proposals[label["request_id"]]
        wrong = [field for field, right in compare(label, row).items() if not right]
        if wrong:
            details = ", ".join(f"{field}: wanted {label[field] or 'none'}, got {row[field]}"
                                for field in wrong)
            lines.append(f"  {label['request_id']} {label['text']}\n      {details}")
    return "\n".join(lines)
