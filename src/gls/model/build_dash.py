"""Buduje GLS_Final_Gdansk_2026_predykcje.html z szablonu dashboardu CFL (ten sam silnik JS, dane GLS)."""
import json, re, sys, os
TPL, OUT = sys.argv[1], sys.argv[2]
G = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(G, 'site', 'data')
s = open(TPL, encoding='utf-8').read()
i = s.index('window.__INLINE=') + len('window.__INLINE='); old, end = json.JSONDecoder().raw_decode(s, i)
EVS = ['333','222','444','555','333oh','pyram','skewb']
inl = {}
for e in EVS:
    inl[f'data/{e}.json'] = json.load(open(f'{D}/{e}.json')); inl[f'data/sims/{e}.json'] = json.load(open(f'{D}/sims/{e}.json'))
for f in ['players.json','summary.json','gls.json']: inl['data/'+f] = json.load(open(f'{D}/{f}'))
inl['model/roster.json'] = json.load(open(f'{G}/data/roster.json')); inl['model/rounds.json'] = json.load(open(f'{G}/data/rounds.json'))
inl['model/behavior.json'] = json.load(open(f'{G}/data/behavior.json'))
# szacunki: debiutanci bez WCA ID i brak udanych ułożeń w konkurencji
EST = {}
for e in EVS:
    for r in inl[f'data/{e}.json']['model']:
        if r['id'].startswith('NOID_'): EST.setdefault(r['id'], {})[e] = 'new'
        elif not r['nsucc']: EST.setdefault(r['id'], {})[e] = 'nores'
s = s[:i] + json.dumps(inl, ensure_ascii=False, separators=(',',':')).replace('</','<\\/') + s[end:]
n_comp = len(inl['model/roster.json'])
def rep(a, b, cnt=1):
    global s
    k = s.count(a)
    assert k >= 1 and (cnt is None or k == cnt), (a[:80], k)
    s = s.replace(a, b)
# ── dane i nazwy ──
rep("""const EVENTS=[
  {id:'333',name:'3x3x3'},{id:'222',name:'2x2x2'},{id:'444',name:'4x4x4'},{id:'333bf',name:'3x3x3 bez patrzenia'},
  {id:'333oh',name:'3x3x3 jedną ręką'},{id:'clock',name:'Zegar'},{id:'minx',name:'Megaminx'},
  {id:'pyram',name:'Pyraminx'},{id:'skewb',name:'Skewb'},
];""", """const EVENTS=[
  {id:'333',name:'3x3x3'},{id:'222',name:'2x2x2'},{id:'444',name:'4x4x4'},{id:'555',name:'5x5x5'},
  {id:'333oh',name:'3x3x3 jedną ręką'},{id:'pyram',name:'Pyraminx'},{id:'skewb',name:'Skewb'},
];""")
s = re.sub(r'const EST=\{.*?\};\n', lambda m: 'const EST=' + json.dumps(EST, ensure_ascii=False) + ';\n', s, count=1, flags=re.S)
rep("const isNew=id=>/^NOWY/.test(id||'');", "const isNew=id=>/^NOID_/.test(id||'');")
rep('Profil zawodnika na CFL Final 2026', 'Profil zawodnika na GLS Final 2026', 2)
rep('CFL Final Stryków 2026', 'GLS Gdańsk Final 2026', None)
rep('na CFL Final padnie', 'na GLS Final padnie')
rep('<title>GLS Gdańsk Final 2026 – symulacja</title>', '<title>GLS Final 2026 – symulacja</title>')
rep('Hotel 500, Stryków, 12–13 grudnia 2026 · szanse na wygraną, podium i finał w 9 konkurencjach · 110 zawodników (lista zgłoszeń z 27.11.2026)',
    f'Szkoła Podstawowa nr 48, Gdańsk, 5–6 grudnia 2026 · szanse na wygraną, podium i finał w 7 konkurencjach · {n_comp} zawodników (lista zgłoszeń WCA)')
