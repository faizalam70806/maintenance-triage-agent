"""Shared by the tests: a fresh database file in a temporary folder."""
import tempfile
import unittest
from pathlib import Path

from triage_agent.database import load_data, load_requests, open_database, open_read_only
from triage_agent.labels import read_requests


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.db = open_database(self.folder / "agent.db")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA synchronous = OFF")  # a temporary file, so no need to wait
        load_data(self.db)
        load_requests(self.db, read_requests("dev"))
        self.read_db = open_read_only(self.folder / "agent.db")
        self.addCleanup(self.read_db.close)


def good_new(**changes):
    """A correct proposal for request D14: four worn rollers on the dispatch conveyor."""
    proposal = {
        "action": "new", "asset": "CV-203", "job_type": "MECH-PART", "trade": "MECH",
        "service_level": 3, "parts": [{"part": "SP-2002", "quantity": 4}],
        "summary": "Replace four worn rollers on the dispatch conveyor",
    }
    return {**proposal, **changes}
