"""Appels à Claude (API d'Anthropic) pour les propositions d'équipe et d'équipement.

Le modèle répond via un outil imposé : on obtient directement un objet JSON conforme au schéma.
Toute réponse est ensuite contrôlée par les règles de `app.services.equipment` avant d'être utilisée.
"""

from typing import Any, Protocol

from app.config import settings


class ProposerUnavailable(RuntimeError):
    pass


class Proposer(Protocol):
    def complete_json(self, system: str, messages: list[dict[str, str]], name: str, schema: dict[str, Any]) -> dict: ...


class AnthropicProposer:
    def __init__(self, api_key: str, model: str, max_tokens: int = 4096):
        import anthropic  # import paresseux : l'API démarre même sans le SDK

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    def complete_json(self, system, messages, name, schema):
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=messages,
            tools=[{"name": name, "description": "Renvoie la proposition au format attendu.", "input_schema": schema}],
            tool_choice={"type": "tool", "name": name},
        )
        for block in response.content:
            if block.type == "tool_use" and block.name == name:
                return dict(block.input)
        raise ProposerUnavailable("Claude n'a pas renvoyé de proposition exploitable")


def get_proposer() -> Proposer:
    if not settings.anthropic_api_key:
        raise ProposerUnavailable("Clé d'API Anthropic absente : définis FWC_ANTHROPIC_API_KEY")
    return AnthropicProposer(settings.anthropic_api_key, settings.anthropic_model)


SYSTEM = (
    "Tu aides un joueur de Fire Emblem: Fortune's Weave (version française). "
    "Tu réponds en français, de façon concrète, et uniquement via l'outil fourni."
)

GAME_RULES = """Règles du jeu à respecter :
- Pas de triangle des armes. Les armes « efficaces » font ×2 (×3 pour efficace+) contre leur cible (cavalerie, armures, volants, bêtes). Les unités volantes prennent ×2 des arcs.
- Une arme ne s'use que quand on lance une capacité avec.
- Chaque classe n'utilise que certains types d'armes, même si le perso a le rang (armes_de_la_classe ; « non renseigné » = tout est permis).
- Une arme exige le rang de sa catégorie (E < D < C < B < A < S ; « D+ » vaut D) ET le deuxième rang éventuellement écrit au début de sa description (ex. « Haches (Rang C) »).
- Les mages attaquent avec leurs sorts : "Sorts (grimoire)" en a1. Breidablik (gantelet magique) va aux utilisateurs de sorts.
- Une arme dont la description indique une attaque magique dépend de la Magie : jamais pour un perso à 25 % de croissance de Magie ou moins.
- Ne jamais donner l'Épée d'élu (jauge d'embrasement, risque de Burst).
"""

LOADOUT_SCHEMA = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in ("a1", "a2", "a3", "ecu", "acc")} | {"pot": {"type": "integer"}},
    "required": ["a1", "a2", "a3", "ecu", "acc", "pot"],
}

EQUIPMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "equip": {"type": "object", "additionalProperties": LOADOUT_SCHEMA},
        "notes": {"type": "object", "additionalProperties": {"type": "string"}},
        "resume": {"type": "string"},
    },
    "required": ["equip", "resume"],
}

TEAM_SCHEMA = {
    "type": "object",
    "properties": {
        "lecture": {"type": "string"},
        "titulaires": {"type": "array", "items": {"type": "string"}},
        "remplacants": {"type": "array", "items": {"type": "string"}},
        "raisons": {"type": "object", "additionalProperties": {"type": "string"}},
        "conseils": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["lecture", "titulaires", "remplacants", "raisons", "conseils"],
}
