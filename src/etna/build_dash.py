"""Buduje etna/predykcje.html (Etna Open 2026, Katania) z szablonu dashboardu CFL (ten sam silnik JS), bez klasyfikacji ligowej.
Użycie: python3 build_dash.py <szablon predykcje.html CFL> <wyjście> <katalog modelu z site/data i data/>
Model: model/sim.py (algorytm CFL/MP, wariant v1) + format 'D' = dual rounds (dwie rundy Ao5 bez eliminacji, liczy się lepsza średnia)."""
import json, re, sys, os
TPL, OUT, M = sys.argv[1], sys.argv[2], sys.argv[3]
D = os.path.join(M, 'site', 'data')
rounds = json.load(open(f'{M}/data/rounds.json'))
EVS = [r['id'] for r in rounds]
s = open(TPL, encoding='utf-8').read()
i = s.index('window.__INLINE=') + len('window.__INLINE='); old, end = json.JSONDecoder().raw_decode(s, i)
inl = {}
for e in EVS:
    inl[f'data/{e}.json'] = json.load(open(f'{D}/{e}.json')); inl[f'data/sims/{e}.json'] = json.load(open(f'{D}/sims/{e}.json'))
for f in ['players.json', 'summary.json']: inl['data/' + f] = json.load(open(f'{D}/{f}'))
for f in ['behavior.json', 'roster.json', 'rounds.json']: inl['model/' + f] = json.load(open(f'{M}/data/{f}'))
EST = {}
for e in EVS:
    for r in inl[f'data/{e}.json']['model']:
        if r['id'].startswith('NOWY'): EST.setdefault(r['id'], {})[e] = 'new'
        elif not r['nsucc']: EST.setdefault(r['id'], {})[e] = 'nores'
s = s[:i] + json.dumps(inl, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + s[end:]
s, n = re.subn(r'const EST=\{.*?\};\n', lambda m: 'const EST=' + json.dumps(EST, ensure_ascii=False) + ';\n', s, count=1, flags=re.S); assert n == 1
n_comp = len(inl['model/roster.json'])
exp = inl['data/summary.json']['meta']['data_export_date'][:10]
exp_pl = '.'.join(str(int(x)) for x in reversed(exp.split('-')))
def rep(a, b, cnt=1):
    global s
    k = s.count(a)
    assert k >= 1 and (cnt is None or k == cnt), (a[:80], k)
    s = s.replace(a, b)
rep("""const EVENTS=[
  {id:'333',name:'3x3x3'},{id:'222',name:'2x2x2'},{id:'444',name:'4x4x4'},{id:'333bf',name:'3x3x3 bez patrzenia'},
  {id:'333oh',name:'3x3x3 jedną ręką'},{id:'clock',name:'Zegar'},{id:'minx',name:'Megaminx'},
  {id:'pyram',name:'Pyraminx'},{id:'skewb',name:'Skewb'},
];""", """const EVENTS=[
  {id:'333',name:'3x3x3'},{id:'222',name:'2x2x2'},{id:'444',name:'4x4x4'},{id:'555',name:'5x5x5'},
  {id:'666',name:'6x6x6'},{id:'777',name:'7x7x7'},{id:'333bf',name:'3x3x3 bez patrzenia'},
  {id:'333fm',name:'Najmniejsza liczba ruchów'},{id:'333oh',name:'3x3x3 jedną ręką'},{id:'clock',name:'Zegar'},
  {id:'minx',name:'Megaminx'},{id:'pyram',name:'Pyraminx'},{id:'skewb',name:'Skewb'},{id:'sq1',name:'Square-1'},
  {id:'444bf',name:'4x4x4 bez patrzenia'},{id:'555bf',name:'5x5x5 bez patrzenia'},{id:'333mbf',name:'Multi-Blind'},
];""")
rep("const FMT_NAME={a:'Ao5',", "const FMT_NAME={D:'2× Ao5 (dual rounds, liczy się lepsza średnia)',a:'Ao5',")
rep("isAvgFmt=fmt==='a'||fmt==='m',", "isAvgFmt=fmt==='a'||fmt==='m'||fmt==='D',")
rep('<title>CFL Final Stryków 2026 – symulacja</title>', '<title>Etna Open 2026 – symulacja</title>')
rep('Profil zawodnika na CFL Final 2026', 'Profil zawodnika na Etna Open 2026', 2)
rep('na CFL Final padnie', 'na Etna Open padnie')
rep('CFL Final Stryków 2026 · symulacja Monte Carlo (algorytm z MP 2026)', 'Etna Open 2026 · symulacja Monte Carlo (algorytm z CFL Final 2026)')
s, n = re.subn(r'<p class="sub">Hotel 500, Stryków, 12–13 grudnia 2026 · .*?</p>',
    f'<p class="sub">Porte di Catania, Katania (Sycylia), 18–20 grudnia 2026 · szanse na wygraną i podium w 17 konkurencjach, finał 3x3x3 · {n_comp} zawodników (lista zgłoszeń WCA) · wyniki do eksportu WCA z {exp_pl}</p>', s, count=1); assert n == 1
rep('WCIF CFL Final Stryków 2026. Wynik ponad limit to DNF; w BLD limit łączny na rundę.',
    'strony zawodów Etna Open 2026 (WCA). Wynik ponad limit to DNF; w BLD limit łączny na rundę (4BLD i 5BLD mają w regulaminie wspólny limit 60 min, model liczy go osobno dla każdej konkurencji). Dual rounds (2x2, 4x4, Pyraminx, Skewb): obie rundy Ao5 bez eliminacji, wszyscy startują w obu, o miejscu decyduje lepsza średnia z dwóch rund (przy remisie lepszy single).')
rep('<b>Cutoff</b>4x4, OH, Clock, Megaminx i Skewb: kto w 2 pierwszych próbach',
    '<b>Cutoff</b>4x4 (2:00), 5x5 (3:00), Megaminx (2:30): kto w 2 pierwszych próbach (w dual rounds osobno w każdej rundzie)')
s = s.replace('kończy rundę po 2 próbach i jest klasyfikowany za wszystkimi ze średnią, według najlepszej próby.',
    'kończy rundę po 2 próbach i jest klasyfikowany za wszystkimi ze średnią, według najlepszej próby. 6x6 (4:00) i 7x7 (6:00): cutoff w 1. próbie.', 1)
rep('<div class="eyebrow">CFL Final Stryków 2026</div>', '<div class="eyebrow">Etna Open 2026</div>')
rep('<div class="eyebrow">Zawodnik · CFL Final Stryków 2026</div>', '<div class="eyebrow">Zawodnik · Etna Open 2026</div>')
rep('<h1>CFL Final Stryków 2026</h1>', '<h1>Etna Open 2026</h1>')
# brak ligi: ukryta zakładka klasyfikacji
rep('<a class="tab" href="#klasyfikacja" id="ht-gc">Klasyfikacja CFL 2026</a>', '<a class="tab" href="#klasyfikacja" id="ht-gc" hidden>Klasyfikacja</a>')
rep("gcView=h==='klasyfikacja';", "gcView=false;")
left = [b for b in ['CFL Final', 'Stryk', 'Hotel 500'] if b in s[s.index('</script>', i):]]
for b in left: print('UWAGA pozostało:', b, s[s.index('</script>', i):].count(b))
open(OUT, 'w', encoding='utf-8').write(s); print(OUT, len(s), 'EST', sum(len(v) for v in EST.values()))
