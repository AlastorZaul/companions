def test_import_gives_the_cai_route(client):
    route = client.get("/routes/cai").json()
    assert route["label"] == "Cai"
    roster = {m["name"]: m for m in client.get("/routes/cai/roster").json()}
    assert {"Cai", "Tialla", "Ninae", "Esmeralda"} <= set(roster)
    assert roster["Noctula"]["class_name"] == "Lutteur"


def test_update_member_ranks_and_weapons(client):
    r = client.patch("/routes/cai/roster/Noctula", json={"level": 22, "ranks": {"Pugilat": "c+"}, "class_weapons": ["Gantelets"]})
    assert r.status_code == 200
    body = r.json()
    assert body["level"] == 22 and body["ranks"]["Pugilat"] == "C+" and body["class_weapons"] == ["Gantelets"]


def test_convoy_add_move_delete(client):
    item = client.post("/routes/cai/convoy", json={"name": "Lance étoilée", "category": "Lances", "rank": "c"}).json()
    lances = client.post(f"/routes/cai/convoy/{item['id']}/move", params={"direction": "up"}).json()
    assert lances[-2]["name"] == "Lance étoilée"
    assert client.delete(f"/routes/cai/convoy/{item['id']}").status_code == 204


def test_equipment_put_validates(client):
    client.patch("/routes/cai/roster/Noctula", json={"deploy": "Oui", "class_weapons": ["Gantelets"]})
    res = client.put("/routes/cai/equipment", json={"Noctula": {"a1": "Hache de fer"}}).json()
    assert res["equipment"]["Noctula"]["a1"] == ""
    assert res["warnings"]


def test_recruit_and_goals(client):
    r = client.patch("/routes/cai/recruits/Fianna", json={"recruited": True})
    assert r.json()["recruited"] is True
    names = [m["name"] for m in client.get("/routes/cai/roster").json()]
    assert "Fianna" in names
    current = client.get("/routes/cai/chapters/current").json()
    goal = client.post(f"/routes/cai/chapters/{current['id']}/goals", json={"text": "Acheter un permis", "moment": "avant"}).json()
    assert goal["custom"] is True
    assert client.delete(f"/routes/cai/chapters/{current['id']}/goals/{goal['id']}").status_code == 204


def test_root_redirects_to_docs(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/docs"


def test_cors_allows_angular_dev_server(client):
    r = client.options("/routes", headers={"Origin": "http://localhost:4200", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:4200"
