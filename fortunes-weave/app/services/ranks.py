"""Rangs d'armes et correspondances catégorie / compétence / type d'arme."""

import re

RANK_ORDER = ["E", "E+", "D", "D+", "C", "C+", "B", "B+", "A", "A+", "S"]

# Catégorie du convoi -> compétence (rang) utilisée
CATEGORY_SKILL = {
    "Épées": "Épée",
    "Lances": "Lance",
    "Haches": "Hache",
    "Arcs": "Arc",
    "Gantelets": "Pugilat",
}

# Catégorie du convoi -> type d'arme autorisé par une classe
CATEGORY_TYPE = {
    "Épées": "Épée",
    "Lances": "Lance",
    "Haches": "Hache",
    "Arcs": "Arc",
    "Gantelets": "Gantelets",
}

WEAPON_CATEGORIES = set(CATEGORY_SKILL)

_SECOND_RANK = re.compile(
    r"(?P<kind>[ÉEé]p[ée]es?|Lances?|Haches?|Arcs?|Gantelets?|Pugilat)\s*\((?:rang\s*)?(?P<rank>[EDCBAS]\+?)\)",
    re.IGNORECASE,
)
_KIND_SKILL = {"epee": "Épée", "lance": "Lance", "hache": "Hache", "arc": "Arc", "gantelet": "Pugilat", "pugilat": "Pugilat"}


def rank_value(rank: str | None) -> int:
    """Valeur numérique d'un rang (« D+ » -> 3). Un rang inconnu ou vide vaut -1."""
    if not rank:
        return -1
    rank = rank.strip().upper()
    return RANK_ORDER.index(rank) if rank in RANK_ORDER else -1


def meets(have: str | None, need: str | None) -> bool:
    """Le rang `have` suffit-il pour une arme de rang `need` ? (« D+ » vaut D pour l'arme.)"""
    if not need:
        return True
    return rank_value(have) >= rank_value(need)


def _normalize_kind(kind: str) -> str:
    k = kind.lower().replace("é", "e").replace("É", "e")
    k = k.rstrip("s")
    return _KIND_SKILL.get(k, kind)


def second_rank(description: str | None) -> tuple[str, str] | None:
    """Deuxième rang exigé, écrit au début de la description (ex. « Haches (Rang C) »).

    Dans Fortune's Weave, certaines armes demandent DEUX rangs : celui de leur catégorie ET celui-ci.
    """
    if not description:
        return None
    m = _SECOND_RANK.search(description)
    if not m:
        return None
    return _normalize_kind(m.group("kind")), m.group("rank").upper()


def is_magic(description: str | None) -> bool:
    return bool(description) and "magique" in description.lower()
