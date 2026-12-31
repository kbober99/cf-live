# CF Live

Nakładka na WCA Live w stylu Cube Factory: wyniki rund, klasyfikacje CFL na żywo, pojedynki i tryb slajdów pod rzutnik. Priorytet: CFL FINAL Stryków 2026.

- `index.html` to cała aplikacja (pojedynczy statyczny plik, dane i model symulacji wbudowane).
- Wyniki pobierane na żywo z API WCA Live (`https://live.worldcubeassociation.org/api`).
- `src/` to źródła: `src.html` + pliki JSON, składane skryptem `build.py` w `cf-live.html` (kopiowany tutaj jako `index.html`).

Strona: https://kbober99.github.io/cf-live/

Predykcje CFL Final Stryków 2026 (dashboard symulacji): https://kbober99.github.io/cf-live/predykcje.html

## GLS Final 2026 (Gdańska Liga Speedcubingu)

- `gls/index.html` to ta sama aplikacja z profilem ligi GLS (punktacja GLS 2026, OPEN + Seniorzy z 3x3, motyw GLS). Strona: https://kbober99.github.io/cf-live/gls/
- `gls/predykcje.html` to dashboard symulacji GLS Gdańsk Final 2026 (10 000 przebiegów).
- Budowanie: `python3 src/build_gls.py` (dane w `src/gls/`: klasyfikacje przed finałem z gls.pawelduraj.dev, lista zgłoszeń, rundy, modele KDE). Skrypty symulacji i punktacji GLS w `src/gls/model/`.

BrizZon Sylwester Open 2026: https://kbober99.github.io/cf-live/brizzon/ (`brizzon/index.html`, budowane `src/build_brizzon.py`; dane w `src/brizzon/` z publicznego WCIF i historii WCA przez `src/brizzon/prep.py`).
