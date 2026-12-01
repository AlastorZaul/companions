import { Component, computed, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { ApiService, errorMessage } from '../../api.service';
import { Chapter, Deploy, FOES, GOALS, Member, TeamProposal, TeamRequest } from '../../models';
import { RouteState } from '../../route-state';

type Role = 'T' | 'R' | 'X';

@Component({
  selector: 'app-combat',
  templateUrl: './combat.html',
  styleUrl: './combat.css',
})
export class CombatPage {
  private api = inject(ApiService);
  private router = inject(Router);
  protected state = inject(RouteState);

  protected readonly foes = FOES;
  protected readonly goals = GOALS;

  protected readonly members = signal<Member[]>([]);
  protected readonly chapters = signal<Chapter[]>([]);
  protected readonly busy = signal(false);
  protected readonly message = signal('');
  protected readonly result = signal<TeamProposal | null>(null);
  protected readonly counter = signal('');

  // Description du combat
  protected readonly chapterId = signal<number | null>(null);
  protected readonly slots = signal(6);
  protected readonly selectedFoes = signal<string[]>([]);
  protected readonly goal = signal(GOALS[1]);
  protected readonly forced = signal<string[]>([]);
  protected readonly absent = signal<string[]>([]);
  protected readonly note = signal('');

  protected readonly chapter = computed(() => this.chapters().find(c => c.id === this.chapterId()) ?? null);
  protected readonly others = computed(() => {
    const r = this.result();
    if (!r) return [];
    return this.members().map(m => m.name).filter(n => !r.titulaires.includes(n) && !r.remplacants.includes(n) && !this.absent().includes(n));
  });

  constructor() {
    effect(() => { this.load(this.state.current()); });
  }

  private async load(route: string) {
    this.result.set(null);
    try {
      const [members, chapters] = await Promise.all([this.api.roster(route), this.api.chapters(route)]);
      this.members.set(members);
      this.chapters.set(chapters);
      this.chapterId.set(chapters.find(c => !c.done)?.id ?? null);
      this.slots.set(this.state.route()?.slots ?? 6);
    } catch (e) {
      this.message.set(errorMessage(e));
    }
  }

  protected toggle(list: typeof this.selectedFoes, value: string) {
    list.update(l => (l.includes(value) ? l.filter(x => x !== value) : [...l, value]));
  }

  protected toggleForced(name: string) {
    this.toggle(this.forced, name);
    this.absent.update(l => l.filter(x => x !== name));
  }

  protected toggleAbsent(name: string) {
    this.toggle(this.absent, name);
    this.forced.update(l => l.filter(x => x !== name));
  }

  protected val(event: Event) {
    return (event.target as HTMLInputElement).value;
  }

  protected setChapter(event: Event) {
    const v = Number(this.val(event));
    this.chapterId.set(v > 0 ? v : null);
  }

  private request(withCounter: boolean): TeamRequest {
    const r = this.result();
    return {
      chapter_id: this.chapterId(), slots: this.slots(), foes: this.selectedFoes(), goal: this.goal(),
      forced: this.forced(), absent: this.absent(), note: this.note(),
      counter: withCounter && r ? { titulaires: r.titulaires, remplacants: r.remplacants, remarque: this.counter() } : null,
    };
  }

  protected async propose(withCounter = false) {
    this.busy.set(true);
    this.message.set('Claude prépare ton équipe…');
    try {
      this.result.set(await this.api.proposeTeam(this.state.current(), this.request(withCounter)));
      this.counter.set('');
      this.message.set('');
    } catch (e) {
      this.message.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }

  protected role(name: string): Role {
    const r = this.result();
    return r?.titulaires.includes(name) ? 'T' : r?.remplacants.includes(name) ? 'R' : 'X';
  }

  protected setRole(name: string, event: Event) {
    const role = this.val(event) as Role;
    this.result.update(r => {
      if (!r) return r;
      const tit = r.titulaires.filter(n => n !== name);
      const rem = r.remplacants.filter(n => n !== name);
      if (role === 'T') tit.push(name);
      if (role === 'R') rem.push(name);
      return { ...r, titulaires: tit, remplacants: rem };
    });
  }

  protected add(event: Event) {
    const name = this.val(event);
    if (!name) return;
    this.result.update(r => {
      if (!r) return r;
      return r.titulaires.length < this.slots()
        ? { ...r, titulaires: [...r.titulaires, name] }
        : { ...r, remplacants: [...r.remplacants, name] };
    });
    (event.target as HTMLSelectElement).value = '';
  }

  /** Applique l'équipe telle qu'affichée (avec tes modifications) : statuts et nombre de places. */
  protected async apply(thenEquip: boolean) {
    const r = this.result();
    if (!r) return;
    this.busy.set(true);
    const route = this.state.current();
    try {
      await Promise.all(this.members().map(m => {
        const deploy: Deploy = r.titulaires.includes(m.name) ? 'Oui' : r.remplacants.includes(m.name) ? 'Remplaçant' : 'Banc';
        return deploy === m.deploy ? null : this.api.updateMember(route, m.name, { deploy });
      }));
      await this.api.updateRoute(route, { slots: this.slots() });
      await this.state.load();
      this.result.set(null);
      this.message.set('Équipe appliquée.');
      if (thenEquip) this.router.navigateByUrl('/equipement');
      else this.members.set(await this.api.roster(route));
    } catch (e) {
      this.message.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
