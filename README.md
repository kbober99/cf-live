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

## MŚ 2027 (Uppsala, 22–25.07.2027)

- `wc2027/predykcje.html` to dashboard symulacji WCA World Championship 2027 (17 konkurencji bez FTO, 2000 zgłoszonych, 10 000 przebiegów). Strona: https://kbober99.github.io/cf-live/wc2027/predykcje.html
- Dane w `src/wc2027/data/`: `roster.json` (lista zgłoszonych z WCA, FMC/4BLD/5BLD/MBLD przycięte do limitu kwalifikacji rankingowej 100/70/70/50 wg rekordu życiowego), `rounds.json`, `behavior.json`.
- Budowanie: `src/wc2027/model/behavior_fit.py`, `src/wc2027/model/sim.py --variant v1 --outdir site/data`, potem `python3 src/wc2027/build_dash.py predykcje.html wc2027/predykcje.html <katalog modelu>`. Katalog modelu musi mieć w `data/` także `persons/`, `comp_dates.json`, `version.json` i `mp_history.json`.
