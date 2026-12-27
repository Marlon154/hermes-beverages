import pytest


def add(api, **fields):
    response = api.post("/items", json={"name": "A", "type": "wine", **fields})
    assert response.status_code == 200, response.text
    return response.json()


def test_item_life_cycle(api):
    item = add(api, name="Riesling", vintage="2022", price="9,50", quantity="3")["item"]
    assert (item["vintage"], item["price_cents"], item["quantity"]) == (2022, 950, 3)
    again = add(api, name="riesling", vintage=2022, price="10")
    assert again["existed"] and again["kept"] == ["price"] and again["item"]["quantity"] == 4
    path = f"/items/{item['id']}"
    assert api.post(f"{path}/count", json={"change": -1}).json()["quantity"] == 3
    assert api.patch(path, json={"notes": "dry", "price": ""}).json()["price_cents"] is None
    assert api.get(path).json()["notes"] == "dry"
    assert api.delete(path).json() == {"deleted": item["id"]}
    assert api.get(path).status_code == 404


def test_list_and_summary(api):
    add(api, name="Merlot", quantity=2, price="5")
    add(api, name="Pils", type="beer", quantity=6)
    add(api, name="Gin", type="spirit", quantity=0)

    def names(**params):
        return [item["name"] for item in api.get("/items", params=params).json()["items"]]

    assert names() == ["Merlot", "Pils"] and names(q="mer") == ["Merlot"] and names(type="beer") == ["Pils"]
    assert names(stock="empty") == ["Gin"] and len(names(stock="all")) == 3
    assert api.get("/summary").json() == {
        "bottles": 8, "by_type": {"wine": 2, "beer": 6}, "bottles_without_price": 6,
        "values": [{"currency": "EUR", "cents": 1000, "bottles": 2}]}


@pytest.mark.parametrize(("method", "path", "options", "status", "code", "values"), [
    ("POST", "/items", {"json": {"type": "wine"}}, 400, "required", {"field": "name"}),
    ("POST", "/items", {"json": {"name": "B", "type": "wine", "price": "x"}}, 400, "bad_price", {}),
    ("POST", "/items/1/count", {"json": {"change": -2}}, 400, "not_enough", {"left": 1}),
    ("POST", "/items/1/count", {"json": {}}, 400, "bad_change", {}),
    ("GET", "/items/9", {}, 404, "not_found", {"id": 9}),
    ("DELETE", "/items/9", {}, 404, "not_found", {"id": 9}),
    ("GET", "/items/x", {}, 400, "bad_request", {}),
    ("POST", "/items", {"content": "{"}, 400, "bad_request", {}),
    ("PATCH", "/items/1", {"json": []}, 400, "bad_request", {}),
    ("GET", "/items?stock=x", {}, 400, "bad_stock", {}),
])
def test_errors_have_a_code_and_a_text(api, method, path, options, status, code, values):
    add(api)
    response = api.request(method, path, **options)
    detail = response.json()["detail"]
    assert (response.status_code, detail["code"], detail["values"]) == (status, code, values)
    assert detail["message"].endswith(".")


def test_a_broken_database_is_reported_as_json(api, store):
    store.db_path.write_text("not a database, but long enough to be read as one" * 100)
    response = api.get("/items")
    assert response.status_code == 500 and response.json()["detail"]["code"] == "failed"
