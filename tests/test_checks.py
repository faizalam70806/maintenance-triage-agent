"""Each check refuses a bad proposal."""
import sqlite3
import unittest

from triage_agent.checks import check_proposal

from .helpers import DatabaseTest, good_new


class CheckTest(DatabaseTest):
    def assert_refused(self, proposal, message):
        errors = check_proposal(self.read_db, proposal)
        self.assertTrue(any(message in error for error in errors), errors)

    def test_good_proposals_pass(self):
        for proposal in (good_new(), good_new(parts=[]),
                         {"action": "link", "asset": "CV-202", "work_order": "WO-5002"},
                         {"action": "ask", "question": "Kaunsa forklift hai?"}):
            self.assertEqual(check_proposal(self.read_db, proposal), [])

    def test_unknown_action(self):
        self.assert_refused({"action": "order"}, "must be new, link or ask")

    def test_unknown_asset(self):
        self.assert_refused(good_new(asset="CV-999"), "no asset 'CV-999'")

    def test_unknown_job_type(self):
        self.assert_refused(good_new(job_type="PAINT"), "'PAINT' is not allowed")

    def test_job_type_of_another_asset_type(self):
        # LEAK exists, but conveyors do not have it.
        self.assert_refused(good_new(job_type="LEAK"), "'LEAK' is not allowed for CV-203")

    def test_trade_does_not_fit_the_job_type(self):
        self.assert_refused(good_new(trade="ELEC"), "'ELEC' does not fit job type MECH-PART")

    def test_service_level(self):
        for level in (0, 5, "2", True, None):
            self.assert_refused(good_new(service_level=level), "service level must be")

    def test_unknown_part(self):
        self.assert_refused(good_new(parts=[{"part": "SP-0000", "quantity": 1}]),
                            "no spare part 'SP-0000'")

    def test_part_of_another_asset_type(self):
        self.assert_refused(good_new(parts=[{"part": "SP-1001", "quantity": 1}]),
                            "SP-1001 Mechanical seal is not a part for CV-203")

    def test_part_quantity(self):
        for quantity in (0, -1, 21, 1.5, "4"):
            self.assert_refused(good_new(parts=[{"part": "SP-2002", "quantity": quantity}]),
                                "quantity of SP-2002")

    def test_part_listed_twice(self):
        self.assert_refused(good_new(parts=[{"part": "SP-2002", "quantity": 1}] * 2),
                            "listed twice")

    def test_summary(self):
        self.assert_refused(good_new(summary=" "), "summary is missing")
        self.assert_refused(good_new(summary="One\nTwo"), "summary must be one line")
        self.assert_refused(good_new(summary="x" * 201), "summary is longer")

    def test_unknown_work_order(self):
        self.assert_refused({"action": "link", "asset": "CV-202", "work_order": "WO-1"},
                            "no work order 'WO-1'")

    def test_work_order_of_the_look_alike(self):
        # CV-201 and CV-202 are both called Infeed Conveyor.
        self.assert_refused({"action": "link", "asset": "CV-201", "work_order": "WO-5002"},
                            "WO-5002 is for CV-202, not CV-201")

    def test_closed_work_order(self):
        self.assert_refused({"action": "link", "asset": "PU-101", "work_order": "WO-5006"},
                            "WO-5006 is not open")

    def test_question(self):
        self.assert_refused({"action": "ask", "question": ""}, "question is missing")
        self.assert_refused({"action": "ask", "question": "Send details."}, "exactly one")
        self.assert_refused({"action": "ask", "question": "Which? Where?"}, "exactly one")

    def test_the_agent_connection_cannot_write(self):
        with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
            self.read_db.execute("DELETE FROM assets")


if __name__ == "__main__":
    unittest.main()
