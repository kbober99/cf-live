"""Buduje CF Live dla GLS Final (Gdańska Liga Speedcubingu): ten sam src.html, dane i profil ligi GLS.
Wynik: ../gls/index.html (GitHub Pages: /cf-live/gls/). Każdy build = nowe losowanie demo (SEED=… wymusza)."""
import json, re, os, random
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, 'gls')
tsv = lambda f: [[l.split('\t')[0], int(l.rstrip('\n').split('\t')[1])] for l in open(os.path.join(G, f), encoding='utf-8') if l.strip()]
rounds = json.load(open(os.path.join(G, 'rounds.json')))
SCHED = [("555-1","2026-12-05T09:30"),("333oh-1","2026-12-05T10:50"),("444-1","2026-12-05T12:00"),("555-2","2026-12-05T14:25"),("333oh-2","2026-12-05T14:50"),
         ("skewb-1","2026-12-05T15:15"),("444-2","2026-12-05T16:35"),("skewb-2","2026-12-05T17:00"),("222-1","2026-12-06T09:20"),("pyram-1","2026-12-06T10:40"),
         ("333-1","2026-12-06T12:00"),("333-2","2026-12-06T14:50"),("pyram-2","2026-12-06T16:20"),("222-2","2026-12-06T16:40"),("333-3","2026-12-06T17:00")]
# pojedynki: najciekawsze walki o miejsca wg symulacji przed finałem (dashboard GLS, 10 000 losowań, 4.12)
W, F = "Najbardziej wyrównane", "Z wyraźnym faworytem"
P = lambda n, p: {'name': n, 'pre': p}
DUELS = [
    dict(group=W, table='open', places=[6, 7], people=[P('Mateusz Szwugier', '59% 6., 33% 7.'), P('Łukasz Dubicki', '31% 6., 66% 7.')]),
    dict(group=W, table='open', places=[9, 10], people=[P('Przemysław Rogalski', '65% 9., 35% 10.'), P('Olaf Kuźmiński', '35% 9., 59% 10.')]),
    dict(group=W, table='ev:444', places=[2, 3], people=[P('Adam Kędziorski', '46% srebra, 42% brązu'), P('Olaf Kuźmiński', '37% srebra, 46% brązu'), P('Teodor Zajder', '16% srebra, 5% brązu')]),
    dict(group=W, table='ev:222', places=[2], people=[P('Olaf Kuźmiński', '40%'), P('Stefan Zajder', '34%'), P('Teodor Zajder', '11%')]),
    dict(group=W, table='ev:333', places=[3], people=[P('Adam Kędziorski', '52%'), P('Stefan Zajder', '29%'), P('Igor Ośmiałowski', '11%')]),
    dict(group=W, table='ev:skewb', places=[1], people=[P('Dominik Szajek', '44%'), P('Olaf Kuźmiński', '17%'), P('Hubert Darłak', '15%'), P('Hubert Seelieb', '8%')]),
    dict(group=W, table='ev:pyram', places=[1], people=[P('Jakub Hibszer', '56%'), P('Adam Kędziorski', '17%'), P('Olaf Kuźmiński', '9%'), P('Paweł Dominiczak', '9%')]),
    dict(group=F, table='open', places=[4, 5], people=[P('Hubert Darłak', '86% 4., 12% 5.'), P('Marcin Wawiórko', '13% 4., 78% 5.')]),
    dict(group=F, table='cat:seniorzy', places=[1], people=[P('Sebastian Kierznikiewicz', '94%'), P('Mateusz Zajder', '13%')]),
    dict(group=F, table='cat:seniorzy', places=[2, 3], people=[P('Mateusz Zajder', '81% srebra, 6% brązu'), P('Przemysław Kanarski', '13% srebra, 87% brązu')]),
    dict(group=F, table='ev:333', places=[1], people=[P('Teodor Zajder', '79%'), P('Olaf Kuźmiński', '21%')]),
    dict(group=F, table='ev:333oh', places=[1], people=[P('Teodor Zajder', '68%'), P('Igor Ośmiałowski', '28%')]),
    dict(group=F, table='ev:555', places=[3], people=[P('Olaf Kuźmiński', '58%'), P('Teodor Zajder', '14%'), P('Majk Tomas', '11%'), P('Łukasz Dubicki', '10%')]),
]
profile = dict(
    id='gls', short='GLS', finalId='GLSGdanskFinal2026', finalName='GLS Gdańsk Final 2026', theme='gls', dayBreak=8,
    league=['333','222','444','555','333oh','pyram','skewb'],
    cats={'seniorzy': {'name': 'Seniorzy', 'key': '4_0', 'events': ['333']}},
    schedule=[k for k, _ in SCHED], publicUrl='https://kbober99.github.io/cf-live/gls/',
    config=dict(
        competitions=[
            {'wcaId': 'GLSGdanskFinal2026', 'name': 'GLS Gdańsk Final 2026', 'search': 'GLS Gdańsk Final', 'league': True, 'start': '2026-12-05'},
            {'wcaId': 'GLSGdanskVII2026', 'name': 'GLS Gdańsk VII 2026 (test na prawdziwych danych)', 'search': 'GLS Gdańsk VII', 'league': True, 'test': True}],
        schedule={k.replace('-', '-r'): t + ':00+01:00' for k, t in SCHED},
        extraMembers={'seniorzy': []}, duels=DUELS, boardGroups={}, aliases={}))
