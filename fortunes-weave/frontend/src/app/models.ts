// Types alignés sur les schémas de l'API (app/schemas.py)

export type Deploy = 'Oui' | 'Remplaçant' | 'Banc';
export const DEPLOYS: Deploy[] = ['Oui', 'Remplaçant', 'Banc'];
export const SPELLS = 'Sorts (grimoire)';
export const SKILLS = ['Épée', 'Lance', 'Hache', 'Arc', 'Pugilat', 'Magie noire', 'Magie blanche', 'Autorité', 'Infanterie', 'Cuirassé', 'Équitation', 'Vol'];
export const RANKS = ['', 'E', 'E+', 'D', 'D+', 'C', 'C+', 'B', 'B+', 'A', 'A+', 'S'];
export const WEAPON_TYPES = ['Épée', 'Lance', 'Hache', 'Arc', 'Gantelets', 'Sorts'];
export const CATEGORIES = ['Épées', 'Lances', 'Haches', 'Arcs', 'Gantelets', 'Écus', 'Accessoires', 'Potions'];
export const WEAPON_CATEGORIES = ['Épées', 'Lances', 'Haches', 'Arcs', 'Gantelets'];

export interface Route { id: string; label: string; renown: number | null; slots: number; }

export interface Member {
  name: string;
  level: number | null;
  class_name: string | null;
  mount: string | null;
  deploy: Deploy;
  potions: number;
  plan: string | null;
  ranks: Record<string, string>;
  class_weapons: string[];
}
export type MemberPatch = Partial<Omit<Member, 'name'>>;

export interface Item { id: number; name: string; category: string; rank: string | null; quantity: number; description: string | null; position: number; }

export interface Loadout { a1: string; a2: string; a3: string; ecu: string; acc: string; pot: number; }
export const SLOTS: { key: keyof Omit<Loadout, 'pot'>; label: string }[] = [
  { key: 'a1', label: 'Arme 1' }, { key: 'a2', label: 'Arme 2' }, { key: 'a3', label: 'Arme 3' },
  { key: 'ecu', label: 'Écu' }, { key: 'acc', label: 'Accessoire' },
];
export interface EquipmentResult { equipment: Record<string, Loadout>; warnings: string[]; }
export interface EquipmentProposal extends EquipmentResult { notes: Record<string, string>; resume: string; applied: boolean; }

export interface Chapter { id: number; position: number; number: string; title: string; objective: string | null; notes: string | null; done: boolean; }

export interface TeamRequest {
  chapter_id: number | null;
  slots: number;
  foes: string[];
  goal: string;
  forced: string[];
  absent: string[];
  note: string;
  counter?: { titulaires: string[]; remplacants: string[]; remarque: string } | null;
}
export interface TeamProposal { lecture: string; titulaires: string[]; remplacants: string[]; raisons: Record<string, string>; conseils: string[]; applied: boolean; }

export const FOES: { key: string; label: string }[] = [
  { key: 'cav', label: 'Cavalerie' }, { key: 'arm', label: 'Armures' }, { key: 'vol', label: 'Volants' },
  { key: 'mag', label: 'Mages' }, { key: 'arc', label: 'Archers' }, { key: 'mort', label: 'Morts-vivants' },
  { key: 'bete', label: 'Bêtes' }, { key: 'boss', label: 'Boss coriace' },
];
export const GOALS = ['Vaincre le boss', 'Vaincre tous les ennemis', 'Survivre / tenir X tours', "Protéger quelqu'un", 'Atteindre une case'];
