"""Odświeża predykcje.html (dashboard CFL) danymi z nowej symulacji: podmienia window.__INLINE i daty w nagłówku.
Użycie: python3 build_dash.py <predykcje.html> <katalog modelu (cfl_model)> <data listy zgłoszeń, np. 8.12.2026>
Katalog modelu: site/data/*.json (sim.py --variant v1 z CFL_RAW=1), site/data/cfl.json (cfl_points.season),
site/data/prizes.json (prizes.run), data/roster.json, data/rounds.json, data/behavior.json, gc/standings.json."""
import json, re, sys, os
HTML, M, REGDATE = sys.argv[1], sys.argv[2], sys.argv[3]
D = os.path.join(M, 'site', 'data')
EVS = ['333','222','444','333bf','333oh','clock','minx','pyram','skewb']
s = open(HTML, encoding='utf-8').read()
i = s.index('window.__INLINE=') + len('window.__INLINE='); old, end = json.JSONDecoder().raw_decode(s, i)
inl = {}
for e in EVS:
    inl[f'data/{e}.json'] = json.load(open(f'{D}/{e}.json')); inl[f'data/sims/{e}.json'] = json.load(open(f'{D}/sims/{e}.json'))
for f in ['cfl.json', 'players.json', 'prizes.json', 'summary.json']: inl['data/' + f] = json.load(open(f'{D}/{f}'))
inl['model/behavior.json'] = json.load(open(f'{M}/data/behavior.json'))
inl['model/roster.json'] = json.load(open(f'{M}/data/roster.json'))
inl['model/rounds.json'] = json.load(open(f'{M}/data/rounds.json'))
inl['model/standings.json'] = json.load(open(f'{M}/gc/standings.json'))
assert set(inl) == set(old), set(inl) ^ set(old)
inl = {k: inl[k] for k in old}
EST = {}
for e in EVS:
    for r in inl[f'data/{e}.json']['model']:
        if r['id'].startswith('NOWY'): EST.setdefault(r['id'], {})[e] = 'new'
        elif not r['nsucc']: EST.setdefault(r['id'], {})[e] = 'nores'
s = s[:i] + json.dumps(inl, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + s[end:]
s, n = re.subn(r'const EST=\{.*?\};\n', lambda m: 'const EST=' + json.dumps(EST, ensure_ascii=False) + ';\n', s, count=1, flags=re.S); assert n == 1
n_comp = len(inl['model/roster.json'])
s, n = re.subn(r'· \d+ zawodników \(lista zgłoszeń z [0-9.]+\)', f'· {n_comp} zawodników (lista zgłoszeń z {REGDATE})', s); assert n == 1
TXT = [('Przy równej liczbie punktów zawodnicy dzielą miejsce (model nie stosuje kryteriów medalowych z regulaminu).',
        'Przy równej liczbie punktów decyduje suma punktów bazowych, potem liczba 1., 2., 3.… miejsc (sezon CFL 2026 i CFL FINAL), jak w regulaminie. Wspólne miejsce tylko przy pełnym remisie wszystkich kryteriów.'),
       ('Przy remisie punktowym nagrody za zajmowane miejsca są dzielone po równo (regulamin rozstrzyga remisy medalami).',
        'Remis punktowy rozstrzygają kryteria z regulaminu (punkty bazowe, potem liczba 1., 2., 3.… miejsc); nagrody dzielone po równo tylko przy pełnym remisie.')]
def fix_text(s):
    for a, b in TXT: s = s.replace(a, b)
    return s
s = fix_text(s)
open(HTML, 'w', encoding='utf-8').write(s); print('ok', len(s), 'EST', sum(len(v) for v in EST.values()))
