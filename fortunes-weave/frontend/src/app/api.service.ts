import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, InjectionToken, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import {
  Chapter, EquipmentProposal, EquipmentResult, Item, Loadout, Member, MemberPatch, Route, TeamProposal, TeamRequest,
} from './models';

/** Adresse de l'API FastAPI (modifiable dans app.config.ts). */
export const API_URL = new InjectionToken<string>('API_URL', { factory: () => 'http://127.0.0.1:8000' });

/** Message lisible à partir d'une erreur HTTP (FastAPI renvoie { detail }). */
export function errorMessage(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    if (e.status === 0) return "L'API ne répond pas : lance « uvicorn app.main:app --reload » dans le projet.";
    const detail = e.error?.detail;
    if (typeof detail === 'string') return detail;
    return `Erreur ${e.status}`;
  }
  return String(e);
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  private base = inject(API_URL);

  private get<T>(path: string) { return firstValueFrom(this.http.get<T>(this.base + path)); }
  private post<T>(path: string, body: unknown, params?: Record<string, string>) {
    return firstValueFrom(this.http.post<T>(this.base + path, body, { params }));
  }
  private patch<T>(path: string, body: unknown) { return firstValueFrom(this.http.patch<T>(this.base + path, body)); }
  private put<T>(path: string, body: unknown) { return firstValueFrom(this.http.put<T>(this.base + path, body)); }

  routes() { return this.get<Route[]>('/routes'); }
  updateRoute(id: string, body: Partial<Route>) { return this.patch<Route>(`/routes/${id}`, body); }

  roster(route: string) { return this.get<Member[]>(`/routes/${route}/roster`); }
  updateMember(route: string, name: string, body: MemberPatch) {
    return this.patch<Member>(`/routes/${route}/roster/${encodeURIComponent(name)}`, body);
  }

  convoy(route: string) { return this.get<Item[]>(`/routes/${route}/convoy`); }

  equipment(route: string) { return this.get<Record<string, Loadout>>(`/routes/${route}/equipment`); }
  saveEquipment(route: string, body: Record<string, Loadout>) { return this.put<EquipmentResult>(`/routes/${route}/equipment`, body); }
  proposeEquipment(route: string) { return this.post<EquipmentProposal>(`/routes/${route}/proposals/equipment`, {}); }

  chapters(route: string) { return this.get<Chapter[]>(`/routes/${route}/chapters`); }
  proposeTeam(route: string, body: TeamRequest, apply = false) {
    return this.post<TeamProposal>(`/routes/${route}/proposals/team`, body, { apply: String(apply) });
  }
}
