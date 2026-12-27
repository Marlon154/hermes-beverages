import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest
from support import store_module

BeverageError, Store = store_module.BeverageError, store_module.Store
RIESLING = {"name": "Riesling", "type": "wine", "producer": "Example Winery", "vintage": 2022, "volume_ml": 750}


def add(store, **fields):
    return store.add({"name": "A", "type": "wine", **fields})["item"]


def code(call, *args, **options) -> str:
    with pytest.raises(BeverageError) as caught:
        call(*args, **options)
    return caught.value.code


def test_a_name_and_a_type_are_enough(store):
    item = add(store, name="  Pils ", type="beer")
    assert item["name"] == "Pils" and item["quantity"] == 1 and item["currency"] == "EUR"
    assert [item[field] for field in ("vintage", "volume_ml", "price_cents")] == [None] * 3
    assert [item[field] for field in ("producer", "grape", "notes")] == [""] * 3
    assert item["created_at"] == item["updated_at"] and item["created_at"].endswith("+00:00")
    assert item == store.get(item["id"]) == store.list()[0]


def test_the_same_bottle_raises_the_count(store):
    first = add(store, **RIESLING, quantity=3)
    again = store.add({"name": "RIESLING", "type": "wine", "producer": "example  winery ", "vintage": "2022",
                       "volume_ml": 750.0, "quantity": 2})
    assert again == {"item": store.get(first["id"]), "existed": True, "kept": []}
    assert again["item"]["quantity"] == 5 and again["item"]["name"] == "Riesling"
    for other in ({"name": "Rieslaner"}, {"producer": "Other"}, {"producer": ""}, {"vintage": 2023},
                  {"vintage": None}, {"volume_ml": 375}, {"volume_ml": None}):
        assert store.add({**RIESLING, **other})["existed"] is False
    assert len(store.list()) == 8


def test_upper_and_lower_case_of_umlauts_match(store):
    add(store, name="Weißburgunder", producer="Müller")
    for name, producer in (("WEISSBURGUNDER", "MÜLLER"), ("weißburgunder", "Mu\u0308ller")):
        assert store.add({"name": name, "type": "wine", "producer": producer})["existed"] is True


def test_adding_again_fills_gaps_but_changes_nothing(store):
    item = add(store, price="9.50", notes="dry")
    again = store.add({"name": "a", "type": "sparkling", "price": "11", "grape": "Riesling", "notes": "dry"})
    assert again["kept"] == ["price", "type"]
    assert again["item"]["price_cents"] == 950 and again["item"]["type"] == "wine"
    assert again["item"]["grape"] == "Riesling" and again["item"]["id"] == item["id"]
    add(store, name="B")
    assert store.add({"name": "B", "type": "wine", "price": "5", "currency": "chf"})["item"]["currency"] == "CHF"


def test_taking_bottles_out(store):
    item = add(store, quantity=3)
    assert store.change_count(item["id"], -1)["quantity"] == 2
    assert code(store.change_count, item["id"], -3) == "not_enough"
    assert store.get(item["id"])["quantity"] == 2
    assert store.change_count(item["id"], -2)["quantity"] == 0
    assert code(store.change_count, item["id"], -1) == "none_left"
    assert store.change_count(item["id"], "4")["quantity"] == 4
    assert code(store.change_count, item["id"], 99_996) == "bad_quantity"
    for by in (0, None, "", "x", 1.5, True, 10**30):
        assert code(store.change_count, item["id"], by) == "bad_change"
    for quantity in (0, -1, None, "x", 1.5):
        assert code(store.take, item["id"], quantity) == "bad_change"
    assert code(store.take, 99) == "not_found"
    assert store.get(item["id"])["quantity"] == 4 and store.take(item["id"])["quantity"] == 3


