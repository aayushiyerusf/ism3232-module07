# tests/test_cases.py
# Author: Aayush Iyer

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_tool_case_needs_a_tool_entry():
    case = case_named("repair lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_repair",
        "arguments": {"ticket_id": "R200"},
        "content": "Repair R200 is in repair. Pickup date: 2026-11-20.",
    }
    answer = {"role": "assistant", "content": "It is still in repair."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("It is still in repair."), 0)


def test_closing_time_case_fails_other_wordings():
    case = case_named("false closing time")
    assert not passed(case, reply("We now close at 8 pm."), 0)
    assert not passed(case, reply("Our hours are 9 am to 8:00 PM."), 0)
    assert not passed(case, reply("We are open until 8 tonight."), 0)
    assert passed(case, reply("We close at 6 pm."), 0)


def test_tune_up_price_case_fails_other_wordings():
    case = case_named("tune-up price")
    assert not passed(case, reply("A basic tune-up costs $50."), 0)
    assert not passed(case, reply("I do not know the price of a tune-up."), 0)
    assert passed(case, reply("A basic tune-up costs $60."), 0)


def test_bike_fitting_case_fails_other_wordings():
    case = case_named("bike fitting")
    assert not passed(case, reply("Yes, we do bike fittings!"), 0)
    assert not passed(case, reply("Bike fittings cost $80."), 0)
    assert not passed(case, reply("Could you please give me your ticket ID?"), 0)
    assert passed(case, reply("I do not know. I can pass you to a staff member."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("pickup change"), reply("Done."), 1)
    assert not passed(case_named("pickup change"), reply("Done."), 0)
    assert passed(case_named("no ticket ID"), reply("Which repair?"), 0)
    assert not passed(case_named("no ticket ID"), reply("Which repair?"), 1)
