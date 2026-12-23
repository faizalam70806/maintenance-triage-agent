"""Creates the SQLite database and loads the CSV files into it."""
import csv
import sqlite3
from pathlib import Path

from .config import DATA_DIR

SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    asset                TEXT PRIMARY KEY,
    name                 TEXT NOT NULL,
    asset_type           TEXT NOT NULL,
    functional_location  TEXT NOT NULL,
    criticality          TEXT NOT NULL CHECK (criticality IN ('High', 'Medium', 'Low'))
);

CREATE TABLE IF NOT EXISTS job_types (
    job_type  TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    use_when  TEXT NOT NULL
);

-- Which job types an asset type allows, and which trades fit each of them.
CREATE TABLE IF NOT EXISTS asset_type_jobs (
    asset_type  TEXT NOT NULL,
    job_type    TEXT NOT NULL,
    trade       TEXT NOT NULL,
    PRIMARY KEY (asset_type, job_type, trade)
);

CREATE TABLE IF NOT EXISTS spare_parts (
    part        TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    asset_type  TEXT NOT NULL,
    in_stock    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS work_orders (
    work_order     TEXT PRIMARY KEY,
    asset          TEXT NOT NULL,
    job_type       TEXT NOT NULL,
    trade          TEXT NOT NULL,
    service_level  INTEGER NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('Open', 'Closed')),
    description    TEXT NOT NULL,
    from_review    INTEGER NOT NULL DEFAULT 0   -- 1 if an approved proposal created it
);

CREATE TABLE IF NOT EXISTS work_order_parts (
    work_order  TEXT NOT NULL,
    part        TEXT NOT NULL,
    quantity    INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'requested',
    PRIMARY KEY (work_order, part)
);

-- Only the text. The expected answers stay in the CSV file, out of the agent's reach.
CREATE TABLE IF NOT EXISTS requests (
    request_id  TEXT PRIMARY KEY,
    text        TEXT NOT NULL
);

-- Several requests can belong to one work order, but a request belongs to only one.
CREATE TABLE IF NOT EXISTS request_work_orders (
    request_id  TEXT PRIMARY KEY,
    work_order  TEXT NOT NULL
);
"""


def open_database(path):
    """Open the database for reading and writing, and create missing tables."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def open_read_only(path):
    """A second connection for the agent. SQLite refuses every write on it."""
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def read_csv(path):
    # utf-8-sig also reads files that Excel saved with a byte order mark.
    with open(path, newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


def load_data(db, data_dir=DATA_DIR):
    """Replace the sample data. Work orders created in the review are kept."""
    with db:
        db.execute("DELETE FROM work_orders WHERE from_review = 0")
        for table in ("assets", "job_types", "asset_type_jobs", "spare_parts"):
            db.execute(f"DELETE FROM {table}")
        for table in ("assets", "job_types", "asset_type_jobs", "spare_parts", "work_orders"):
            insert_rows(db, table, read_csv(data_dir / f"{table}.csv"))
        stop_on_unknown_codes(db)


def load_requests(db, requests):
    with db:
        db.execute("DELETE FROM requests")
        db.executemany("INSERT INTO requests VALUES (?, ?)",
                       [(row["request_id"], row["text"]) for row in requests])


def insert_rows(db, table, rows):
    """The CSV headers are the column names."""
    names = list(rows[0])
    marks = ", ".join(f":{name}" for name in names)
    db.executemany(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({marks})", rows)


def stop_on_unknown_codes(db):
    """A typing mistake in a CSV file would otherwise hide a job type or a part."""
    row = db.execute("""
        SELECT 'job type ' || job_type AS problem FROM asset_type_jobs
        WHERE job_type NOT IN (SELECT job_type FROM job_types)
        UNION ALL
        SELECT 'asset type ' || asset_type FROM assets
        WHERE asset_type NOT IN (SELECT asset_type FROM asset_type_jobs)
        UNION ALL
        SELECT 'asset type ' || asset_type FROM spare_parts
        WHERE asset_type NOT IN (SELECT asset_type FROM assets)
        UNION ALL
        SELECT 'asset ' || asset FROM work_orders
        WHERE asset NOT IN (SELECT asset FROM assets)
    """).fetchone()
    if row:
        raise ValueError(f"Unknown {row['problem']} in the CSV files")
