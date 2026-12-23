"""A person approves, edits or rejects each proposal. Nothing is ordered or sent."""
import json
import re

from .checks import check_proposal
from .config import SERVICE_LEVELS
from .labels import format_parts, parse_parts
from .lookup import find_asset, find_job_type, find_open_work_orders, find_part, find_work_order
from .records import ACTION_FIELDS, now, read_proposal, waiting_proposals


def review_all(db, outbox, reviewer, ask=input, show=print):
    """Go through the waiting proposals. "ask" and "show" are replaced in tests."""
    proposals = waiting_proposals(db)
    show(f"{len(proposals)} proposals to review. Safety requests come first.")
    for row in proposals:
        show("\n" + "=" * 78)
        show(describe_proposal(db, row))
        show("-" * 78)
        show(decide(db, outbox, reviewer, row, ask, show))


def describe_proposal(db, row):
    """The original request next to the proposal. Names come from the database."""
    lines = [f"Request {row['request_id']}: {row['text']}"]
    if row["safety"]:
        lines.append(f"  SAFETY         {row['safety']}")
    lines.append(f"  Proposal       {row['action'].upper()}")
    if row["asset"]:
        lines += describe_asset(db, row["asset"])
    if row["action"] == "new":
        lines += describe_job(db, row)
    elif row["action"] == "link":
        order = find_work_order(db, row["work_order"])
        lines.append(f"  Work order     {order['work_order']} {order['description']}")
    elif row["action"] == "ask":
        lines.append(f"  Question       {row['question']}")
    else:
        lines.append(f"  Needs manual work: {row['note']}")
    return "\n".join(lines)


def describe_asset(db, code):
    asset = find_asset(db, code)
    return [f"  Asset          {code} {asset['name']}, {asset['functional_location']} "
            f"(criticality {asset['criticality']})"]


def describe_job(db, row):
    lines = [
        f"  Job type       {row['job_type']} {find_job_type(db, row['job_type'])['name']}",
        f"  Trade          {row['trade']}",
        f"  Service level  {row['service_level']} {SERVICE_LEVELS[row['service_level']]}",
    ]
    for line in json.loads(row["parts"]):
        part = find_part(db, line["part"])
        short = " - NOT ENOUGH" if part["in_stock"] < line["quantity"] else ""
        lines.append(f"  Part           {line['part']} {part['name']} x {line['quantity']} "
                     f"({part['in_stock']} in stock{short})")
    lines.append(f"  Summary        {row['summary']}")
    for order in find_open_work_orders(db, row["asset"]):
        lines.append(f"  Already open   {order['work_order']} {order['job_type']}: "
                     f"{order['description']}")
    return lines


def decide(db, outbox, reviewer, row, ask, show):
    """Ask until the person makes a valid choice. Returns a line that says what was done."""
    can_approve = row["action"] != "manual"
    question = ("[a]pprove, " if can_approve else "") + "[e]dit, [r]eject or [s]kip? "
    while True:
        choice = ask(question).strip().lower()
        if choice == "r":
            return save_decision(db, outbox, reviewer, row, "rejected", ask_reason(ask), None)
        if choice == "s":
            return "Skipped. It stays in the review list."
        if choice == "a" and can_approve:
            answer = read_proposal(row)
        elif choice == "e":
            answer = ask_answer(row, ask)
        else:
            continue
        # Checked again: an edit can be wrong, and a work order can be closed by now.
        errors = check_proposal(db, answer)
        if errors:
            show("Not possible:\n  " + "\n  ".join(errors))
        elif choice == "a":
            return save_decision(db, outbox, reviewer, row, "approved", "", answer)
        else:
            return save_decision(db, outbox, reviewer, row, "edited", ask_reason(ask), answer)


def ask_reason(ask):
    reason = ""
    while not reason:
        reason = ask("Reason: ").strip()
    return reason


def ask_answer(row, ask):
    """Ask for every field. Enter keeps the value in brackets, "-" clears it."""
    current = {**dict(row), "parts": format_parts(json.loads(row["parts"]))}
    if row["action"] == "manual":
        current["action"] = ""
    action = ask_field("action", current["action"], ask)
    answer = {field: ask_field(field, current[field], ask)
              for field in ACTION_FIELDS.get(action, ())}
    if action == "new":
        answer["service_level"] = to_number(answer["service_level"])
        answer["parts"] = to_parts(answer["parts"])
    return {"action": action, **answer}


def ask_field(name, current, ask):
    typed = ask(f"  {name.replace('_', ' ')} [{current or ''}]: ").strip()
    if typed == "-":
        return ""
    return typed or str(current or "")


def to_number(text):
    return int(text) if text.isdigit() else text


def to_parts(text):
    """Text that cannot be read is passed on, so that the check refuses it."""
    try:
        return parse_parts(text)
    except ValueError:
        return text


def save_decision(db, outbox, reviewer, row, decision, reason, answer):
    """Carry out the answer and add the log row, both or neither."""
    with db:
        result = carry_out(db, outbox, row, answer) if answer else "nothing"
        db.execute(
            "INSERT INTO decisions (time, reviewer, proposal_id, decision, reason, answer, "
            "result) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now(), reviewer, row["proposal_id"], decision, reason,
             json.dumps(answer) if answer else None, result))
        # Last, because a file cannot be rolled back.
        if answer and answer["action"] == "ask":
            write_question(outbox.parent / result, reviewer, row, answer["question"])
    return f"Logged as {decision}. Result: {result}. Nothing was ordered or sent."


def carry_out(db, outbox, row, answer):
    """Returns what the decision led to: a work order or a file name."""
    if answer["action"] == "ask":
        request_id = re.sub(r"[^A-Za-z0-9-]", "_", row["request_id"])
        return f"{outbox.name}/{row['proposal_id']:04d}-{request_id}.txt"
    work_order = answer["work_order"] if answer["action"] == "link" \
        else create_work_order(db, answer)
    db.execute("INSERT INTO request_work_orders VALUES (?, ?)", (row["request_id"], work_order))
    return work_order


def create_work_order(db, answer):
    """Work orders from the review start at WO-9001, away from the sample data."""
    count = db.execute("SELECT COUNT(*) FROM work_orders WHERE from_review = 1").fetchone()[0]
    work_order = f"WO-{9001 + count}"
    db.execute("INSERT INTO work_orders VALUES (?, ?, ?, ?, ?, 'Open', ?, 1)",
               (work_order, answer["asset"], answer["job_type"], answer["trade"],
                answer["service_level"], answer["summary"]))
    db.executemany("INSERT INTO work_order_parts (work_order, part, quantity) VALUES (?, ?, ?)",
                   [(work_order, line["part"], line["quantity"]) for line in answer["parts"]])
    return work_order


def write_question(path, reviewer, row, question):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as file:  # "x" never overwrites a file
        file.write(f"Request {row['request_id']}: {row['text']}\n"
                   f"Approved by: {reviewer}\n\n{question}\n")
