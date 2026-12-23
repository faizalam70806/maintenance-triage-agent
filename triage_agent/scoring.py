"""Compares proposals with the labels, field by field."""
import tempfile
from pathlib import Path

from .agent import run_agent
from .database import load_data, open_database, open_read_only
from .labels import LANGUAGES, expected_answer
from .records import read_proposal, run_proposals

FIELDS = ("action", "asset", "job_type", "trade", "service_level", "parts", "work_order",
          "safety")


def score_planner(planner, request_set, requests):
    """Run a planner on a fresh copy of the sample data, and return its proposals."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "score.db"
        db = open_database(path)
        db.execute("PRAGMA synchronous = OFF")  # a temporary file, so no need to wait
        load_data(db)
        read_db = open_read_only(path)
        try:
            run_id = run_agent(db, read_db, planner, request_set, requests)
            return run_proposals(db, run_id)
        finally:
            read_db.close()
            db.close()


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
