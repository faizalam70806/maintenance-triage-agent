"""The safety rule. It runs in code, after the planner, whatever the planner says.

Every pattern matches whole words only: "aag" (fire) is inside "aage" (ahead).
A word that is too common alone needs a second word next to it. For example,
"current" can be a motor current, but "current lagta hai" means a shock.
The list would rather flag too much than too little.
"""
import re

SAFETY_PATTERNS = {
    "fire": [
        r"fire", r"flames?", r"sparks?(?! plug)", r"sparking",
        r"aag", r"aa+g", r"ag lag\w*", r"chingari\w*",
    ],
    "smoke": [
        r"smok(?:e|ing)", r"smells? (?:of )?(?:burnt|burning)", r"(?:burnt|burning) smell",
        r"dhu+[wy]?a+n?",
        r"jal(?:ne|a|i) (?:hui )?(?:ki|ka) (?:smell|badbu|badboo|boo|bu)",
    ],
    "electric shock": [
        r"shock(?! absorber)s?", r"electrocut\w+",
        r"(?:current|karant|karent|bijli) (?:\w+ )?(?:lag|maa?r)(?:[aei]|t[aei]|ne)?",
        r"body (?:me|mein|main) current", r"(?:bijli ka )?jhatka lag\w*",
    ],
    "gas leak": [
        r"gas (?:\w+ ){0,2}(?:leak\w*|lik|smell|badbu|badboo|boo)",
        r"(?:leak\w*|smell\w*) (?:\w+ ){0,2}gas", r"gas nikal\w*",
    ],
    "injury": [
        r"injur(?:y|ed|ies)", r"hurt", r"bleeding", r"wound(?:ed)?",
        r"chott?", r"ghayal", r"[zj]akhmi", r"khoon",
        r"(?:hand|finger|leg|foot|arm) (?:\w+ ){0,2}(?:cut|crushed|caught|trapped|burnt)",
        r"(?:cut|crushed|caught|trapped|burnt) (?:\w+ ){0,2}(?:hand|finger|leg|foot|arm)",
        r"(?:haa?th|ungli|pair) (?:\w+ )?(?:kat[ai]?|dab|phas|fas|jal[ai]?)",
    ],
}


def plain_words(text):
    """Lower case, no punctuation, single spaces: "Won't start!!" -> "wont start"."""
    text = re.sub(r"['’]", "", text.lower())
    return " ".join(re.findall(r"[a-z0-9]+", text))


def find_safety_words(text):
    """Return for example "fire (aag)", or an empty string if nothing was found."""
    words = plain_words(text)
    found = []
    for problem, patterns in SAFETY_PATTERNS.items():
        match = re.search(rf"\b(?:{'|'.join(patterns)})\b", words)
        if match:
            found.append(f"{problem} ({match.group()})")
    return ", ".join(found)


def apply_safety_rule(text, proposal):
    """Add the safety flag. A safety request always gets service level 1."""
    safety = find_safety_words(text)
    if not safety:
        return {**proposal, "safety": ""}
    return {**proposal, "safety": safety, "service_level": 1}
