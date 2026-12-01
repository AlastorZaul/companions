import { Injectable, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from './api.service';
import { Route } from './models';

const KEY = 'fwc-route';

/** Route de jeu sélectionnée (Cai, Leda…), gardée dans le navigateur. */
@Injectable({ providedIn: 'root' })
export class RouteState {
  private api = inject(ApiService);

  readonly routes = signal<Route[]>([]);
  readonly current = signal<string>(localStorage.getItem(KEY) ?? 'cai');
  readonly error = signal<string>('');

  async load() {
    try {
      const list = await this.api.routes();
      this.routes.set(list);
      if (list.length && !list.some(r => r.id === this.current())) this.select(list[0].id);
      this.error.set(list.length ? '' : "Aucune route dans la base : importe d'abord le carnet (scripts/import_carnet.py).");
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }

  select(id: string) {
    this.current.set(id);
    localStorage.setItem(KEY, id);
  }

  route(): Route | undefined {
    return this.routes().find(r => r.id === this.current());
  }
}
