import { Component, computed, effect, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../api.service';
import {
  CATEGORIES, DEPLOYS, EquipmentProposal, Item, Loadout, Member, SLOTS, SPELLS, WEAPON_CATEGORIES,
} from '../../models';
import { RouteState } from '../../route-state';

const EMPTY: Loadout = { a1: '', a2: '', a3: '', ecu: '', acc: '', pot: 0 };
const CAT_TYPE: Record<string, string> = { Épées: 'Épée', Lances: 'Lance', Haches: 'Hache', Arcs: 'Arc', Gantelets: 'Gantelets' };

@Component({
  selector: 'app-equipement',
  templateUrl: './equipement.html',
  styleUrl: './equipement.css',
})
export class EquipementPage {
  private api = inject(ApiService);
  protected state = inject(RouteState);

  protected readonly members = signal<Member[]>([]);
  protected readonly items = signal<Item[]>([]);
  protected readonly draft = signal<Record<string, Loadout>>({});
  protected readonly saved = signal<Record<string, Loadout>>({});
  protected readonly warnings = signal<string[]>([]);
  protected readonly message = signal('');
  protected readonly busy = signal(false);
  protected readonly proposal = signal<EquipmentProposal | null>(null);

  protected readonly slots = SLOTS;
  protected readonly spells = SPELLS;
  protected readonly deploys = DEPLOYS;

  protected readonly dirty = computed(() => JSON.stringify(this.draft()) !== JSON.stringify(this.saved()));
  protected readonly groups = computed(() =>
    DEPLOYS.map(d => ({ deploy: d, members: this.members().filter(m => m.deploy === d) })).filter(g => g.members.length),
  );
  /** Objets attribués dans le brouillon, par nom. */
  protected readonly used = computed(() => {
    const u: Record<string, number> = {};
    for (const l of Object.values(this.draft())) {
      for (const s of SLOTS) { const v = l[s.key]; if (v && v !== SPELLS) u[v] = (u[v] ?? 0) + 1; }
    }
    return u;
  });
  protected readonly potions = computed(() => ({
    used: Object.values(this.draft()).reduce((a, l) => a + (l.pot || 0), 0),
    stock: this.items().find(i => i.name === 'Potion')?.quantity ?? 0,
  }));
  protected readonly deployed = computed(() => this.members().filter(m => m.deploy === 'Oui').length);

  constructor() {
    effect(() => { this.load(this.state.current()); });
  }

  private async load(route: string) {
    this.proposal.set(null);
    this.warnings.set([]);
    try {
      const [members, items, equipment] = await Promise.all([this.api.roster(route), this.api.convoy(route), this.api.equipment(route)]);
      this.members.set(members);
      this.items.set(items);
      this.saved.set(equipment);
      this.draft.set(structuredClone(equipment));
    } catch (e) {
      this.message.set(errorMessage(e));
    }
  }

  protected loadout(name: string): Loadout {
    return this.draft()[name] ?? EMPTY;
  }

  /** Objets proposables pour un emplacement : bonne catégorie et type autorisé par la classe. */
  protected options(m: Member, slot: string): Item[] {
    const sorted = [...this.items()].sort((a, b) => CATEGORIES.indexOf(a.category) - CATEGORIES.indexOf(b.category) || a.position - b.position);
    if (slot === 'ecu') return sorted.filter(i => i.category === 'Écus');
    if (slot === 'acc') return sorted.filter(i => i.category === 'Accessoires');
    return sorted.filter(i => WEAPON_CATEGORIES.includes(i.category)).filter(i => {
      if (!m.class_weapons.length) return true;
      const magicGauntlet = i.category === 'Gantelets' && (i.description ?? '').toLowerCase().includes('magique') && m.class_weapons.includes('Sorts');
      return m.class_weapons.includes(CAT_TYPE[i.category]) || magicGauntlet;
    });
  }

  protected canCast(m: Member) {
    return !m.class_weapons.length || m.class_weapons.includes('Sorts');
  }

  protected left(item: Item, current: string) {
    return item.quantity - (this.used()[item.name] ?? 0) + (item.name === current ? 1 : 0);
  }

  protected set(name: string, key: keyof Loadout, event: Event) {
    const raw = (event.target as HTMLInputElement).value;
    const value = key === 'pot' ? Math.max(0, Number(raw) || 0) : raw;
    this.draft.update(d => ({ ...d, [name]: { ...(d[name] ?? EMPTY), [key]: value } }));
  }

  protected async setDeploy(m: Member, event: Event) {
    const deploy = (event.target as HTMLSelectElement).value as Member['deploy'];
    try {
      const updated = await this.api.updateMember(this.state.current(), m.name, { deploy });
      this.members.update(list => list.map(x => (x.name === m.name ? updated : x)));
    } catch (e) {
      this.message.set(errorMessage(e));
    }
  }

  protected async save() {
    this.busy.set(true);
    try {
      const res = await this.api.saveEquipment(this.state.current(), this.draft());
      this.saved.set(res.equipment);
      this.draft.set(structuredClone(res.equipment));
      this.warnings.set(res.warnings);
      this.message.set(res.warnings.length ? 'Enregistré, avec des corrections.' : 'Équipement enregistré.');
    } catch (e) {
      this.message.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }

  protected reset() {
    this.draft.set(structuredClone(this.saved()));
    this.warnings.set([]);
  }

  protected async propose() {
    this.busy.set(true);
    this.message.set('Claude prépare une répartition…');
    try {
      this.proposal.set(await this.api.proposeEquipment(this.state.current()));
      this.message.set('');
    } catch (e) {
      this.message.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }

  protected changed(name: string, key: keyof Loadout) {
    const p = this.proposal();
    return !!p && (p.equipment[name]?.[key] ?? '') !== (this.saved()[name]?.[key] ?? '');
  }

  protected async applyProposal() {
    const p = this.proposal();
    if (!p) return;
    this.draft.set(structuredClone(p.equipment));
    this.proposal.set(null);
    await this.save();
  }
}
