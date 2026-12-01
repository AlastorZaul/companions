"""Modèle de données, repris du carnet interactif de la route de Cai.

Niveau « jeu » : les personnages et leurs croissances, communs à toutes les routes.
Niveau « route » : tout ce qui dépend d'une partie (armée, recrues, chapitres, convoi, équipement).
"""

from enum import StrEnum

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Deploy(StrEnum):
    OUI = "Oui"
    REMPLACANT = "Remplaçant"
    BANC = "Banc"


class Slot(StrEnum):
    A1 = "a1"
    A2 = "a2"
    A3 = "a3"
    ECU = "ecu"
    ACC = "acc"


class Moment(StrEnum):
    AVANT = "avant"
    PENDANT = "pendant"


# --------------------------------------------------------------------------- jeu


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    mag_growth: Mapped[int | None] = mapped_column(Integer)
    res_growth: Mapped[int | None] = mapped_column(Integer)


# ------------------------------------------------------------------------- route


class Route(Base):
    __tablename__ = "routes"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    label: Mapped[str] = mapped_column(String(80))
    renown: Mapped[int | None] = mapped_column(Integer)
    slots: Mapped[int] = mapped_column(Integer, default=6)

    roster: Mapped[list["RosterMember"]] = relationship(back_populates="route", cascade="all, delete-orphan")
    recruits: Mapped[list["Recruit"]] = relationship(back_populates="route", cascade="all, delete-orphan")
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="route", cascade="all, delete-orphan", order_by="Chapter.position"
    )
    convoy: Mapped[list["ConvoyItem"]] = relationship(
        back_populates="route", cascade="all, delete-orphan", order_by="ConvoyItem.position"
    )
    trainings: Mapped[list["Training"]] = relationship(back_populates="route", cascade="all, delete-orphan")


class RosterMember(Base):
    """Un personnage présent dans l'armée d'une route."""

    __tablename__ = "roster_members"
    __table_args__ = (UniqueConstraint("route_id", "character_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    character_id: Mapped[int] = mapped_column(ForeignKey("characters.id"))
    position: Mapped[int] = mapped_column(Integer, default=0)
    level: Mapped[int | None] = mapped_column(Integer)
    class_name: Mapped[str | None] = mapped_column(String(120))
    mount: Mapped[str | None] = mapped_column(String(160))
    deploy: Mapped[Deploy] = mapped_column(String(20), default=Deploy.BANC)
    potions: Mapped[int] = mapped_column(Integer, default=0)
    # Plan de classes conseillé (novice → avancée → élite → suprême)
    plan: Mapped[str | None] = mapped_column(Text)

    route: Mapped[Route] = relationship(back_populates="roster")
    character: Mapped[Character] = relationship()
    ranks: Mapped[list["WeaponRank"]] = relationship(back_populates="member", cascade="all, delete-orphan")
    class_weapons: Mapped[list["ClassWeapon"]] = relationship(back_populates="member", cascade="all, delete-orphan")
    equipment: Mapped[list["EquipmentSlot"]] = relationship(back_populates="member", cascade="all, delete-orphan")

    @property
    def name(self) -> str:
        return self.character.name


class WeaponRank(Base):
    __tablename__ = "weapon_ranks"
    __table_args__ = (UniqueConstraint("member_id", "skill"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("roster_members.id", ondelete="CASCADE"))
    skill: Mapped[str] = mapped_column(String(30))  # Épée, Lance, Pugilat, Magie noire, Équitation…
    rank: Mapped[str] = mapped_column(String(3))  # E, E+, D … S

    member: Mapped[RosterMember] = relationship(back_populates="ranks")


class ClassWeapon(Base):
    """Types d'armes autorisés par la classe actuelle (le rang ne suffit pas dans cet opus)."""

    __tablename__ = "class_weapons"
    __table_args__ = (UniqueConstraint("member_id", "weapon_type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("roster_members.id", ondelete="CASCADE"))
    weapon_type: Mapped[str] = mapped_column(String(20))  # Épée, Lance, Hache, Arc, Gantelets, Sorts

    member: Mapped[RosterMember] = relationship(back_populates="class_weapons")


class ConvoyItem(Base):
    __tablename__ = "convoy_items"
    __table_args__ = (UniqueConstraint("route_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(20))  # Épées, Lances, Haches, Arcs, Gantelets, Écus, Accessoires, Potions
    rank: Mapped[str | None] = mapped_column(String(3))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)

    route: Mapped[Route] = relationship(back_populates="convoy")


class EquipmentSlot(Base):
    __tablename__ = "equipment_slots"
    __table_args__ = (UniqueConstraint("member_id", "slot"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("roster_members.id", ondelete="CASCADE"))
    slot: Mapped[Slot] = mapped_column(String(4))
    item_id: Mapped[int | None] = mapped_column(ForeignKey("convoy_items.id", ondelete="SET NULL"))
    # Les mages attaquent avec leurs sorts, liés au personnage : pas d'objet du convoi.
    spells: Mapped[bool] = mapped_column(Boolean, default=False)

    member: Mapped[RosterMember] = relationship(back_populates="equipment")
    item: Mapped[ConvoyItem | None] = relationship()


class Recruit(Base):
    __tablename__ = "recruits"
    __table_args__ = (UniqueConstraint("route_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(60))
    priority: Mapped[int] = mapped_column(Integer, default=0)  # index dans PRIORITIES
    renown: Mapped[int] = mapped_column(Integer, default=0)
    support: Mapped[int] = mapped_column(Integer, default=0)
    condition: Mapped[str | None] = mapped_column(Text)
    with_leda: Mapped[bool] = mapped_column(Boolean, default=False)
    recruited: Mapped[bool] = mapped_column(Boolean, default=False)

    route: Mapped[Route] = relationship(back_populates="recruits")


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    number: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(120))
    title_en: Mapped[str | None] = mapped_column(String(120))
    objective: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    done: Mapped[bool] = mapped_column(Boolean, default=False)

    route: Mapped[Route] = relationship(back_populates="chapters")
    goals: Mapped[list["Goal"]] = relationship(back_populates="chapter", cascade="all, delete-orphan")


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(40))
    moment: Mapped[Moment] = mapped_column(String(10))
    text: Mapped[str] = mapped_column(Text)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    custom: Mapped[bool] = mapped_column(Boolean, default=False)

    chapter: Mapped[Chapter] = relationship(back_populates="goals")


class Training(Base):
    __tablename__ = "trainings"

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    exercise: Mapped[str] = mapped_column(String(60))
    skills: Mapped[str] = mapped_column(String(120))
    pair: Mapped[str] = mapped_column(String(120))
    why: Mapped[str | None] = mapped_column(Text)

    route: Mapped[Route] = relationship(back_populates="trainings")
