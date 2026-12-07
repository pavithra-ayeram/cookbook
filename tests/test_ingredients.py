from .conftest import recipe_payload


def test_create_list_and_search(client, alice):
    created = client.post(
        "/api/ingredients", json={"name": "  Red  Onion ", "category": "Vegetable"}, headers=alice
    )
    assert created.status_code == 201, created.text
    assert created.json()["name"] == "red onion"
    assert created.json()["category"] == "vegetable"

    assert [i["name"] for i in client.get("/api/ingredients").json()] == ["red onion"]
    assert len(client.get("/api/ingredients?q=onion").json()) == 1
    assert client.get("/api/ingredients?q=zzz").json() == []


def test_duplicate_ingredient_is_a_409_not_a_500(client, alice):
    client.post("/api/ingredients", json={"name": "salt"}, headers=alice)
    again = client.post("/api/ingredients", json={"name": "SALT"}, headers=alice)
    assert again.status_code == 409


def test_creating_requires_login(client):
    assert client.post("/api/ingredients", json={"name": "salt"}).status_code == 401


def test_only_creator_can_modify_and_used_ingredients_are_protected(client, alice, bob):
    created = client.post("/api/ingredients", json={"name": "tomato"}, headers=alice).json()
    url = f"/api/ingredients/{created['id']}"
    assert client.put(url, json={"name": "tomatoes"}, headers=bob).status_code == 403
    assert client.delete(url, headers=bob).status_code == 403

    renamed = client.put(url, json={"name": "tomatoes", "category": "veg"}, headers=alice)
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "tomatoes"

    client.post(
        "/api/recipes",
        json=recipe_payload(ingredients=[{"name": "tomatoes"}]),
        headers=alice,
    )
    assert client.delete(url, headers=alice).status_code == 409   # in use

    unused = client.post("/api/ingredients", json={"name": "basil"}, headers=alice).json()
    assert client.delete(f"/api/ingredients/{unused['id']}", headers=alice).status_code == 204
