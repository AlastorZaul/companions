import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'armee' },
  { path: 'armee', title: 'Armée · Fortune\'s Weave', loadComponent: () => import('./pages/armee/armee').then(m => m.ArmeePage) },
  { path: 'equipement', title: 'Équipement · Fortune\'s Weave', loadComponent: () => import('./pages/equipement/equipement').then(m => m.EquipementPage) },
  { path: 'combat', title: 'Préparer un combat · Fortune\'s Weave', loadComponent: () => import('./pages/combat/combat').then(m => m.CombatPage) },
  { path: '**', redirectTo: 'armee' },
];
