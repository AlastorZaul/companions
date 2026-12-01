"""Vérification d'une répartition d'équipement.

Port Python des règles du carnet (fonction aiValidate de la page) :
- les persos « Oui » sont servis d'abord, puis les « Remplaçant » ; ceux du « Banc » sont vidés ;
- un objet ne peut pas être attribué plus de fois qu'il n'y en a dans le convoi ;
- chaque emplacement n'accepte que sa catégorie (armes, écu, accessoire) ;
- jamais deux fois la même arme sur un même perso ;
- la classe doit autoriser le type d'arme (si ses armes sont renseignées) ;
- le perso doit avoir le rang de l'arme, et le deuxième rang éventuel indiqué dans la description ;
- les potions ne dépassent pas le stock.
"""

from dataclasses import dataclass, field

from app.services.ranks import CATEGORY_SKILL, CATEGORY_TYPE, WEAPON_CATEGORIES, is_magic, meets, second_rank

SPELLS = "Sorts (grimoire)"
WEAPON_SLOTS = ("a1", "a2", "a3")
ALL_SLOTS = ("a1", "a2", "a3", "ecu", "acc")
DEPLOY_ORDER = {"Oui": 0, "Remplaçant": 1, "Banc": 2}


@dataclass
class Item:
    name: str
    category: str
    rank: str | None = None
    quantity: int = 1
    description: str | None = None


@dataclass
class Member:
    name: str
    deploy: str = "Banc"
    ranks: dict[str, str] = field(default_factory=dict)
    class_weapons: set[str] = field(default_factory=set)  # vide = non renseigné, tout est autorisé


@dataclass
class Result:
    equipment: dict[str, dict[str, str | int]]
    warnings: list[str]


def can_use(member: Member, item: Item) -> tuple[bool, str | None]:
    """Le perso peut-il porter cette arme ? Renvoie (ok, raison du refus)."""
    if item.category not in WEAPON_CATEGORIES:
        return True, None
    if member.class_weapons:
        wtype = CATEGORY_TYPE[item.category]
        magic_gauntlet = item.category == "Gantelets" and is_magic(item.description) and "Sorts" in member.class_weapons
        if wtype not in member.class_weapons and not magic_gauntlet:
            return False, "interdit à sa classe"
    skill = CATEGORY_SKILL[item.category]
    if not meets(member.ranks.get(skill), item.rank):
        return False, f"rang {skill} insuffisant ({item.rank} requis)"
    extra = second_rank(item.description)
    if extra and not meets(member.ranks.get(extra[0]), extra[1]):
        return False, f"rang {extra[0]} insuffisant ({extra[1]} requis)"
    return True, None


def validate(members: list[Member], items: list[Item], proposal: dict[str, dict]) -> Result:
    by_name = {i.name: i for i in items}
    left = {i.name: i.quantity for i in items}
    potions_left = by_name["Potion"].quantity if "Potion" in by_name else 0
    out: dict[str, dict[str, str | int]] = {}
    warnings: list[str] = []

    for m in sorted(members, key=lambda x: DEPLOY_ORDER.get(x.deploy, 2)):
        empty = {s: "" for s in ALL_SLOTS} | {"pot": 0}
        if m.deploy == "Banc":
            out[m.name] = empty
            continue
        asked = proposal.get(m.name) or {}
        slots: dict[str, str | int] = {}
        for slot in ALL_SLOTS:
            value = asked.get(slot) or ""
            if not value or (value == SPELLS and slot in WEAPON_SLOTS):
                if value == SPELLS and m.class_weapons and "Sorts" not in m.class_weapons:
                    warnings.append(f"{m.name} : les sorts sont interdits à sa classe")
                    value = ""
                slots[slot] = value
                continue
            item = by_name.get(value)
            reason = None
            if item is None:
                reason = "absent du convoi"
            elif slot == "ecu" and item.category != "Écus":
                reason = "n'est pas un écu"
            elif slot == "acc" and item.category != "Accessoires":
                reason = "n'est pas un accessoire"
            elif slot in WEAPON_SLOTS and item.category not in WEAPON_CATEGORIES:
                reason = "n'est pas une arme"
            elif slot in WEAPON_SLOTS and value in [slots.get(s) for s in WEAPON_SLOTS]:
                reason = "en double, retiré"
            elif left.get(value, 0) <= 0:
                reason = "plus en stock"
            elif slot in WEAPON_SLOTS:
                ok, why = can_use(m, item)
                if not ok:
                    reason = why
            if reason:
                warnings.append(f"{m.name} : « {value} » {reason}")
                value = ""
            else:
                left[value] -= 1
            slots[slot] = value
        pots = max(0, int(asked.get("pot") or 0))
        pots = min(pots, potions_left)
        potions_left -= pots
        slots["pot"] = pots
        out[m.name] = slots
    return Result(out, warnings)
