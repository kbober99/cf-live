"""Buduje wc2027/predykcje.html (MŚ 2027, Uppsala) z szablonu dashboardu CFL (ten sam silnik JS), bez klasyfikacji ligowej.
Użycie: python3 build_dash.py <szablon predykcje.html CFL> <wyjście> <katalog modelu z site/data i data/>
Dodatki względem Etny: kod kraju przy nazwisku i panel „Szanse Polaków” na stronie głównej."""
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
for f in ['behavior.json', 'rounds.json']: inl['model/' + f] = json.load(open(f'{M}/data/{f}'))
roster = json.load(open(f'{M}/data/roster.json'))
for r in roster: r['name'] = r['name'].split(' (')[0]
players = inl['data/players.json']['players']
CC = {r['id']: r['country'] for r in roster if r['id'] in players}
PL = [dict(id=r['id'], name=r['name'], ev=x['ev'], n=x['n'], win=x['win'], medal=x['medal'], final=x['final'], med=x['median_place'])
      for r in roster if r['country'] == 'PL' and r['id'] in players for x in players[r['id']]['events']]
PL_N = sum(r['country'] == 'PL' for r in roster)
PL = [x for x in PL if x['medal'] >= .005 or (x['final'] or 0) >= .05]
PL.sort(key=lambda x: (-x['medal'], -(x['final'] or 0)))
EST = {}
for e in EVS:
    for r in inl[f'data/{e}.json']['model']:
        if not r['nsucc']: EST.setdefault(r['id'], {})[e] = 'nores'