rep('Klasyfikacja CFL 2026', 'Klasyfikacja GLS 2026')
rep('(algorytm z MP 2026)', '(algorytm z CFL Final 2026)')
# historia: medale z finałów GLS zamiast MP
rep("card('Nowy mistrz Polski'", "card('Nowy mistrz GLS Final'")
rep('bez złota MP w tej', 'bez złota GLS Final w tej')
rep('pierwszy medal MP w tej', 'pierwszy medal GLS Final w tej')
rep('medaliści MP w tej', 'medaliści GLS Final w tej')
rep('pierwszy medal MP z szansą', 'pierwszy medal GLS Final z szansą')
rep('Medale MP w tej konkurencji i szanse na 2026</span><span class="muted" style="font-size:12px">Mistrzostwa Polski 2005–2025',
    'Medale GLS Final w tej konkurencji i szanse na 2026</span><span class="muted" style="font-size:12px">GLS Final 2023 i 2025')
s = re.sub(r'<p class="note">Medale liczone tylko wśród Polaków:.*?</p>',
    '<p class="note">Medale z finałów GLS 2023 i 2025 (wyniki WCA). Uwzględnieni są zawodnicy GLS Final 2026 z medalem finału w tej konkurencji lub z szansą na medal co najmniej 1%.</p>', s, count=1, flags=re.S)
rep('<th>Medale MP</th>', '<th>Medale GLS Final</th>')
rep('Szansa na rekord życiowy na MP', 'Szansa na rekord życiowy na GLS Final')
# ── motyw GLS: morski granat + pomarańcz (logo: słońce nad falą) ──
rep("""/* Układ: barwy Cube Factory League. Granatowy pas nagłówka (#161432) z malinową krawędzią (#CA215B),
   złoto finału jako trzeci akcent. Nagłówki Rubik wersalikami z malinowym podkreśleniem, tekst Ubuntu. */""",
    """/* Układ: barwy GLS (logo: słońce nad morską falą). Głęboki morski granat, pomarańcz słońca jako akcent,
   turkus fali jako drugi kolor. Nagłówki Rubik, tekst Ubuntu. */""")
for a, b in [('--paper:#f8f6f6;--card:#ffffff;--sunk:#efebeb;', '--paper:#f6f8f9;--card:#ffffff;--sunk:#e9eff2;'),
             ('--ink:#161432;--muted:#5f5b78;--rule:#e6e0e0;--rule2:#d6cece;', '--ink:#0f2f44;--muted:#56707f;--rule:#dfe7eb;--rule2:#cbd8de;'),
             ('--red:#ca215b;--red-soft:rgba(202,33,91,0.08);--red-line:rgba(202,33,91,0.3);', '--red:#e5671e;--red-soft:rgba(229,103,30,0.09);--red-line:rgba(229,103,30,0.32);'),
             ('--hover:rgba(22,20,50,0.04);--grid:rgba(22,20,50,0.08);', '--hover:rgba(15,47,68,0.04);--grid:rgba(15,47,68,0.08);'),
             ('--navy:#161432;--navy-ink:#f8f6f6;--navy-muted:#c9c3dd;', '--navy:#0f2f44;--navy-ink:#f6f8f9;--navy-muted:#b9cdd6;')]:
    rep(a, b)
for a, b in [('--paper:#0f0d24;--card:#18163a;--sunk:#211e48;', '--paper:#08141c;--card:#0f2230;--sunk:#14303f;'),
             ('--ink:#f8f6f6;--muted:#aaa5c6;--rule:#2b2853;--rule2:#3a3668;', '--ink:#f1f5f7;--muted:#9fb6c2;--rule:#1d3a4b;--rule2:#295064;'),
             ('--red:#ec4a82;--red-soft:rgba(236,74,130,0.13);--red-line:rgba(236,74,130,0.38);', '--red:#f58a3d;--red-soft:rgba(245,138,61,0.14);--red-line:rgba(245,138,61,0.4);'),
             ('--navy:#07061a;--navy-ink:#f8f6f6;--navy-muted:#aaa5c6;', '--navy:#061017;--navy-ink:#f1f5f7;--navy-muted:#9fb6c2;')]:
    rep(a, b, 2)
