import { Component, OnInit, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { RouteState } from './route-state';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  protected state = inject(RouteState);

  protected readonly tabs = [
    { path: '/armee', label: 'Armée' },
    { path: '/equipement', label: 'Équipement' },
    { path: '/combat', label: 'Préparer un combat' },
  ];

  ngOnInit() {
    this.state.load();
  }

  protected onRoute(event: Event) {
    this.state.select((event.target as HTMLSelectElement).value);
  }
}
