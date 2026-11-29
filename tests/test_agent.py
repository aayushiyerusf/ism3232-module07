import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import SpokewellTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Spoke", "Be friendly.", SpokewellTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_repair", {"ticket_id": "R201"}),
            {"text": "Your kids bike R201 is ready."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Can I come get my bike? It's R201")
    assert bot.history[1]["content"] == "Repair R201 is ready. Pickup date: 2026-11-18."


def test_made_up_date_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_pickup_change",
                {"ticket_id": "R200", "new_date": "2026-12-01"},
            ),
            {"text": "What new date would you like?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("I want to change the pickup day for R200")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_payment_question_is_handed_to_a_person(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    assert "human" in bot.respond("Can I pay with a card over the phone?")


def test_fallback_answers_a_lookup_when_the_model_is_off(tmp_path):
    bot = make_bot(tmp_path, FallbackModel(SilentModel(), KeywordModel()))
    reply = bot.respond("Is my repair R200 ready?")
    assert reply == "Repair R200 is in repair. Pickup date: 2026-11-20."
