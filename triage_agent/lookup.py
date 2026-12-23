"""Small read queries, shared by the tools, the checks and the review."""


def find_asset(db, asset):
    return db.execute("SELECT * FROM assets WHERE asset = ?", (asset,)).fetchone()


def find_part(db, part):
    return db.execute("SELECT * FROM spare_parts WHERE part = ?", (part,)).fetchone()


def find_work_order(db, work_order):
    return db.execute("SELECT * FROM work_orders WHERE work_order = ?",
                      (work_order,)).fetchone()


def find_open_work_orders(db, asset):
    return db.execute("SELECT * FROM work_orders WHERE asset = ? AND status = 'Open' "
                      "ORDER BY work_order", (asset,)).fetchall()


def find_job_type(db, job_type):
    return db.execute("SELECT * FROM job_types WHERE job_type = ?", (job_type,)).fetchone()


def find_allowed_trades(db, asset_type):
    """{job type: [trades]} for one asset type, in the order of job_types.csv."""
    allowed = {}
    for row in db.execute("""
        SELECT asset_type_jobs.job_type, trade
        FROM asset_type_jobs JOIN job_types USING (job_type)
        WHERE asset_type = ?
        ORDER BY job_types.rowid, trade
    """, (asset_type,)):
        allowed.setdefault(row["job_type"], []).append(row["trade"])
    return allowed
