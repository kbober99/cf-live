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

## Etna Open 2026 (Katania, 18–20.12.2026)

- `etna/predykcje.html` to dashboard symulacji Etna Open 2026 (17 konkurencji, 75 zawodników, 10 000 przebiegów), ten sam silnik co predykcje CFL, bez klasyfikacji ligowej. Strona: https://kbober99.github.io/cf-live/etna/predykcje.html
- Budowanie: `src/etna/model/sim.py` (algorytm CFL, wariant v1, dodany format `D` = dual rounds: dwie rundy Ao5 bez eliminacji, liczy się lepsza średnia), potem `python3 src/etna/build_dash.py predykcje.html etna/predykcje.html <katalog modelu>`. Lista zgłoszeń i rundy w `src/etna/data/`.