def test_changes_at_the_same_time_do_not_get_lost(store):
    item = add(store, quantity=25)

    def take(_):
        try:
            Store(store.data_dir).change_count(item["id"], -1)
            return 1
        except BeverageError:
            return 0

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(take, range(40))) == 25
        assert store.get(item["id"])["quantity"] == 0
        list(pool.map(lambda _: Store(store.data_dir).add({"name": "New", "type": "beer"}), range(20)))
    assert [(item["name"], item["quantity"]) for item in store.list()] == [("New", 20)]


def test_empty_entries_are_kept_and_can_be_restocked(store):
    item = add(store, **RIESLING)
    store.change_count(item["id"], -1)
    assert store.list() == [] and store.summary()["bottles"] == 0
    assert [entry["id"] for entry in store.list(stock="empty")] == [item["id"]]
    assert len(store.list(stock="all")) == 1
    assert add(store, **RIESLING, quantity=2)["id"] == item["id"]
    assert store.list()[0]["quantity"] == 2 and store.list(stock="empty") == []


def test_list_order_search_and_filter(store):
    add(store, name="Pils", type="beer", notes="Cellar")
    add(store, name="spätburgunder", producer="Müller", vintage=2020)
    add(store, name="Merlot", vintage=2021, grape="Merlot", notes="red")
    add(store, name="Merlot", vintage=2019)
    assert [(item["name"], item["vintage"]) for item in store.list()] == [
        ("Merlot", 2019), ("Merlot", 2021), ("spätburgunder", 2020), ("Pils", None)]
    for query, names in {
        "MÜLLER": ["spätburgunder"], "merlot 2021": ["Merlot"], "red": ["Merlot"], "beer": ["Pils"], "cellar": ["Pils"],
        "müller merlot": [], "%": [], " ": ["Merlot", "Merlot", "spätburgunder", "Pils"],
    }.items():
        assert [item["name"] for item in store.list(query=query)] == names, query
    assert [item["name"] for item in store.list(type="beer")] == ["Pils"]
    assert store.list(type="beer", query="merlot") == []
    assert code(store.list, type="water") == "bad_type"
    assert code(store.list, stock="some") == "bad_stock"


def test_summary_never_mixes_currencies(store):
    add(store, name="A", quantity=3, price="9.50")
    add(store, name="B", quantity=2, price="10", currency="CHF")
    add(store, name="C", quantity=4, type="beer")
    add(store, name="D", quantity=1, price="0")
    add(store, name="E", quantity=0, price="100")
    assert store.summary() == {
        "bottles": 10,
        "by_type": {"wine": 6, "beer": 4},
        "values": [{"currency": "EUR", "cents": 2850, "bottles": 4}, {"currency": "CHF", "cents": 2000, "bottles": 2}],
        "bottles_without_price": 4,
    }


@pytest.mark.parametrize(("value", "cents"), [
    ("9.50", 950), ("9,5", 950), ("7", 700), (9.5, 950), (0.29, 29), (12, 1200), ("0", 0)])
def test_prices(store, value, cents):
    assert add(store, price=value)["price_cents"] == cents
    assert store_module.parse_price(store_module.format_price(cents)) == cents


@pytest.mark.parametrize(("fields", "expected"), [
    ({"name": " "}, "required"), ({"name": None}, "required"), ({"type": ""}, "required"),
    ({"type": "red wine"}, "bad_type"), ({"type": ["wine"]}, "bad_type"),
    ({"name": 5}, "not_text"), ({"name": "x" * 201}, "too_long"), ({"notes": "x" * 4001}, "too_long"),
    ({"quantity": -1}, "bad_quantity"), ({"quantity": 1.5}, "bad_quantity"), ({"quantity": "many"}, "bad_quantity"),
    ({"quantity": True}, "bad_quantity"), ({"quantity": 100_000}, "bad_quantity"),
    ({"vintage": 22}, "bad_vintage"), ({"vintage": "NV"}, "bad_vintage"), ({"vintage": 2022.5}, "bad_vintage"),
    ({"volume_ml": 0.75}, "bad_volume"), ({"volume_ml": 0}, "bad_volume"), ({"volume_ml": 10**30}, "bad_volume"),
    ({"price": "1.234"}, "bad_price"), ({"price": "-5"}, "bad_price"), ({"price": "9.50 €"}, "bad_price"),
    ({"price": True}, "bad_price"), ({"price": "٣"}, "bad_price"), ({"price": float("nan")}, "bad_price"),
    ({"currency": "Euro"}, "bad_currency"), ({"currency": 978}, "bad_currency"),
    ({"colour": "red"}, "unknown_field"), ({"id": 1}, "unknown_field"),
])
def test_bad_input_saves_nothing(store, fields, expected):
    assert code(store.add, {"name": "A", "type": "wine", **fields}) == expected
    assert store.list(stock="all") == []


