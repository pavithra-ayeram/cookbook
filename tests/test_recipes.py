from .conftest import recipe_payload

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def create(client, headers, **overrides):
    response = client.post("/api/recipes", json=recipe_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_read_recipe(client, alice):
    created = create(client, alice)
    assert created["title"] == "Tomato Soup"
    assert created["devices"] == ["stove"]          # normalised to lower case
    assert created["allergens"] == ["dairy"]
    assert [i["name"] for i in created["ingredients"]] == ["tomato", "cream"]
    assert created["ingredients"][0]["quantity"] == "6"
    assert created["owner_username"] == "alice"

    fetched = client.get(f"/api/recipes/{created['id']}")  # public, no token needed
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]


def test_recipe_validation(client, alice):
    response = client.post("/api/recipes", json=recipe_payload(cooking_time=0), headers=alice)
    assert response.status_code == 422
    response = client.post("/api/recipes", json=recipe_payload(title="   "), headers=alice)
    assert response.status_code == 422
    response = client.post(
        "/api/recipes", json=recipe_payload(image_url="https://evil.example/x.png"), headers=alice
    )
    assert response.status_code == 422


def test_unknown_recipe_is_404(client):
    assert client.get("/api/recipes/999").status_code == 404


def test_only_the_owner_can_edit_or_delete(client, alice, bob):
    recipe = create(client, alice)
    url = f"/api/recipes/{recipe['id']}"
    assert client.put(url, json=recipe_payload(title="Hacked"), headers=bob).status_code == 403
    assert client.delete(url, headers=bob).status_code == 403
    assert client.get(url).json()["title"] == "Tomato Soup"


def test_update_replaces_fields_and_ingredients(client, alice):
    recipe = create(client, alice)
    url = f"/api/recipes/{recipe['id']}"
    updated = client.put(
        url,
        json=recipe_payload(
            title="Tomato Basil Soup",
            ingredients=[{"name": "Tomato", "quantity": "8"}, {"name": "Basil"}],
        ),
        headers=alice,
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["title"] == "Tomato Basil Soup"
    assert [(i["name"], i["quantity"]) for i in body["ingredients"]] == [("tomato", "8"), ("basil", None)]


def test_delete_recipe(client, alice):
    recipe = create(client, alice)
    url = f"/api/recipes/{recipe['id']}"
    assert client.delete(url, headers=alice).status_code == 204
    assert client.get(url).status_code == 404


def test_duplicate_ingredient_names_in_one_recipe_are_merged(client, alice):
    recipe = create(
        client, alice, ingredients=[{"name": "Salt"}, {"name": " salt "}, {"name": "Pepper"}]
    )
    assert [i["name"] for i in recipe["ingredients"]] == ["salt", "pepper"]


def test_list_is_public_and_mine_requires_login(client, alice, bob):
    create(client, alice, title="Alice dish")
    create(client, bob, title="Bob dish")
    everything = client.get("/api/recipes").json()
    assert everything["total"] == 2
    assert client.get("/api/recipes?mine=true").status_code == 401
    mine = client.get("/api/recipes?mine=true", headers=alice).json()
    assert [r["title"] for r in mine["items"]] == ["Alice dish"]


def test_pagination(client, alice):
    for n in range(5):
        create(client, alice, title=f"Dish {n}")
    page = client.get("/api/recipes?limit=2&skip=2").json()
    assert page["total"] == 5
    assert len(page["items"]) == 2
    assert page["skip"] == 2


def test_filters(client, alice):
    create(client, alice, title="Tomato Soup", cooking_time=30, calories=250,
           devices=["stove"], allergens=["dairy"],
           ingredients=[{"name": "tomato"}, {"name": "cream"}])
    create(client, alice, title="Peanut Noodles", cooking_time=15, calories=600,
           devices=["stove", "microwave"], allergens=["peanuts"],
           ingredients=[{"name": "noodles"}, {"name": "peanut butter"}])
    create(client, alice, title="Fruit Salad", cooking_time=5, calories=120,
           devices=[], allergens=[], ingredients=[{"name": "apple"}])

    def titles(query):
        response = client.get(f"/api/recipes?{query}")
        assert response.status_code == 200, response.text
        return sorted(r["title"] for r in response.json()["items"])

    assert titles("q=soup") == ["Tomato Soup"]
    assert titles("ingredients=tomato") == ["Tomato Soup"]
    assert titles("ingredients=tomato&ingredients=cream") == ["Tomato Soup"]
    assert titles("ingredients=tomato&ingredients=apple") == []          # must contain ALL
    assert titles("max_time=15") == ["Fruit Salad", "Peanut Noodles"]
    assert titles("max_calories=300") == ["Fruit Salad", "Tomato Soup"]
    assert titles("devices=microwave") == ["Peanut Noodles"]
    assert titles("exclude_allergens=dairy") == ["Fruit Salad", "Peanut Noodles"]
    # "peanut" matches the "peanuts" tag AND the "peanut butter" ingredient (substring on purpose)
    assert titles("exclude_allergens=peanut") == ["Fruit Salad", "Tomato Soup"]
    assert titles("q=%25") == []                                          # wildcards are escaped


def test_image_upload_flow(client, alice, tmp_path):
    uploaded = client.post(
        "/api/uploads/image", files={"file": ("x.png", PNG, "image/png")}, headers=alice
    )
    assert uploaded.status_code == 201, uploaded.text
    url = uploaded.json()["url"]
    assert url.startswith("/uploads/") and url.endswith(".png")
    assert (tmp_path / "uploads" / url.split("/")[-1]).exists()

    recipe = create(client, alice, image_url=url)
    assert recipe["image_url"] == url

    client.delete(f"/api/recipes/{recipe['id']}", headers=alice)
    assert not (tmp_path / "uploads" / url.split("/")[-1]).exists()  # cleaned up


def test_upload_rejects_non_images_and_anonymous(client, alice):
    fake = client.post(
        "/api/uploads/image", files={"file": ("x.png", b"<script>alert(1)</script>", "image/png")},
        headers=alice,
    )
    assert fake.status_code == 415
    anonymous = client.post("/api/uploads/image", files={"file": ("x.png", PNG, "image/png")})
    assert anonymous.status_code == 401
