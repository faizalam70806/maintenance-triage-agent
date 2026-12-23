"""The whole offline flow in one command, with scripted review answers."""
import shutil

from .config import PROJECT_DIR

DEMO_DIR = PROJECT_DIR / "demo_output"

# The requests in the demo, and what the scripted reviewer types for each of them.
ANSWERS = {
    "D02": ["a"],
    "D03": ["a"],
    "D04": ["a"],
    "D06": ["a"],
    "D10": ["r", "Repaired this morning, the technician called"],
    "D28": ["e", "", "", "", "", "", "SP-4002:1", "",
            "Checked on site: only the left tyre is worn out"],
    "D29": ["a"],
    "D30": ["s"],
}


def scripted_ask(proposals):
    """Works like input(), but takes the next answer from the list and prints it."""
    answers = iter([answer for row in proposals for answer in ANSWERS[row["request_id"]]])

    def ask(question):
        answer = next(answers)
        print(f"{question}{answer}")
        return answer
    return ask


def fresh_demo_dir():
    """The demo has its own database and outbox, so it never touches the real ones."""
    if DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    DEMO_DIR.mkdir()
    return DEMO_DIR