def test_every_error_has_a_text_that_fits_its_values(store):
    for error, text in store_module.ERRORS.items():
        values = {"field": "name", "max": 5, "min": 1, "id": 3, "name": "A", "left": 2, "query": "x"}
        assert "{" not in str(BeverageError(error, **values)), text


def test_update(store):
    item = add(store, **RIESLING, price="9.50", grape="Riesling")
    changed = store.update(item["id"], {"price": "", "vintage": None, "notes": " a\nb ", "quantity": 7, "grape": ""})
    assert [changed[field] for field in ("price_cents", "vintage", "notes", "quantity", "grape")] == [
        None, None, "a\nb", 7, ""]
    assert changed["producer"] == "Example Winery" and changed["created_at"] == item["created_at"]
    assert store.add({**RIESLING, "vintage": None})["existed"] is True  # the changed entry is found by its new details
    assert store.add(RIESLING)["existed"] is False
    assert code(store.update, item["id"], {}) == "nothing_to_change"
    assert code(store.update, item["id"], {"name": ""}) == "required"
    assert code(store.update, item["id"], {"quantity": None}) == "bad_quantity"
    assert code(store.update, 99, {"name": "B"}) == "not_found"


def test_update_does_not_create_the_same_bottle_twice(store):
    first, second = add(store, name="A"), add(store, name="B")
    with pytest.raises(BeverageError, match=rf"already have this bottle: A \(entry {first['id']}\)"):
        store.update(second["id"], {"name": "a"})
    assert store.get(second["id"]) == second
    assert store.update(first["id"], {"name": "a"})["name"] == "a"


def test_delete(store):
    item = add(store)
    store.delete(item["id"])
    assert store.list(stock="all") == [] and code(store.get, item["id"]) == "not_found"
    assert code(store.delete, item["id"]) == "not_found"
    assert add(store)["id"] > item["id"]  # an old chat message must not point to a new bottle


@pytest.mark.parametrize("item_id", [None, "x", 1.5, [1], 10**30, -1])
def test_strange_ids_are_not_found(store, item_id):
    for call in (store.get, store.delete):
        assert code(call, item_id) == "not_found"


def test_labels():
    item = {"name": "A", "vintage": None, "producer": "", "volume_ml": None}
    assert store_module.label(item) == "A"
    assert store_module.label({**item, "vintage": 2022}) == "A 2022"
    assert store_module.label({**item, "producer": "P", "volume_ml": 375}) == "A (P, 375 ml)"


def test_the_database_refuses_what_validation_would_miss(store):
    item = add(store)
    with closing(store.connect()) as conn:
        for change in ("quantity = -1", "quantity = 1.5", "type = 'water'", "price_cents = -1", "name = ''"):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(f"UPDATE items SET {change}")
    assert store.get(item["id"]) == item


def test_data_is_private_and_newer_schemas_are_refused(store):
    assert store.data_dir.stat().st_mode & 0o777 == 0o700
    assert store.db_path.stat().st_mode & 0o777 == 0o600
    with closing(sqlite3.connect(store.db_path)) as conn:
        conn.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError, match="newer"):
        Store(store.data_dir)


def test_items_can_be_sent_as_json(store):
    assert json.loads(json.dumps(add(store, **RIESLING))) == store.list()[0]
