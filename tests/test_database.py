import database


def make_db(tmp_path):
    """Create a fresh database with the sample rows, in a folder only this test uses."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_find_repair_returns_a_dictionary(tmp_path):
    db_file = make_db(tmp_path)
    repair = database.find_repair(db_file, "R200")
    assert repair["status"] == "in repair"
    assert repair["pickup_date"] == "2026-11-20"


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    database.create_tables(db_file)
    assert len(database.all_repairs(db_file)) == 6
    assert len(database.part_names(db_file)) == 6


def test_find_repair_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_repair(db_file, "R2000") is None
    assert database.find_repair(db_file, "r200") is None


def test_sql_in_a_ticket_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_repair(db_file, "R200' OR '1'='1") is None


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)
    assert database.add_change_request(db_file, "R200", "2026-11-22") == 1
    assert database.add_change_request(db_file, "R201", "2026-11-23") == 2
    assert len(database.waiting_requests(db_file)) == 2
    assert database.find_repair(db_file, "R200")["pickup_date"] == "2026-11-20"


def test_approve_changes_the_pickup_date_once(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "R200", "2026-11-22")
    assert database.approve_request(db_file, 1) == "Request 1 approved."
    assert database.find_repair(db_file, "R200")["pickup_date"] == "2026-11-22"
    assert database.approve_request(db_file, 1) == "Request 1 is already approved."
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "R200", "2026-11-22")
    assert database.reject_request(db_file, 1) == "Request 1 rejected."
    assert database.approve_request(db_file, 1) == "Request 1 is already rejected."
    assert database.find_repair(db_file, "R200")["pickup_date"] == "2026-11-20"


def test_repairs_by_status_counts_repairs(tmp_path):
    db_file = make_db(tmp_path)
    report = database.repairs_by_status(db_file)
    assert report == [
        {"status": "in repair", "repairs": 2},
        {"status": "ready", "repairs": 2},
        {"status": "waiting for parts", "repairs": 2},
    ]


def test_set_part_stock(tmp_path):
    db_file = make_db(tmp_path)
    database.set_part_stock(db_file, "brake pads", 15)
    assert database.find_part(db_file, "brake pads")["stock"] == 15


def test_set_part_stock_leaves_other_parts_alone(tmp_path):
    db_file = make_db(tmp_path)
    database.set_part_stock(db_file, "brake pads", 15)
    assert database.find_part(db_file, "inner tube")["stock"] == 25
    assert database.find_part(db_file, "bike light")["stock"] == 0
