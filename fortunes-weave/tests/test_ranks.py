from app.services.ranks import meets, rank_value, second_rank


def test_rank_order():
    assert rank_value("E") < rank_value("D") < rank_value("D+") < rank_value("C") < rank_value("S")
    assert rank_value(None) == -1


def test_meets():
    assert meets("C", "C")
    assert meets("C+", "C")
    assert not meets("D+", "C")
    assert meets(None, None)
    assert not meets(None, "E")


def test_second_rank_from_description():
    assert second_rank("Haches (Rang C), Fine épée magique") == ("Hache", "C")
    assert second_rank("Epée (Rang D)") == ("Épée", "D")
    assert second_rank("Efficace contre les armures, Haches (D)") == ("Hache", "D")
    assert second_rank("Efficace contre la cavalerie.") is None
