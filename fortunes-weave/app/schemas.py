from pydantic import BaseModel, ConfigDict, Field

from app.models import Deploy, Moment


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- routes
class RouteIn(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]{1,40}$")
    label: str
    renown: int | None = None
    slots: int = 6


class RouteOut(ORM):
    id: str
    label: str
    renown: int | None
    slots: int


class RoutePatch(BaseModel):
    label: str | None = None
    renown: int | None = None
    slots: int | None = Field(default=None, ge=1, le=15)


# ---------------------------------------------------------------- roster
class MemberOut(BaseModel):
    name: str
    level: int | None
    class_name: str | None
    mount: str | None
    deploy: Deploy
    potions: int
    plan: str | None
    ranks: dict[str, str]
    class_weapons: list[str]


class MemberPatch(BaseModel):
    level: int | None = Field(default=None, ge=1, le=99)
    class_name: str | None = None
    mount: str | None = None
    deploy: Deploy | None = None
    potions: int | None = Field(default=None, ge=0, le=10)
    plan: str | None = None
    ranks: dict[str, str] | None = None
    class_weapons: list[str] | None = None


# ---------------------------------------------------------------- convoy
class ItemIn(BaseModel):
    name: str
    category: str
    rank: str | None = None
    quantity: int = Field(default=1, ge=0)
    description: str | None = None


class ItemPatch(BaseModel):
    name: str | None = None
    category: str | None = None
    rank: str | None = None
    quantity: int | None = Field(default=None, ge=0)
    description: str | None = None


class ItemOut(ORM):
    id: int
    name: str
    category: str
    rank: str | None
    quantity: int
    description: str | None
    position: int


# ---------------------------------------------------------------- equipment
class Loadout(BaseModel):
    a1: str = ""
    a2: str = ""
    a3: str = ""
    ecu: str = ""
    acc: str = ""
    pot: int = 0


class EquipmentResult(BaseModel):
    equipment: dict[str, Loadout]
    warnings: list[str]


# ---------------------------------------------------------------- recruits
class RecruitIn(BaseModel):
    name: str
    priority: int = Field(default=0, ge=0, le=5)
    renown: int = Field(default=0, ge=0, le=10)
    support: int = Field(default=0, ge=0, le=5)
    condition: str | None = None
    with_leda: bool = False


class RecruitPatch(BaseModel):
    priority: int | None = Field(default=None, ge=0, le=5)
    renown: int | None = Field(default=None, ge=0, le=10)
    support: int | None = Field(default=None, ge=0, le=5)
    condition: str | None = None
    recruited: bool | None = None


class RecruitOut(ORM):
    id: int
    name: str
    priority: int
    renown: int
    support: int
    condition: str | None
    with_leda: bool
    recruited: bool


# ---------------------------------------------------------------- chapters
class GoalIn(BaseModel):
    text: str
    moment: Moment = Moment.AVANT


class GoalPatch(BaseModel):
    text: str | None = None
    done: bool | None = None


class GoalOut(ORM):
    id: int
    key: str
    moment: Moment
    text: str
    done: bool
    custom: bool


class ChapterOut(ORM):
    id: int
    position: int
    number: str
    title: str
    title_en: str | None
    objective: str | None
    notes: str | None
    done: bool
    goals: list[GoalOut]


class ChapterPatch(BaseModel):
    done: bool | None = None
    notes: str | None = None


class TrainingOut(ORM):
    exercise: str
    skills: str
    pair: str
    why: str | None