rep(".flag::before{content:'';background:#ffffff;border-bottom:1px solid var(--rule)}", ".flag::before{content:'';background:linear-gradient(90deg,#f4a340,#f7cf5a)}")
rep(".flag::after{content:'';background:#d4213d}", ".flag::after{content:'';background:linear-gradient(90deg,#1c6f97,#2a9db5)}")
rep(".eyebrow{color:#ff6a9c;", ".eyebrow{color:#f7b24a;")
rep("'rgba(212,33,61,'", "'rgba(229,103,30,'", None)
# ── zakładka klasyfikacji: OPEN + Seniorzy (3x3), bez nagród pieniężnych ──
a = s.index('<main class="main" id="home-gc"'); b = s.index('</main>', a) + len('</main>')
s = s[:a] + """<main class="main" id="home-gc" style="padding-top:0" hidden>
    <p class="note gc-lead" id="gc-lead">Ładowanie…</p>
    <section class="panel">
      <div class="ph"><span class="pt">Klasyfikacja generalna OPEN po finale</span><span class="muted" style="font-size:12px">GLS 2026 · 7 edycji + finał</span></div>
      <div class="pb" style="padding-block:0"><p class="note">„Teraz” to oficjalne punkty po 7 edycjach (gls.pawelduraj.dev). „Finał” to punkty z finału w symulacji: średnia oraz zakres P10–P90. Kolumny 1–10 pokazują rozkład miejsca końcowego. „100%” oznacza rozstrzygnięcie pewne matematycznie, niezależnie od wyników finału.</p></div>
      <div class="tw"><table class="gc-table"><thead><tr id="gc-open-head"></tr></thead><tbody id="gc-open-body"></tbody></table></div>
    </section>
    <section class="panel" style="margin-top:20px">
      <div class="ph"><span class="pt">Seniorzy</span><span class="muted" style="font-size:12px">tylko 3x3x3</span></div>
      <div class="pb" style="padding-block:0"><p class="note">Punkty za miejsce w 3x3x3 liczone wśród samych seniorów (najlepszy senior 200 pkt, potem 185, 170…). „100%” = pewne niezależnie od finału (maks. 200 pkt).</p></div>
      <div class="tw"><table class="gc-table"><thead><tr id="gc-cat-head"></tr></thead><tbody id="gc-cat-body"></tbody></table></div>
    </section>
    <section class="panel" style="margin-top:20px">
      <div class="ph"><span class="pt">Skąd biorą się punkty z finału</span><span class="muted" style="font-size:12px">średnio w symulacjach · czołówka OPEN</span></div>
      <div class="tw"><table><thead><tr id="gc-comp-head"></tr></thead><tbody id="gc-comp-body"></tbody></table></div>
    </section>
    <section class="panel" style="margin-top:20px">
      <div class="ph"><span class="pt">Założenia</span></div>
      <div class="pb"><div class="method">
        <div><b>Punktacja</b>Punktacja GLS 2026: za każdą konkurencję punkty wg miejsca końcowego (miejsce w ostatniej rundzie, do której zawodnik wszedł): 200, 185, 170, 160, 150, 140, 130, 120, 110, 100, potem 98, 96… do 81 za 20. miejsce i dalej co 1 pkt (100. miejsce = 1 pkt). 0 pkt tylko wtedy, gdy najlepszy wynik zawodnika w 1. rundzie to DNF (oblany cutoff z ważnym wynikiem liczy się normalnie). Finał liczony jak zwykłe zawody, bez mnożników.</div>
        <div><b>Stan przed finałem</b>Oficjalna klasyfikacja z gls.pawelduraj.dev/series/GLS2026 (1.12.2026, po 7 edycjach). Zawodnicy spoza listy finału zachowują swoje punkty.</div>
        <div><b>Seniorzy</b>Osoby z oficjalnej klasyfikacji Seniorów. Liczy się tylko 3x3x3, miejsce wśród seniorów.</div>
        <div><b>Remisy</b>Przy równej liczbie punktów zawodnicy dzielą miejsce.</div>
        <div><b>Symulacja</b>Te same 10 000 symulacji finału co w widokach konkurencji (""" + str(n_comp) + """ zawodników, wariant 1, z bezpieczniejszą grą po DNF w rundach z awansem). Konkurencje są losowane niezależnie.</div>
      </div></div>
    </section>
  </main>""" + s[b:]
