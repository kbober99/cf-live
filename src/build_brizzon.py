"""Buduje CF Live dla BrizZon Sylwester Open 2026 (Poznań, 31.12.2026–1.01.2027): ten sam src.html, profil bez ligi.
Wynik: ../brizzon/index.html (GitHub Pages: /cf-live/brizzon/). Dane: src/brizzon/*.json z brizzon/prep.py. Każdy build = nowe losowanie demo (SEED=… wymusza)."""
import json, re, os, random, base64
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, 'brizzon'); J = lambda n: json.load(open(os.path.join(G, n + '.json'), encoding='utf-8'))
sch = J('schedule'); NAME = 'BrizZon Sylwester Open 2026'; ID = 'BrizZonSylwesterOpen2026'
R1 = ['sq1-1', 'minx-1', 'clock-1', '333bf-1', '777-1']   # czwartek: wszystkie naraz, grupami; kolejność w WCIF
FIN = sorted((k.replace('-r', '-') for k in sch['start'] if k.endswith('-r2')), key=lambda k: sch['start'][k.replace('-', '-r')])
profile = dict(
    id='brizzon', short='BrizZon', finalId=ID, finalName=NAME, theme='brizzon', lsPrefix='brizzonlive:',
    league=[], cats={}, schedule=R1 + FIN, parallel=R1, dayBreak=len(R1), days=['Czwartek', 'Piątek'], demoStart=2,
    groupTimes=sch['groupTimes'],
    shared=sch['shared'],                                    # 35:00 łącznie na całą R1
    simOrder=['clock', 'sq1', '333bf', 'minx', '777'],       # założenie demo: najdłuższe konkurencje na koniec limitu
    publicUrl='https://kbober99.github.io/cf-live/brizzon/',
    config=dict(competitions=[{'wcaId': ID, 'liveId': '11950', 'name': NAME, 'search': 'BrizZon Sylwester', 'league': False, 'start': '2026-12-31'}],
                schedule=sch['start'], extraMembers={}, duels=[], boardGroups={}, aliases={}, board={'rot': 20, 'ppl': True, 'pSec': 10}))
data = dict(standings={}, roster=J('roster'), rounds=J('rounds'), profile=profile, icons=json.load(open(os.path.join(H, 'icons.json'))),
            groups=J('groups'), cflrec={}, pbavg=J('pbavg'), pbsgl=J('pbsgl'))
dj = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
mj = open(os.path.join(G, 'models.json')).read().replace('</', '<\\/')
out = open(os.path.join(H, 'src.html'), encoding='utf-8').read().replace('/*DATA*/', dj).replace('/*MODELS*/', mj)
seed = int(os.environ.get('SEED') or random.randint(1000, 999999))
out, n = re.subn(r'const DEMO_SEED = \d+;', 'const DEMO_SEED = %d;' % seed, out); assert n == 1
LOGO = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(G, 'logo.webp'), 'rb').read()).decode()
ICON = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(G, 'favicon.png'), 'rb').read()).decode()
for a, b in [('<title>CF Live</title>', '<title>BrizZon Live</title>\n<link rel="icon" type="image/png" href="%s">' % ICON), ('To nie są prawdziwe wyniki CFL FINAL.', 'To nie są prawdziwe wyniki zawodów.'),
             ('modelem z dashboardu symulacji (KDE na czasach z WCA)', 'na podstawie historii zawodników z WCA'),
             ('lub z cube-factory.pl łączy', 'lub ze strony kbober99.github.io łączy'), ('lokalnie lub na cube-factory.pl', 'lokalnie lub na kbober99.github.io'),
             ('CF Live · ekran', 'BrizZon Live · ekran'), ('title="Miejsce w SF = stanowisko"', 'title="Miejsce w R1"'),
             (', league = liczyć klasyfikacje CFL', ''),
             ('<a class="logo" href="#wyniki"><b>CF</b>Live</a>', '<a class="logo" href="#wyniki" title="BrizZon Live"><img src="%s" alt="BrizZon">Live</a>' % LOGO),
             ('<div class="s-logo"><b>CF</b>LIVE</div>', '<div class="s-logo"><img src="%s" alt="BrizZon"></div>' % LOGO)]:
    assert a in out, a
    out = out.replace(a, b)
os.makedirs(os.path.join(H, '..', 'brizzon'), exist_ok=True)
open(os.path.join(H, '..', 'brizzon', 'index.html'), 'w', encoding='utf-8').write(out)
print('DEMO_SEED', seed, len(out))
