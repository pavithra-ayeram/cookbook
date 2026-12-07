def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_pages_are_served(client):
    for path in ["/", "/login", "/signup", "/recipes", "/recipes/1", "/add-recipe", "/add-ingredient"]:
        response = client.get(path)
        assert response.status_code == 200, path
        assert "text/html" in response.headers["content-type"], path


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_unknown_page_gets_html_404_and_unknown_api_gets_json_404(client):
    page = client.get("/definitely-not-here", headers={"Accept": "text/html"})
    assert page.status_code == 404
    assert "text/html" in page.headers["content-type"]
    api = client.get("/api/nope")
    assert api.status_code == 404
    assert api.headers["content-type"].startswith("application/json")
