# CF Live

Nakładka na WCA Live w stylu Cube Factory: wyniki rund, klasyfikacje CFL na żywo, pojedynki i tryb slajdów pod rzutnik. Priorytet: CFL FINAL Stryków 2026.

- `index.html` to cała aplikacja (pojedynczy statyczny plik, dane i model symulacji wbudowane).
- Wyniki pobierane na żywo z API WCA Live (`https://live.worldcubeassociation.org/api`).
- `src/` to źródła: `src.html` + pliki JSON, składane skryptem `build.py` w `cf-live.html` (kopiowany tutaj jako `index.html`).

Strona: https://kbober99.github.io/cf-live/
