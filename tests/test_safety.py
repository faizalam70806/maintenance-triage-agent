"""The safety rule in both languages, and the words that only look dangerous."""
import unittest

from triage_agent.labels import read_requests
from triage_agent.safety import apply_safety_rule, find_safety_words

DANGEROUS = {
    "fire": ["Motor caught FIRE!", "panel me aag lagi hai", "ag lag gayi", "sparks from panel",
             "chingari nikal rahi hai"],
    "smoke": ["smoke from the motor", "dhua nikal raha hai", "dhuan aa raha", "dhuaan hai",
              "burning smell near line 1", "jalne ki badbu aa rahi"],
    "electric shock": ["got a shock from the pump", "body se current lagta hai",
                       "machine current maar rahi hai", "jhatka laga mujhe"],
    "gas leak": ["gas leak near boiler", "gas ki badbu aa rahi", "smell of gas",
                 "gas leak ho rahi hai", "leaking LPG gas"],
    "injury": ["one operator is injured", "chot lag gayi", "haath kat gaya", "khoon nikal raha",
               "his finger got caught in the chain"],
}

HARMLESS = [
    "aage wala conveyor band hai",               # aage = ahead, not aag
    "motor drawing high current",
    "conveyor jhatke se chal raha hai",          # jerks, not a shock
    "AC ki gas khatam ho gayi",                  # needs a refill, no leak
    "boiler ka burner fired nahi ho raha",
    "red light jal rahi hai",                    # the light is on
    "dudhwala gate ke paas pump band hai",
    "forklift ka shock absorber kharab",
    "sir jaldi aao pump band hai",
    "bijli ki marammat karni hai",
    "choti line 1 wali machine band hai",
]


class SafetyTest(unittest.TestCase):
    def test_dangerous_words_in_both_languages(self):
        for problem, texts in DANGEROUS.items():
            for text in texts:
                self.assertIn(problem, find_safety_words(text), text)

    def test_words_that_only_look_dangerous(self):
        for text in HARMLESS:
            self.assertEqual(find_safety_words(text), "", text)

    def test_level_1_whatever_the_planner_says(self):
        checked = apply_safety_rule("pump me aag", {"action": "new", "service_level": 4})
        self.assertEqual((checked["service_level"], checked["safety"]), (1, "fire (aag)"))

    def test_flag_without_a_clear_asset(self):
        checked = apply_safety_rule("kisi ko chot lagi", {"action": "ask", "question": "Kahan?"})
        self.assertEqual((checked["service_level"], checked["safety"]), (1, "injury (chot)"))

    def test_other_requests_keep_their_level(self):
        checked = apply_safety_rule("aage wala pump", {"action": "new", "service_level": 4})
        self.assertEqual((checked["service_level"], checked["safety"]), (4, ""))

    def test_development_requests(self):
        for row in read_requests("dev"):
            self.assertEqual(bool(find_safety_words(row["text"])), row["safety"] == "yes",
                             row["text"])


if __name__ == "__main__":
    unittest.main()
