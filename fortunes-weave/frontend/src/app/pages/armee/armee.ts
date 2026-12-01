import { Component, computed, effect, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../api.service';
import { DEPLOYS, Deploy, Member, MemberPatch, RANKS, SKILLS, WEAPON_TYPES } from '../../models';
import { RouteState } from '../../route-state';

@Component({
  selector: 'app-armee',
  templateUrl: './armee.html',
  styleUrl: './armee.css',
})
export class ArmeePage {
  private api = inject(ApiService);
  protected state = inject(RouteState);

  protected readonly members = signal<Member[]>([]);
  protected readonly loading = signal(true);
  protected readonly message = signal('');
  protected readonly filter = signal<Deploy | 'Tous'>('Tous');

  protected readonly skills = SKILLS;
  protected readonly ranks = RANKS;
  protected readonly weaponTypes = WEAPON_TYPES;
  protected readonly deploys = DEPLOYS;
  protected readonly filters: (Deploy | 'Tous')[] = ['Tous', ...DEPLOYS];

  protected readonly shown = computed(() => {
    const f = this.filter();
    return f === 'Tous' ? this.members() : this.members().filter(m => m.deploy === f);
  });
  protected readonly counts = computed(() => {
    const c: Record<string, number> = { Tous: this.members().length };
    for (const d of DEPLOYS) c[d] = this.members().filter(m => m.deploy === d).length;
    return c;
  });

  constructor() {
    effect(() => {
      const route = this.state.current();
      this.loading.set(true);
      this.api.roster(route)
        .then(list => this.members.set(list))
        .catch(e => this.message.set(errorMessage(e)))
        .finally(() => this.loading.set(false));
    });
  }

  protected async save(m: Member, patch: MemberPatch) {
    try {
      const updated = await this.api.updateMember(this.state.current(), m.name, patch);
      this.members.update(list => list.map(x => (x.name === m.name ? updated : x)));
      this.message.set(`${m.name} enregistré.`);
    } catch (e) {
      this.message.set(errorMessage(e));
    }
  }

  protected value(event: Event): string {
    return (event.target as HTMLInputElement).value.trim();
  }

  protected setLevel(m: Member, event: Event) {
    const n = Number(this.value(event));
    this.save(m, { level: Number.isFinite(n) && n > 0 ? n : null });
  }

  protected setRank(m: Member, skill: string, event: Event) {
    this.save(m, { ranks: { [skill]: this.value(event) } });
  }

  protected toggleWeapon(m: Member, type: string) {
    const set = new Set(m.class_weapons);
    set.has(type) ? set.delete(type) : set.add(type);
    this.save(m, { class_weapons: [...set] });
  }

  protected setDeploy(m: Member, event: Event) {
    this.save(m, { deploy: this.value(event) as Deploy });
  }
}
