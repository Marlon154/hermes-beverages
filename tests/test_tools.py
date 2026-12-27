import json
import re

import pytest
from support import ROOT, plugin, store_module, tools


@pytest.fixture
def call(store, monkeypatch):
    monkeypatch.setattr(tools, "open_store", lambda: store)
    handlers = {schema["name"]: handler for schema, handler in tools.TOOLS}

    def run(tool, /, **args):
        answer = handlers[f"beverage_{tool}"](args, task_id="t")
        assert isinstance(answer, str)
        return json.loads(answer)

    return run


@pytest.fixture
def riesling(call):
    return call("add", name="Riesling", type="wine", producer="Example Winery", vintage=2022, price="9.50",
                quantity=3)["item"]


def test_add_saves_at_once_and_says_what_is_stored(call, store):
    answer = call("add", name="Riesling", type="wine", vintage=2022, price=9.5, quantity=3, grape="", volume_ml=None)
    assert answer["message"] == "Riesling 2022: 3 in stock" and answer["saved"] and answer["new_entry"]
    assert answer["item"] == {"id": 1, "name": "Riesling", "type": "wine", "quantity": 3, "vintage": 2022,
                              "price": "9.50", "currency": "EUR"}
    assert store.get(1)["price_cents"] == 950


def test_adding_a_known_bottle(call, riesling):
    answer = call("add", name="riesling", type="wine", producer="Example Winery", vintage=2022, price="11", quantity=2)
    assert answer["message"] == "Riesling 2022 (Example Winery): 5 in stock"
    assert answer["new_entry"] is False and answer["unchanged_details"] == ["price"] and "next" in answer
    assert answer["item"]["price"] == "9.50"


def test_a_new_entry_with_a_known_name_is_mentioned(call, riesling):
    answer = call("add", name="RIESLING", type="wine")
    assert answer["new_entry"] and [item["id"] for item in answer["same_name"]] == [riesling["id"]]
    assert "same_name" not in call("add", name="Merlot", type="wine")


def test_take(call, riesling):
    assert call("take", query="riesling")["message"] == "Riesling 2022 (Example Winery): 2 left"
    assert call("take", id=riesling["id"], quantity=5) == {"error": "Only 2 left.", "code": "not_enough"}
    assert call("take", id=riesling["id"], quantity=-1)["code"] == "bad_change"
    assert call("take", id=riesling["id"], quantity=2)["item"]["quantity"] == 0
    assert call("take", query="riesling")["code"] == "none_left"


def test_several_matches_change_nothing(call, store, riesling):
    call("add", name="Riesling", type="wine", vintage=2023)
    for answer in (call("take", query="riesling"), call("update", query="riesling", price="5")):
        assert answer["saved"] is False and "Ask the user" in answer["next"]
        assert {(item["id"], item["vintage"]) for item in answer["matches"]} == {(1, 2022), (2, 2023)}
    assert store.summary()["bottles"] == 4 and store.get(1)["price_cents"] == 950
    assert call("take", query="riesling 2023")["message"] == "Riesling 2023: 0 left"
    assert call("take", query="riesling")["item"]["id"] == riesling["id"]  # the empty one cannot be meant
    assert "matches" in call("update", query="riesling", price="5")  # but its details can still be changed


def test_an_entry_has_to_be_named(call, riesling):
    for tool in ("take", "update"):
        assert call(tool)["code"] == call(tool, query=" ")["code"] == "required"
        assert call(tool, query="merlot") == {"error": "No entry matches 'merlot'.", "code": "no_match"}
        assert call(tool, id=99, notes="x")["code"] == "not_found"


def test_update(call, riesling):
    answer = call("update", id=riesling["id"], price="12", notes="", vintage=None)
    assert answer["item"] == {**riesling, "price": "12.00"}
    answer = call("update", query="riesling", quantity=6, clear=["price", "vintage"])
    assert answer["message"] == "Riesling (Example Winery): 6 in stock" and "price" not in answer["item"]
    assert call("update", id=1)["code"] == "nothing_to_change"
    assert call("update", id=1, clear=["name"])["code"] == "required"


def test_list(call, riesling):
    call("add", name="Merlot", type="wine", notes="red", quantity=2)
    call("add", name="Pils", type="beer", price="1", currency="CHF", quantity=0)
    everything = call("list")
    assert [item["name"] for item in everything["items"]] == ["Merlot", "Riesling"]
    assert everything["bottles"] == 5 and everything["bottles_without_price"] == 2
    assert everything["values"] == [{"currency": "EUR", "value": "28.50"}]
    assert "cents" not in json.dumps(everything)
    assert [item["name"] for item in call("list", query="red", type="wine")["items"]] == ["Merlot"]
    assert [item["name"] for item in call("list", stock="empty")["items"]] == ["Pils"]
    assert "stock 'empty'" in call("list", query="pils")["next"] and "next" not in call("list", query="gin")
    assert call("list", query=2022)["bottles"] == 3
    assert call("list", type="water")["code"] == "bad_type"


def test_errors_are_json_and_nothing_is_raised(call, monkeypatch):
    assert call("add", name="A") == {"error": "type is required.", "code": "required"}
    assert call("add", name="A", type="wine", colour="red")["code"] == "unknown_field"
    for schema, handler in tools.TOOLS:
        for args in (None, {}, [], "x", {"id": {}}, {"query": ["a"]}, {"name": object(), "type": "wine"}):
            assert isinstance(json.loads(handler(args)), dict), schema["name"]

    def broken():
        raise RuntimeError("boom")

    monkeypatch.setattr(tools, "open_store", broken)
    assert "boom" in call("list")["error"]


def test_schemas_fit_the_store():
    for schema, _ in tools.TOOLS:
        parameters = schema["parameters"]
        assert set(parameters["required"]) <= set(parameters["properties"])
    assert set(tools.schemas.ADD["parameters"]["properties"]) == set(store_module.FIELDS)
    assert set(tools.schemas.UPDATE["parameters"]["properties"]) == {*store_module.FIELDS, "id", "query", "clear"}


def test_manifest_and_skill_match_what_is_registered():
    class Context:
        def __init__(self):
            self.tools, self.skills, self.commands = [], [], []

        def register_tool(self, name, **_):
            self.tools.append(name)

        def register_cli_command(self, name, *_):
            self.commands.append(name)

        def register_skill(self, name, path, description):
            assert f'\ndescription: "{description}"\n' in path.read_text()
            assert set(re.findall(r"`(beverage_\w+)`", path.read_text())) == set(self.tools)
            self.skills.append(name)

    context = Context()
    plugin.register(context)
    manifest = (ROOT / "plugin.yaml").read_text()
    assert context.tools == re.findall(r"^  - (beverage_\w+)$", manifest, re.M)
    assert context.skills == context.commands == ["beverages"]
    assert not any("delete" in name for name in context.tools)
