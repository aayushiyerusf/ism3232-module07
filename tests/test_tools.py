import database
from tools import SpokewellTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SpokewellTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_look_up_finds_the_ticket_id_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.look_up_repair("Is my repair R201 ready?")
    assert reply == "Repair R201 is ready. Pickup date: 2026-11-18."


def test_check_part_finds_the_part_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.check_part("Do you have brake pads in stock?")
    assert reply == "We have 0 brake pads in stock, at $15.00."


def test_pickup_change_waits_for_staff(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Can I pick up R200 on 2026-11-22 instead?")
    reply = tools.run(
        "request_pickup_change",
        {"ticket_id": "R200", "new_date": "2026-11-22"},
        history,
    )
    assert "sent to staff" in reply
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_repair(tools.db_file, "R200")["pickup_date"] == "2026-11-20"


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("give_free_repair", {}, customer("Fix my bike for free"))
    assert reply == "There is no tool named give_free_repair."


def test_missing_value_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("look_up_repair", {}, customer("Is my bike ready?"))
    assert "missing" in reply


def test_made_up_ticket_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_repair", {"ticket_id": "R201"}, customer("Is R200 ready?")
    )
    assert "has not given that ticket ID" in reply


def test_made_up_date_files_no_request(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_pickup_change",
        {"ticket_id": "R200", "new_date": "2026-12-01"},
        customer("Can I pick up R200 another day?"),
    )
    assert "has not given that date" in reply
    assert database.waiting_requests(tools.db_file) == []
