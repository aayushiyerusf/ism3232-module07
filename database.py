# database.py
# Author: Aayush Iyer

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_repair(db_file, ticket_id):
    """Return one repair, or None if there is no repair with exactly this ticket ID."""
    return query_one(db_file, "SELECT * FROM repairs WHERE ticket_id = ?", (ticket_id,))


def find_part(db_file, name):
    """Return one part, or None if there is no part with exactly this name."""
    return query_one(db_file, "SELECT * FROM parts WHERE name = ?", (name,))


def part_names(db_file):
    """Return the name of every part, so a tool can find one inside a sentence."""
    names = []
    for row in query_all(db_file, "SELECT name FROM parts"):
        names.append(row["name"])
    return names


def add_change_request(db_file, ticket_id, new_value):
    """File a pickup date change for staff. Return the new request's number."""
    return change(
        db_file,
        "INSERT INTO change_requests (ticket_id, new_value) VALUES (?, ?)",
        (ticket_id, new_value),
    )


def find_request(db_file, number):
    """Return one change request, or None if there is no request with this number."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    """Return every change request that is still waiting for staff."""
    return query_all(
        db_file, "SELECT * FROM change_requests WHERE status = ?", ("waiting",)
    )


def approve_request(db_file, number):
    """Approve one waiting request: change the pickup date, then mark it approved."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE repairs SET pickup_date = ? WHERE ticket_id = ?",
        (request["new_value"], request["ticket_id"]),
    )
    change(
        db_file,
        "UPDATE change_requests SET status = ? WHERE number = ?",
        ("approved", number),
    )
    return f"Request {number} approved."


def reject_request(db_file, number):
    """Reject one waiting request. The repair does not change."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE change_requests SET status = ? WHERE number = ?",
        ("rejected", number),
    )
    return f"Request {number} rejected."


def all_repairs(db_file):
    """Return every repair, sorted by ticket ID."""
    return query_all(db_file, "SELECT * FROM repairs ORDER BY ticket_id")


def repairs_by_status(db_file):
    """Return how many repairs have each status."""
    sql = "SELECT status, COUNT(*) AS repairs FROM repairs GROUP BY status ORDER BY status"
    return query_all(db_file, sql)


def set_part_stock(db_file, name, stock):
    """Set how many of one part are in stock."""
    change(db_file, "UPDATE parts SET stock = ? WHERE name = ?", (stock, name))


def reset_database(db_file):
    """Delete all three tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS parts")
    conn.execute("DROP TABLE IF EXISTS repairs")
    conn.commit()
    conn.close()
    create_tables(db_file)