s = s[:i] + json.dumps(inl, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + s[end:]
s, n = re.subn(r'const EST=\{.*?\};\n', lambda m: 'const EST=' + json.dumps(EST, ensure_ascii=False) + ';\nconst CC=' + json.dumps(CC, separators=(',', ':'))
               + ';\nconst PLTOP=' + json.dumps(PL, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n', s, count=1, flags=re.S); assert n == 1
exp = inl['data/summary.json']['meta']['data_export_date'][:10]
exp_pl = '.'.join(str(int(x)) for x in reversed(exp.split('-')))
def rep(a, b, cnt=1):
    global s
    k = s.count(a)
    assert k >= 1 and (cnt is None or k == cnt), (a[:80], k)
    s = s.replace(a, b)
def sub(p, b):
    global s
    s, k = re.subn(p, lambda m: b, s, count=1, flags=re.S); assert k == 1, p[:60]
sub(r'const EVENTS=\[.*?\n\];', """const EVENTS=[
  {id:'333',name:'3x3x3'},{id:'222',name:'2x2x2'},{id:'444',name:'4x4x4'},{id:'555',name:'5x5x5'},
  {id:'666',name:'6x6x6'},{id:'777',name:'7x7x7'},{id:'333bf',name:'3x3x3 bez patrzenia'},
  {id:'333fm',name:'Najmniejsza liczba ruchów'},{id:'333oh',name:'3x3x3 jedną ręką'},{id:'clock',name:'Zegar'},
  {id:'minx',name:'Megaminx'},{id:'pyram',name:'Pyraminx'},{id:'skewb',name:'Skewb'},{id:'sq1',name:'Square-1'},
  {id:'444bf',name:'4x4x4 bez patrzenia'},{id:'555bf',name:'5x5x5 bez patrzenia'},{id:'333mbf',name:'Multi-Blind'},
];""")
rep('<title>CFL Final Stryków 2026 – symulacja</title>', '<title>MŚ 2027 – symulacja</title>')
rep('Profil zawodnika na CFL Final 2026', 'Profil zawodnika na MŚ 2027', 2)
rep('na CFL Final padnie', 'na MŚ padnie')
rep('Szansa na rekord życiowy na MP', 'Szansa na rekord życiowy na MŚ')
rep('CFL Final Stryków 2026 · symulacja Monte Carlo (algorytm z MP 2026)', 'MŚ 2027 · symulacja Monte Carlo (algorytm z CFL Final 2026)')
sub(r'<p class="sub">Hotel 500, Stryków, 12–13 grudnia 2026 · .*?</p>',
    f'<p class="sub">MoYu WCA World Championship 2027 · IFU Arena, Uppsala, 22–25 lipca 2027 · 17 konkurencji (bez FTO, które nie ma jeszcze wyników w eksporcie WCA) · {len(roster)} zgłoszonych (lista WCA z 23.12.2026) · wyniki do eksportu WCA z {exp_pl}</p>')
sub(r'<div><b>Rundy i limity</b>.*?</div>', '<div><b>Rundy i limity</b>Format, limity i awanse ze strony MŚ 2027 (WCA). Wynik ponad limit to DNF. Awans i miejsca liczone wśród wszystkich zawodników (maks. 75% startujących). Cutoffów nie ma.</div>'
    '<div><b>Stawka</b>Lista zgłoszonych z 23.12.2026 (komplet 2000 osób), bez listy rezerwowej i zmian do lipca. FMC, 4BLD, 5BLD i MBLD mają kwalifikację rankingową (top 100 / 70 / 70 / 50). Przyjęto, że wystartuje tylu najlepszych według rekordu życiowego spośród zgłoszonych.</div>'
    '<div><b>Kogo pokazujemy</b>Symulowana jest cała stawka, a w tabelach są: 60 najlepszych według oczekiwanego miejsca, każdy z szansą na finał co najmniej 0,5% i wszyscy Polacy.</div>'
    '<div><b>Czego model nie wie</b>Do zawodów zostało 7 miesięcy. Model zakłada formę z grudnia 2026: nie przewiduje postępu, przerw w treningu ani wycofań, więc szanse faworytów są raczej zawyżone.</div>')
sub(r'<div><b>Cutoff</b>.*?</div>', '')
rep('<div class="eyebrow">CFL Final Stryków 2026</div>', '<div class="eyebrow">MŚ 2027</div>')
rep('<div class="eyebrow">Zawodnik · CFL Final Stryków 2026</div>', '<div class="eyebrow">Zawodnik · MŚ 2027</div>')
rep('<h1>CFL Final Stryków 2026</h1>', '<h1>Mistrzostwa Świata 2027</h1>')
rep('<a class="tab" href="#klasyfikacja" id="ht-gc">Klasyfikacja CFL 2026</a>', '<a class="tab" href="#klasyfikacja" id="ht-gc" hidden>Klasyfikacja</a>')
rep("gcView=h==='klasyfikacja';", "gcView=false;")
# cztery rundy 3x3: przedostatnia runda to zawsze półfinał, gdy są co najmniej trzy
rep("(D.rounds.length===3&&i===1?", "(D.rounds.length>=3&&i===D.rounds.length-2?")
rep("(nr===3&&ri===1?", "(nr>=3&&ri===nr-2?")
sub(r"Zawodnik spoza Polski: startuje na MP, ale nie jest klasyfikowany do miejsc i medali", "Zawodnik poza pokazywaną czołówką")
sub(r"Brak symulowanych szans dla tego zawodnika: miejsca i medale MP liczone są tylko wśród Polaków\.", "Ten zawodnik nie jest w pokazywanej czołówce żadnej konkurencji.")
rep("(np. Clock: DNF ×0,73, czas +3,4%;", "(np. Clock: DNF ×0,58, czas +3,8%;")
rep("(średnia stracona) DNF rate ×2.", "(średnia stracona) DNF rate ×2–5, zależnie od konkurencji.")
rep("${r.c.length} zawodników$", "${r.c.length} pokazywanych zawodników$")
# kod kraju przy nazwisku
rep("const isNew=id=>", "const cc=id=>CC[id]?` <span class=\"cc${CC[id]==='PL'?' cc-pl':''}\">${CC[id]}</span>`:'';\nconst isNew=id=>")
rep('${esc(name)}</a>${estBadge(id,ev)}`+', '${esc(name)}</a>${cc(id)}${estBadge(id,ev)}`+')
rep('.pname{color:inherit;', '.cc{font-size:10px;font-weight:700;letter-spacing:.04em;color:var(--muted);margin-left:3px}\n.cc-pl{color:var(--red)}\n.pname{color:inherit;')
# panel Polaków
rep('    <h2 class="section-title">Konkurencje <small>', f'''    <section class="panel" style="margin-bottom:28px">
      <div class="ph"><span class="pt">Szanse Polaków</span><span class="muted" style="font-size:12px">{PL_N} zgłoszonych</span></div>
      <div class="pb" style="padding-block:0"><p class="note">Starty z szansą na medal co najmniej 0,5% lub na finał co najmniej 5%, od największej szansy na medal.</p></div>
      <div class="tw" style="max-height:460px"><table><thead><tr><th>Zawodnik</th><th>Konkurencja</th><th>Złoto</th><th>Medal</th><th>Finał</th><th>Mediana msc</th></tr></thead><tbody id="pltop-body"></tbody></table></div>
    </section>
    <h2 class="section-title">Konkurencje <small>''')
rep("  sortPlayers(pSortCol,true);\n", """  document.getElementById('pltop-body').innerHTML=PLTOP.map(r=>`<tr><td>${who(r.name,r.id,r.ev)}</td><td><a class="evlink" href="#e-${r.ev}">${esc(EV[r.ev].name)}</a></td><td class="pv">${pct(r.win)}</td><td class="pv">${pct(r.medal)}</td>${r.final==null?'<td class="muted" title="Jedna runda">—</td>':`<td class="pv">${pct(r.final)}</td>`}<td class="mono">${String(r.med).replace('.',',').replace(/,0$/,'')}</td></tr>`).join('');
  sortPlayers(pSortCol,true);
""")
tail = s[s.index('</script>', i):]
for b in ['CFL Final', 'Stryk', 'Hotel 500', 'Etna']:
    if b in tail: print('UWAGA pozostało:', b, tail.count(b))
open(OUT, 'w', encoding='utf-8').write(s); print(OUT, len(s) // 1000, 'kB; EST', sum(len(v) for v in EST.values()), 'PLTOP', len(PL), 'pokazanych', len(CC))