a = s.index('async function loadGC(){'); b = s.index('function smallTable(')
s = s[:a] + r"""async function loadGC(){ if(GC&&document.getElementById('gc-open-body').children.length){return;}
  if(!GC){try{GC=await getData(VARIANT,'gls.json');}catch(e){document.getElementById('gc-lead').textContent='Nie udało się wczytać klasyfikacji.';return;}}
  const O=GC.open,top=O[0],sec=[...O].sort((a,b)=>b.p1-a.p1)[1];
  document.getElementById('gc-lead').innerHTML=`Przed finałem prowadzi <b>${esc(O.find(r=>r.cur_rank===1).name)}</b>. W symulacjach klasyfikację generalną wygrywa <b>${esc(top.name)}</b> (${pctC(top.p1,top.cert1)})`+(sec&&sec.p1>0?`, kolejny jest ${esc(sec.name)} (${pct(sec.p1)})`:'')+`. Do pierwszej dziesiątki wchodzi ${O.filter(r=>r.p10>=0.5).length} zawodników z szansą powyżej 50%.`;
  document.getElementById('gc-open-head').innerHTML='<th>Zawodnik</th><th>Teraz</th><th>Finał</th><th>Wygrana</th><th>Podium</th><th>Top 10</th>'+gridHead();
  const rows=O.filter(r=>r.p10>=0.0005||r.cur_rank<=14).sort((a,b)=>b.tot_mean-a.tot_mean);
  document.getElementById('gc-open-body').innerHTML=rows.map(r=>`<tr><td>${gcWho(r)}</td><td class="mono">${r.cur.toLocaleString('pl')} <span class="muted">(${r.cur_rank}.)</span></td>${finCell(r)}
    <td class="pv">${pctC(r.p1,r.cert1)}</td><td class="pv">${pctC(r.p3,r.cert3)}</td><td class="pv">${pctC(r.p10,r.cert10)}</td>${r.dist.map((p,j)=>heatCell(p,r.dist_cert[j])).join('')}</tr>`).join('');
  const C=GC.components;
  document.getElementById('gc-comp-head').innerHTML='<th>Zawodnik</th>'+EVENTS.map(e=>`<th>${esc(e.name)}</th>`).join('')+'<th>Razem</th>';
  document.getElementById('gc-comp-body').innerHTML=rows.filter(r=>r.at_final).slice(0,15).map(r=>{const c=C[r.name]||{};const t=EVENTS.reduce((a,e)=>a+(c[e.id]||0),0);
    return `<tr><td>${gcWho(r)}</td>${EVENTS.map(e=>`<td class="mono">${c[e.id]!=null?c[e.id].toFixed(0):'<span class="muted">—</span>'}</td>`).join('')}<td class="mono"><b>${t.toFixed(0)}</b></td></tr>`;}).join('');
  smallTable('gc-cat-head','gc-cat-body',GC.cats.seniorzy,'333');
}
""" + s[b:]
rep('// ═══ KLASYFIKACJA CFL ════', '// ═══ KLASYFIKACJA GLS ════')
for bad in ['cfl.json', 'prizes.json', 'Stryk', 'cube-factory', ' zł']:
    if bad in s[s.index('</script>', i):]: print('UWAGA pozostało:', bad, s.count(bad))
open(OUT, 'w', encoding='utf-8').write(s); print(OUT, len(s))
