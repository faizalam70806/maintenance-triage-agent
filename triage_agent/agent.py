"""Works through the requests: propose, check, retry once, add the safety flag, save."""
from .checks import check_proposal
from .records import ACTION_FIELDS, save_proposal, save_step, start_run
from .safety import apply_safety_rule
from .tools import ToolBox


class PlannerError(Exception):
    """The planner could not finish a request, for example it ran out of tool rounds."""


def run_agent(db, read_db, planner, request_set, requests):
    """Make one proposal per request. The planner only ever gets read_db."""
    run_id = start_run(db, request_set, planner)
    for request in requests:
        triage_request(db, read_db, planner, run_id, request["request_id"], request["text"])
    return run_id


def triage_request(db, read_db, planner, run_id, request_id, text):
    def log(kind, detail):
        save_step(db, run_id, request_id, kind, detail)

    try:
        proposal, errors, attempts = propose_and_check(planner, read_db, text, log)
    except PlannerError as error:
        log("planner_error", str(error))
        proposal, errors, attempts = None, [str(error)], 1

    if proposal is None:
        proposal = {"action": "manual", "note": "; ".join(errors)}
    fields = {name: proposal[name] for name in ("action", *ACTION_FIELDS[proposal["action"]])}
    save_proposal(db, run_id=run_id, request_id=request_id, text=text, attempts=attempts,
                  input_tokens=planner.input_tokens, output_tokens=planner.output_tokens,
                  **apply_safety_rule(text, fields))


def propose_and_check(planner, read_db, text, log):
    """Return (proposal, errors, attempts). The proposal is None if both tries fail."""
    proposal = planner.propose(text, ToolBox(read_db, log))
    log("proposal", proposal)
    errors = check_proposal(read_db, proposal)
    if not errors:
        return proposal, [], 1
    log("check_failed", errors)

    second = planner.fix(errors)
    if second is None:
        return None, errors, 1
    log("proposal", second)
    errors = check_proposal(read_db, second)
    if not errors:
        return second, [], 2
    log("check_failed", errors)
    return None, errors, 2
