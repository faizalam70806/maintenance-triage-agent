"""Turns a typed message into plain words that patterns can match."""
import re


def plain_words(text):
    """Lower case, no punctuation, single spaces: "Won't start!!" -> "wont start"."""
    text = re.sub(r"['’]", "", text.lower())
    return " ".join(re.findall(r"[a-z0-9]+", text))


def find(pattern, words):
    """Whole words only. Returns the matched text, or an empty string."""
    match = re.search(rf"\b(?:{pattern})\b", words)
    return match.group() if match else ""
