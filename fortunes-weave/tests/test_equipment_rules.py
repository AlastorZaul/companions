from app.services.equipment import SPELLS, Item, Member, validate

ITEMS = [
    Item("Lance en fer", "Lances", "D", 1),
    Item("Hache de fer", "Haches", "E", 1),
    Item("Roue du cosmos", "Gantelets", "C", 1, "Epée (Rang D)"),
    Item("Véroquine", "Épées", "B", 1, "Haches (Rang C), arme maudite"),
    Item("Breidablik", "Gantelets", "E", 1, "Attaque magique."),
    Item("Écu en fer", "Écus", None, 1),
    Item("Potion", "Potions", None, 3),
]


def test_deployed_units_are_served_first():
    members = [
        Member("Alexandra", "Remplaçant", {"Lance": "C"}),
        Member("Ninae", "Oui", {"Lance": "C"}),
    ]
    res = validate(members, ITEMS, {"Alexandra": {"a1": "Lance en fer"}, "Ninae": {"a1": "Lance en fer"}})
    assert res.equipment["Ninae"]["a1"] == "Lance en fer"
    assert res.equipment["Alexandra"]["a1"] == ""


def test_bench_is_emptied():
    res = validate([Member("Peter", "Banc", {"Lance": "C"})], ITEMS, {"Peter": {"a1": "Lance en fer", "pot": 2}})
    assert res.equipment["Peter"] == {"a1": "", "a2": "", "a3": "", "ecu": "", "acc": "", "pot": 0}


def test_class_weapons_are_enforced():
    noctula = Member("Noctula", "Oui", {"Hache": "C", "Pugilat": "C", "Épée": "C"}, {"Gantelets"})
    res = validate([noctula], ITEMS, {"Noctula": {"a1": "Roue du cosmos", "a2": "Hache de fer"}})
    assert res.equipment["Noctula"]["a1"] == "Roue du cosmos"
    assert res.equipment["Noctula"]["a2"] == ""
    assert any("interdit à sa classe" in w for w in res.warnings)


def test_both_ranks_are_required():
    guzran = Member("Guzran", "Oui", {"Épée": "B", "Hache": "D+"})
    res = validate([guzran], ITEMS, {"Guzran": {"a1": "Véroquine"}})
    assert res.equipment["Guzran"]["a1"] == ""
    assert any("Hache insuffisant" in w for w in res.warnings)


def test_no_duplicate_weapon_and_magic_gauntlet_for_casters():
    tialla = Member("Tialla", "Oui", {"Pugilat": "E"}, {"Sorts"})
    res = validate([tialla], ITEMS, {"Tialla": {"a1": SPELLS, "a2": "Breidablik", "a3": "Breidablik"}})
    assert res.equipment["Tialla"]["a1"] == SPELLS
    assert res.equipment["Tialla"]["a2"] == "Breidablik"
    assert res.equipment["Tialla"]["a3"] == ""


def test_potions_capped_by_stock():
    members = [Member("A", "Oui"), Member("B", "Oui")]
    res = validate(members, ITEMS, {"A": {"pot": 2}, "B": {"pot": 2}})
    assert res.equipment["A"]["pot"] + res.equipment["B"]["pot"] == 3
