"""Rule-based planner: the baseline. Same tools and proposal format as the AI."""
import difflib
import re

from .config import MAX_PART_QUANTITY
from .vocabulary import (EQUIPMENT, HINGLISH, INSTRUMENT, JOB_RULES, LONG_WORDS, MECHANICAL_CAUSE,
                         NEW, NUMBERS, PART_NEEDED, PART_WORDS, PLACES_AND_NAMES, SPELLINGS, STOPPED,
                         VERB_BEFORE_DO)
from .words import find, plain_words

QUESTIONS = {
    "which": {"english": "Which one do you mean: {assets}?",
              "hinglish": "Kaunsa wala: {assets}?"},
    "machine": {"english": "Which machine is it and where does it stand?",
                "hinglish": "Kaunsi machine hai aur kahan par hai?"},
    "problem": {"english": "What exactly is wrong with {asset}?",
                "hinglish": "{asset} me exactly kya problem hai?"},
}


class OfflinePlanner:
    mode = "offline"
    model = "offline rules"
    input_tokens = 0
    output_tokens = 0

    def propose(self, text, tools):
        words = fix_spelling(plain_words(text))
        language = "hinglish" if is_hinglish(words) else "english"
        asset, question = find_asset(words, language, tools)
        if asset is None:
            return ask(question)

        code = asset["asset"]
        jobs = tools.call("allowed_job_types", {"asset": code})["job_types"]
        # Without "lighting panel" or "cooling pump", only words about the problem are left.
        problem = drop_asset_words(words)
        job, matched = find_job(problem, jobs)
        if job is None:
            return ask(QUESTIONS["problem"][language].format(asset=code))

        parts = tools.call("spare_parts", {"asset": code})["parts"]
        for order in tools.call("open_work_orders", {"asset": code})["work_orders"]:
            if is_same_problem(problem, job, order, parts):
                return {"action": "link", "asset": code, "work_order": order["work_order"]}
        return {
            "action": "new", "asset": code, "job_type": job["job_type"],
            "trade": choose_trade(problem, job),
            "service_level": choose_service_level(problem, matched, job, asset),
            "parts": find_parts(problem, parts),
            "summary": f"{job['name']}: {asset['name']}, {asset['functional_location']}",
        }

    def fix(self, errors):
        """The rules would give the same answer again, so there is no second try."""
        return None


def ask(question):
    return {"action": "ask", "question": question}


def fix_spelling(words):
    for word, spellings in SPELLINGS.items():
        words = re.sub(rf"\b(?:{spellings})\b", word, words)
    fixed = []
    for word in words.split():
        close = difflib.get_close_matches(word, LONG_WORDS, n=1, cutoff=0.84)
        fixed.append(close[0] if len(word) > 5 and close else word)
    return " ".join(fixed)


def is_hinglish(words):
    return len(re.findall(rf"\b(?:{HINGLISH})\b", words)) >= 2


def find_asset(words, language, tools):
    """Return (asset, None), or (None, question) if the best match is not clear."""
    equipment = [name for name, pattern in EQUIPMENT.items() if find(pattern, words)]
    places = [name for name, pattern in PLACES_AND_NAMES.items() if find(pattern, words)]
    codes = [" ".join(code) for code in re.findall(r"\b([a-z]{2}) ?(\d{3})\b", words)]
    numbers = re.findall(r"\b\d{3}\b", words) if equipment else []
    search_words = equipment + places + codes + numbers
    if not search_words:
        return None, QUESTIONS["machine"][language]

    found = tools.call("search_assets", {"words": search_words})["assets"]
    best = [asset for asset in found if len(asset["matched"]) == len(found[0]["matched"])]
    # A place alone is not enough: "near the boiler house" can be any machine there.
    named = [asset for asset in best if set(asset["matched"]) & set(equipment + codes)]
    if len(best) == 1 and named:
        return best[0], None
    if not 1 <= len(named) <= 3:
        return None, QUESTIONS["machine"][language]
    names = [f"{asset['asset']} ({asset['functional_location']})" for asset in named]
    either = " or " if language == "english" else " ya "
    return None, QUESTIONS["which"][language].format(assets=either.join(names))


def drop_asset_words(words):
    for pattern in [r"[a-z]{2} ?\d{3}", *PLACES_AND_NAMES.values(), *EQUIPMENT.values()]:
        words = re.sub(rf"\b(?:{pattern})\b", "", words)
    return " ".join(words.split())


def find_job(words, jobs):
    """Return (job type, matched words) for the first rule that fits."""
    allowed = {job["job_type"]: job for job in jobs}
    for job_type, pattern in JOB_RULES:
        matched = find(pattern, words)
        if matched and job_type in allowed:
            return allowed[job_type], matched
    return None, ""


def choose_trade(words, job):
    if len(job["trades"]) == 1:
        return job["trades"][0]
    if job["job_type"] == "ADJUST":
        return "INST" if find(INSTRUMENT, words) else "MECH"
    return "MECH" if find(MECHANICAL_CAUSE, words) else "ELEC"


def choose_service_level(words, matched, job, asset):
    """The levels of config.py. "Horn not working" does not mean the asset has stopped."""
    if job["job_type"] in ("SERVICE", "INSPECT"):
        return 4
    stopped = job["job_type"] == "BREAKDOWN" or find(STOPPED, words.replace(matched, " "))
    critical = asset["criticality"] == "High"
    if stopped and critical:
        return 1
    return 2 if stopped or critical else 3


def find_parts(words, parts):
    """Parts that the request names together with a word such as "worn" or "need"."""
    found = []
    for part in parts:
        name = PART_WORDS[part["name"]]
        if find(rf"(?:{name}) (?:\w+ ){{0,4}}(?:{PART_NEEDED})", words) \
                or find(rf"(?:{PART_NEEDED}) (?:\w+ ){{0,4}}(?:{name})", words):
            found.append({"part": part["part"], "quantity": find_quantity(name, words)})
    return found


def find_quantity(name, words):
    number = find(rf"(?:\d+|{'|'.join(NUMBERS)}) (?:(?:{NEW}) )?(?:{name})", words).split(" ")[0]
    if number == "do" and find(rf"(?:{VERB_BEFORE_DO}) do (?:{name})", words):
        return 1
    quantity = int(number) if number.isdigit() else NUMBERS.get(number, 1)
    return quantity if 1 <= quantity <= MAX_PART_QUANTITY else 1


def is_same_problem(words, job, order, parts):
    """Same job type. If the request names a part, the work order must name it too."""
    if order["job_type"] != job["job_type"]:
        return False
    named = [PART_WORDS[part["name"]] for part in parts if find(PART_WORDS[part["name"]], words)]
    description = plain_words(order["description"])
    return not named or any(find(name, description) for name in named)
