import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('affiche le titre et les onglets', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('h1')?.textContent).toContain("Fortune's Weave Companion");
    expect([...el.querySelectorAll('nav a')].map(a => a.textContent?.trim())).toEqual(['Armée', 'Équipement', 'Préparer un combat']);
  });

  it('charge la liste des routes et propose un sélecteur', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('http://127.0.0.1:8000/routes').flush([{ id: 'cai', label: 'Cai', renown: 8, slots: 6 }]);
    await fixture.whenStable();
    fixture.detectChanges();
    const select = (fixture.nativeElement as HTMLElement).querySelector('header select') as HTMLSelectElement;
    expect(select.options[0].textContent).toContain('Cai');
  });
});