# demo: R1 wpisywane grupami (~30 osób), stały podział z kolejności zgłoszeń
ros = json.load(open(os.path.join(G, 'roster.json')))
groups = {}
for e in profile['league']:
    ppl = [r['name'] for r in ros if e in r['events']]; random.Random(e).shuffle(ppl)
    k = max(1, round(len(ppl) / 30)); groups[e] = {n: 1 + i * k // len(ppl) for i, n in enumerate(ppl)}
data = dict(standings={'1_0': tsv('standings_open.tsv'), '4_0': tsv('standings_seniorzy.tsv')},
            roster=[{k: r[k] for k in ('id', 'name', 'events', 'reserve')} for r in json.load(open(os.path.join(G, 'roster.json')))],
            rounds=rounds, profile=profile, icons=json.load(open(os.path.join(H, 'icons.json'))), groups=groups, cflrec={}, pbavg=json.load(open(os.path.join(G, 'pbavg.json'))))
dj = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
mj = open(os.path.join(G, 'models.json')).read().replace('</', '<\\/')
out = open(os.path.join(H, 'src.html'), encoding='utf-8').read().replace('/*DATA*/', dj).replace('/*MODELS*/', mj)
seed = int(os.environ.get('SEED') or random.randint(1000, 999999))
out, n = re.subn(r'const DEMO_SEED = \d+;', 'const DEMO_SEED = %d;' % seed, out); assert n == 1
# logo GLS (wycięte z grafiki punktacji, webp 160 px) zamiast napisu
import base64
LOGO = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(G, 'logo.webp'), 'rb').read()).decode()
# etykiety: nazwa finału i ligi
for a, b in [('CFL FINAL', 'GLS FINAL'), ('Pkt CFL', 'Pkt GLS'), ('<title>CF Live</title>', '<title>GLS Live</title>'),
             ('liczyć klasyfikacje CFL', 'liczyć klasyfikacje GLS'), ('CF Live · ekran', 'GLS Live · ekran'), ('<a class="logo" href="#wyniki"><b>CF</b>Live</a>', '<a class="logo" href="#wyniki" title="GLS Live"><img src="%s" alt="GLS"></a>' % LOGO), ('<div class="s-logo"><b>CF</b>LIVE</div>', '<div class="s-logo"><img src="%s" alt="GLS"></div>' % LOGO)]:
    out = out.replace(a, b)
os.makedirs(os.path.join(H, '..', 'gls'), exist_ok=True)
open(os.path.join(H, '..', 'gls', 'index.html'), 'w', encoding='utf-8').write(out)
print('DEMO_SEED', seed, len(out))
