"""Code checks every proposal before a person sees it.

A proposal is a dictionary:
    {"action": "new", "asset", "job_type", "trade", "service_level",
     "parts": [{"part", "quantity"}], "summary"}
    {"action": "link", "asset", "work_order"}
    {"action": "ask", "question"}
"""
from .config import MAX_PART_QUANTITY, MAX_TEXT_LENGTH, SERVICE_LEVELS
from .lookup import find_allowed_trades, find_asset, find_part, find_work_order


def check_proposal(db, proposal):
    """Return a list of errors. An empty list means the proposal is fine."""
    action = proposal.get("action")
    if action == "ask":
        return check_question(proposal.get("question"))
    if action not in ("new", "link"):
        return [f"The action must be new, link or ask, not {action!r}"]
    asset = find_asset(db, proposal.get("asset"))
    if asset is None:
        return [f"There is no asset {proposal.get('asset')!r}"]
    if action == "link":
        return check_link(db, asset, proposal.get("work_order"))
    return (check_job(db, asset, proposal.get("job_type"), proposal.get("trade"))
            + check_service_level(proposal.get("service_level"))
            + check_parts(db, asset, proposal.get("parts"))
            + check_line("summary", proposal.get("summary")))


def check_job(db, asset, job_type, trade):
    allowed = find_allowed_trades(db, asset["asset_type"])
    if job_type not in allowed:
        return [f"Job type {job_type!r} is not allowed for {asset['asset']}. "
                f"Allowed: {', '.join(allowed)}"]
    if trade not in allowed[job_type]:
        return [f"Trade {trade!r} does not fit job type {job_type} for {asset['asset']}. "
                f"Allowed: {', '.join(allowed[job_type])}"]
    return []


def check_service_level(level):
    if type(level) is int and level in SERVICE_LEVELS:
        return []
    return [f"The service level must be a whole number from 1 to 4, not {level!r}"]


def check_parts(db, asset, parts):
    if not isinstance(parts, list):
        return ["The parts must be a list. Use an empty list for no parts"]
    errors = []
    seen = set()
    for line in parts:
        code, quantity = line.get("part"), line.get("quantity")
        part = find_part(db, code)
        if part is None:
            errors.append(f"There is no spare part {code!r}")
        elif part["asset_type"] != asset["asset_type"]:
            errors.append(f"{code} {part['name']} is not a part for {asset['asset']}")
        if type(quantity) is not int or not 1 <= quantity <= MAX_PART_QUANTITY:
            errors.append(f"The quantity of {code} must be a whole number from 1 to "
                          f"{MAX_PART_QUANTITY}, not {quantity!r}")
        if code in seen:
            errors.append(f"{code} is listed twice")
        seen.add(code)
    return errors


def check_link(db, asset, work_order):
    order = find_work_order(db, work_order)
    if order is None:
        return [f"There is no work order {work_order!r}"]
    if order["asset"] != asset["asset"]:
        return [f"{work_order} is for {order['asset']}, not {asset['asset']}"]
    if order["status"] != "Open":
        return [f"{work_order} is not open"]
    return []


def check_question(question):
    errors = check_line("question", question)
    if not errors and question.count("?") != 1:
        errors.append("Ask exactly one question, with one question mark")
    return errors


def check_line(name, text):
    if not isinstance(text, str) or not text.strip():
        return [f"The {name} is missing"]
    if "\n" in text.strip():
        return [f"The {name} must be one line"]
    if len(text) > MAX_TEXT_LENGTH:
        return [f"The {name} is longer than {MAX_TEXT_LENGTH} characters"]
    return []
