"""The sample data and the labels of the development requests."""
import unittest

from triage_agent.config import DATA_DIR, PROJECT_DIR
from triage_agent.database import load_data, read_csv
from triage_agent.labels import find_label_errors, parse_parts, read_requests

from .helpers import DatabaseTest


class DataTest(DatabaseTest):
    def test_development_labels_pass_the_checks(self):
        self.assertEqual(find_label_errors(self.read_db, read_requests("dev")), [])

    def test_half_of_the_requests_are_hinglish(self):
        languages = [row["language"] for row in read_requests("dev")]
        self.assertEqual((languages.count("english"), languages.count("hinglish")), (15, 15))

    def test_label_mistakes_are_found(self):
        row = {"request_id": "T1", "language": "hindi", "text": "x", "action": "new",
               "asset": "PU-101", "job_type": "BELT", "trade": "MECH", "service_level": "3",
               "parts": "", "work_order": "", "safety": "yes"}
        errors = "\n".join(find_label_errors(self.read_db, [row, row]))
        for message in ("language must be", "'BELT' is not allowed", "always has service level 1",
                        "used twice"):
            self.assertIn(message, errors)

    def test_the_test_file_has_no_label_mistakes(self):
        # Also checks the example rows, and later the requests that replace them.
        rows = read_csv(DATA_DIR / "test_requests.csv")
        self.assertGreaterEqual(len(rows), 3)
        self.assertEqual(find_label_errors(self.read_db, rows), [])

    def test_the_labelling_guide_lists_every_code(self):
        guide = (PROJECT_DIR / "docs" / "LABELLING.md").read_text(encoding="utf-8")
        for table in ("assets", "job_types", "spare_parts", "asset_type_jobs"):
            for row in read_csv(DATA_DIR / f"{table}.csv"):
                self.assertIn(f"`{next(iter(row.values()))}`", guide)
        for row in read_csv(DATA_DIR / "job_types.csv"):
            self.assertIn(row["use_when"], guide)

    def test_parts_format(self):
        self.assertEqual(parse_parts("SP-1:2; SP-2:1"),
                         [{"part": "SP-1", "quantity": 2}, {"part": "SP-2", "quantity": 1}])
        with self.assertRaisesRegex(ValueError, "Write parts like"):
            parse_parts("SP-1 x 2")

    def test_loading_again_keeps_work_orders_from_the_review(self):
        self.db.execute("INSERT INTO work_orders VALUES "
                        "('WO-9001', 'PU-101', 'LEAK', 'MECH', 2, 'Open', 'x', 1)")
        load_data(self.db)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM work_orders").fetchone()[0], 8)


if __name__ == "__main__":
    unittest.main()
