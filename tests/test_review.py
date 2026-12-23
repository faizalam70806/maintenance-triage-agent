"""Review decisions, work orders, the outbox and the decision log."""
import contextlib
import io
import sqlite3
import unittest
from unittest import mock

from triage_agent import demo
from triage_agent.__main__ import main
from triage_agent.agent import run_agent, triage_request
from triage_agent.offline_rules import OfflinePlanner
from triage_agent.records import (decision_log, start_run, undecided_requests,
                                  waiting_proposals)
from triage_agent.review import decide, describe_proposal, review_all

from .helpers import DatabaseTest


def scripted(*answers):
    answers = iter(answers)
    return lambda question: next(answers)


class ReviewTest(DatabaseTest):
    def setUp(self):
        super().setUp()
        self.outbox = self.folder / "outbox"
        self.shown = []
        run_agent(self.db, self.read_db, OfflinePlanner(), "dev", undecided_requests(self.db))

    def proposal(self, request_id):
        return next(row for row in waiting_proposals(self.db) if row["request_id"] == request_id)

    def decide(self, request_id, *answers):
        return decide(self.db, self.outbox, "Asha", self.proposal(request_id),
                      scripted(*answers), self.shown.append)

    def rows(self, query):
        return [tuple(row) for row in self.db.execute(query)]

    def test_approve_new_creates_a_work_order_with_requested_parts(self):
        self.decide("D14", "a")
        self.assertEqual(
            self.rows("SELECT work_order, asset, job_type, trade, service_level, status "
                      "FROM work_orders WHERE from_review = 1"),
            [("WO-9001", "CV-203", "MECH-PART", "MECH", 3, "Open")])
        self.assertEqual(self.rows("SELECT * FROM work_order_parts"),
                         [("WO-9001", "SP-2002", 4, "requested")])
        self.assertEqual(self.rows("SELECT * FROM request_work_orders"), [("D14", "WO-9001")])
        # Requested only: the stock does not change.
        self.assertEqual(self.rows("SELECT in_stock FROM spare_parts WHERE part = 'SP-2002'"),
                         [(12,)])
        [row] = decision_log(self.db)
        self.assertEqual((row["reviewer"], row["decision"], row["result"], row["model"]),
                         ("Asha", "approved", "WO-9001", "offline rules"))

    def test_approve_link_attaches_the_request(self):
        self.decide("D03", "a")
        self.assertEqual(self.rows("SELECT * FROM request_work_orders"), [("D03", "WO-5002")])
        self.assertEqual(self.rows("SELECT * FROM work_orders WHERE from_review = 1"), [])

    def test_approve_ask_writes_the_question(self):
        self.decide("D18", "a")
        [file] = self.outbox.iterdir()
        self.assertIn("Request D18: pump me problem hai dekh lo", file.read_text())
        self.assertIn("Kaunsa wala", file.read_text())
        self.assertEqual(decision_log(self.db)[0]["result"], f"outbox/{file.name}")

    def test_reject_changes_nothing_but_the_log(self):
        self.decide("D14", "r", "", "Already done")  # empty reason: asked again
        self.assertEqual(self.rows("SELECT * FROM request_work_orders"), [])
        [row] = decision_log(self.db)
        self.assertEqual((row["decision"], row["reason"], row["answer"], row["result"]),
                         ("rejected", "Already done", None, "nothing"))

    def test_edit_keeps_the_original_proposal(self):
        self.decide("D28", "e", "", "", "", "", "2", "SP-4002:1", "", "Only one is worn")
        self.assertEqual(self.rows("SELECT service_level FROM work_orders WHERE from_review = 1"),
                         [(2,)])
        self.assertEqual(self.rows("SELECT quantity FROM work_order_parts"), [(1,)])
        self.assertEqual(self.rows("SELECT service_level, parts FROM proposals "
                                   "WHERE request_id = 'D28'"),
                         [(3, '[{"part": "SP-4002", "quantity": 2}]')])
        [row] = decision_log(self.db)
        self.assertEqual((row["decision"], row["reason"]), ("edited", "Only one is worn"))

    def test_edit_can_change_a_question_into_a_work_order(self):
        self.decide("D04", "e", "new", "FL-401", "BREAKDOWN", "ELEC", "2", "", "Will not start",
                    "The caller said it is the warehouse truck")
        self.assertEqual(self.rows("SELECT asset FROM work_orders WHERE from_review = 1"),
                         [("FL-401",)])

    def test_a_wrong_edit_is_refused(self):
        self.decide("D28", "e", "", "", "BELT", "", "", "2 tyres", "", "s")
        self.assertIn("'BELT' is not allowed for FL-402", self.shown[0])
        self.assertIn("parts must be a list", self.shown[0])
        self.assertEqual(decision_log(self.db), [])

    def test_a_work_order_that_was_closed_meanwhile_is_refused(self):
        self.db.execute("UPDATE work_orders SET status = 'Closed' WHERE work_order = 'WO-5002'")
        self.decide("D03", "a", "s")
        self.assertIn("WO-5002 is not open", self.shown[0])

    def test_safety_first_then_critical_assets(self):
        order = [row["request_id"] for row in waiting_proposals(self.db)]
        # D15 and D29 have no clear asset and still come before every other request.
        self.assertEqual(set(order[:6]), {"D06", "D12", "D21", "D22", "D15", "D29"})
        self.assertEqual(order[6:9], ["D02", "D24", "D27"])  # High criticality, level 1

    def test_a_safety_request_in_manual_work_is_not_lost(self):
        class BrokenPlanner(OfflinePlanner):
            def propose(self, text, tools):
                return {"action": "order everything"}

        run_id = start_run(self.db, "dev", BrokenPlanner())
        triage_request(self.db, self.read_db, OfflinePlanner(), run_id, "D01", "pump 101 leak")
        triage_request(self.db, self.read_db, BrokenPlanner(), run_id, "X1", "aag lagi hai")
        first = waiting_proposals(self.db)[0]
        self.assertEqual((first["request_id"], first["action"], first["service_level"]),
                         ("X1", "manual", 1))
        self.assertIn("Needs manual work", describe_proposal(self.db, first))
        # It cannot be approved, but a person can fill it in.
        self.decide("X1", "a", "e", "ask", "Kahan aag lagi hai?", "Called back")
        self.assertEqual(decision_log(self.db)[0]["decision"], "edited")

    def test_review_shows_the_request_next_to_the_proposal(self):
        review_all(self.db, self.outbox, "Asha", lambda question: "s", self.shown.append)
        text = "\n".join(self.shown)
        self.assertIn("Request D22: compressor me aag lag gayi plant 1 me!!!", text)
        self.assertIn("SAFETY         fire (aag)", text)
        self.assertIn("SP-4002 Forklift tyre x 2 (1 in stock - NOT ENOUGH)", text)
        self.assertIn("Already open   WO-5005 INSPECT: Yearly panel inspection", text)

    def test_a_decided_request_is_not_proposed_again(self):
        self.decide("D14", "a")
        self.assertEqual(len(waiting_proposals(self.db)), 29)
        self.assertNotIn("D14", [row["request_id"] for row in undecided_requests(self.db)])

    def test_a_request_belongs_to_only_one_work_order(self):
        self.decide("D14", "a")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO request_work_orders VALUES ('D14', 'WO-5002')")

    def test_log_rows_cannot_be_changed_or_deleted(self):
        self.decide("D14", "a")
        for command in ("UPDATE decisions SET reviewer = 'x'", "DELETE FROM decisions",
                        "DELETE FROM proposals", "DELETE FROM steps", "DELETE FROM runs"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "only gets new rows"):
                self.db.execute(command)

    def test_nothing_is_saved_if_the_file_cannot_be_written(self):
        self.outbox.mkdir()
        path = self.outbox / f"{self.proposal('D18')['proposal_id']:04d}-D18.txt"
        path.write_text("old")
        with self.assertRaises(FileExistsError):
            self.decide("D18", "a")
        self.assertEqual((path.read_text(), decision_log(self.db)), ("old", []))


class CommandTest(DatabaseTest):
    def run_command(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main(list(arguments), folder=self.folder)
        return output.getvalue()

    def test_demo(self):
        with mock.patch.object(demo, "DEMO_DIR", self.folder / "demo_output"):
            output = self.run_command("demo")
        self.assertIn("offline mode, no AI used", output)
        self.assertIn("Development requests: 30", output)
        self.assertEqual(len(list((self.folder / "demo_output/outbox").iterdir())), 2)

    def test_triage_then_log(self):
        self.assertIn("  ! D29  ask   Kaunsi machine", self.run_command("triage"))
        self.assertEqual(self.run_command("log"), "Decision log\n")

    def test_review_needs_proposals(self):
        with self.assertRaisesRegex(SystemExit, "no proposals yet"):
            self.run_command("review", "--reviewer", "Asha")


if __name__ == "__main__":
    unittest.main()
