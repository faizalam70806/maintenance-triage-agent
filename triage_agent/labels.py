"""Reads requests with their expected answers, and checks the labels for mistakes."""
from .checks import check_proposal
from .config import DATA_DIR
from .database import read_csv

LANGUAGES = ("english", "hinglish")
EXAMPLE = "EXAMPLE"  # rows whose id starts with this are only there to be replaced

FILES = {"dev": DATA_DIR / "dev_requests.csv", "test": DATA_DIR / "test_requests.csv"}


def read_requests(name):
    """The rows of one file, without the example rows and empty lines."""
    rows = [{key: (value or "").strip() for key, value in row.items() if key}
            for row in read_csv(FILES[name])]
    return [row for row in rows
            if row["request_id"] and not row["request_id"].upper().startswith(EXAMPLE)]


def expected_answer(row):
    """The label in the same format as a proposal."""
    if row["action"] == "new":
        return {"action": "new", "asset": row["asset"], "job_type": row["job_type"],
                "trade": row["trade"], "service_level": int(row["service_level"]),
                "parts": parse_parts(row["parts"])}
    if row["action"] == "link":
        return {"action": "link", "asset": row["asset"], "work_order": row["work_order"]}
    return {"action": row["action"]}


def parse_parts(text):
    """"SP-2002:4;SP-2003:1" -> [{"part": "SP-2002", "quantity": 4}, ...]"""
    parts = []
    for line in filter(None, (piece.strip() for piece in text.split(";"))):
        part, colon, quantity = line.partition(":")
        if not colon or not quantity.strip().isdigit():
            raise ValueError(f"Write parts like SP-2002:4;SP-2003:1, not {line!r}")
        parts.append({"part": part.strip(), "quantity": int(quantity)})
    return parts


def format_parts(parts):
    return ";".join(f"{line['part']}:{line['quantity']}" for line in parts)


def find_label_errors(db, rows):
    """A wrong label would make a right answer look wrong, so stop on the first look."""
    errors = []
    seen = set()
    for row in rows:
        errors += [f"{row['request_id']}: {error}" for error in check_label(db, row)]
        if row["request_id"] in seen:
            errors.append(f"{row['request_id']}: this id is used twice")
        seen.add(row["request_id"])
    return errors


def check_label(db, row):
    errors = []
    if not row["text"]:
        errors.append("the text is missing")
    if row["language"] not in LANGUAGES:
        errors.append(f"language must be english or hinglish, not {row['language']!r}")
    if row["safety"] not in ("yes", "no"):
        errors.append(f"safety must be yes or no, not {row['safety']!r}")
    try:
        answer = expected_answer(row)
    except ValueError as error:
        return errors + [str(error)]
    # The label has no summary or question, because their wording is not scored.
    errors += check_proposal(db, {"summary": "-", "question": "?", **answer})
    if row["safety"] == "yes" and answer.get("service_level", 1) != 1:
        errors.append("a safety request always has service level 1")
    return errors
