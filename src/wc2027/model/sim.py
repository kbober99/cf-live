"""Symulacja MŚ 2027 (WC2027, Uppsala) — Monte Carlo, algorytm CFL Final / Etna Open 2026 (wariant v1).
Zmiany względem Etny: pełna stawka (setki zawodników) liczona sortowaniem zamiast porównań każdy z każdym,
konkurencje liczone równolegle (osobny generator na konkurencję), a szczegóły zapisywane tylko dla pokazywanych
zawodników: czołówka wg oczekiwanego miejsca + każdy z realną szansą na finał + wszyscy Polacy.

Model dla każdej pary zawodnik-konkurencja:
  * KDE (gaussowskie, na log(wyniku)) z udanych ułożeń, ważonych datą,
    szerokość pasma wg reguły Silvermana z efektywną liczebnością ważoną (+ minimalne pasmo),
  * skuteczność = ważony odsetek prób bez DNF (DNS usunięte z bazy),
  * okno danych: od najświeższego roku wstecz, aż liczba udanych ułożeń >= K.
Pojedyncza próba: u ~ U(0,1); u > skuteczność -> DNF, inaczej losowanie z KDE.
Wynik > limit czasu -> DNF; w BLD limit sumaryczny na rundę.
Rundy, formaty, limity i awanse z WCIF. Awans i miejsca liczone wśród Polaków.
"""
import json, math, sys, os, datetime, itertools, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, '..', 'data')

WEIGHTS_OLD = {2025: 0.5, 2024: 0.25}
WEIGHT_ANCIENT = 0.01
K = {**{e: 25 for e in ['333', '222', '444', '555', '333oh', 'clock', 'minx', 'pyram', 'skewb', 'sq1']},
     '666': 12, '777': 12, '333bf': 15, '333fm': 6, '444bf': 5, '555bf': 5, '333mbf': 5}
BW_FACTOR = 0.5        # mnożnik pasma Silvermana (zwężenie KDE o 50%)
MIN_BW = 0.02          # minimalne pasmo w skali log (~2%)
MAX_BW = 0.15          # maksymalne pasmo w skali log (chroni przed odstającymi wynikami)
LINEAR_EVENTS = {'333mbf'}   # MBF: KDE liniowe po punktach (lepszy = większy, log dawał długi ogon w górę)
MIN_BW_LINEAR = 1.0    # minimalne pasmo dla MBF: 1 punkt (BW_FACTOR stosowany także do MBF)
INF = np.inf
CLASSIFY_ALL = True     # CFL: miejsca i awanse liczone wśród wszystkich zawodników
_BP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'behavior.json')
BEHAVIOR = {k: v for k, v in json.load(open(_BP)).items() if not k.startswith('_')} if os.path.exists(_BP) else {}
SAFE_MARGIN = 0.05      # tryb bezpieczny, gdy typowy wynik jest o >=5% lepszy od szacowanego progu awansu
EVENTS = ['333', '222', '444', '555', '666', '777', '333bf', '333fm', '333oh', 'clock',
          'minx', 'pyram', 'skewb', 'sq1', '444bf', '555bf', '333mbf']
NATTEMPTS = {'D': 10, 'a': 5, 'm': 3, '1': 1, '2': 2, '3': 3, '5': 5}


def weight(date):
    y, m = int(date[:4]), int(date[5:7])
    if y >= 2026:
        return m ** (1 / 3)          # pierwiastek 3. stopnia z miesiąca
    return WEIGHTS_OLD.get(y, WEIGHT_ANCIENT)


def mbf_points(v):
    """Punkty z zakodowanego wyniku Multi-BLD (format 0DDTTTTTMM)."""
    if v >= 1_000_000_000:          # stary format 1SSAATTTTT
        s = v // 10_000_000 % 100
        a = v // 100_000 % 100
        return (99 - s) - (a - (99 - s))  # rzadkie, wagi ~0.01
    return 99 - v // 10_000_000


def value(e, v):
    return mbf_points(v) if e == '333mbf' else v


def build_model(person, event, dates):
    """Zwraca dict z próbkami (log), wagami, pasmem, skutecznością i opisem okna."""
    recs = []   # (year, date, success, value)
    for comp, evs in person['results'].items():
        for rnd in evs.get(event, []):
            d = dates[comp]
            for s in rnd['solves']:
                if s == 0 or s == -2:          # brak próby / DNS -> poza bazą
                    continue
                if s == -1:
                    recs.append((int(d[:4]), d, False, None))
                else:
                    val = value(event, s)
                    if event == '333mbf' and val <= 0:
                        recs.append((int(d[:4]), d, False, None))
                    else:
                        recs.append((int(d[:4]), d, True, val))
    years = sorted({r[0] for r in recs}, reverse=True)
    used, nsucc = [], 0
    for y in years:
        used.append(y)
        nsucc += sum(1 for r in recs if r[0] == y and r[2])
        if nsucc >= K[event]:
            break
    sel = [r for r in recs if r[0] in used]
    w_s = np.array([weight(r[1]) for r in sel if r[2]])
    x_s = np.array([r[3] for r in sel if r[2]], dtype=float)
    w_f = sum(weight(r[1]) for r in sel if not r[2])
    succ = w_s.sum() / (w_s.sum() + w_f) if len(sel) else 0.0
    if len(x_s) == 0:
        return dict(n=0, succ=0.0, succ_raw=0.0, years=used, nsucc=0, nfail=len(sel), natt=len(sel), se=0.0)
    linear = event in LINEAR_EVENTS
    y = x_s.copy() if linear else np.log(x_s)
    w = w_s / w_s.sum()
    mu = (w * y).sum()
    sd = math.sqrt(max((w * (y - mu) ** 2).sum(), 0))
    order = np.argsort(y)
    cw = np.cumsum(w[order])
    q = lambda p: y[order][min(np.searchsorted(cw, p), len(y) - 1)]
    iqr = q(0.75) - q(0.25)
    neff = 1 / (w ** 2).sum()
    spread = min(sd, iqr / 1.34) if iqr > 0 else sd
    bw = BW_FACTOR * 0.9 * spread * neff ** (-0.2)
    if linear:
        bw = max(bw, MIN_BW_LINEAR)
    else:
        bw = min(max(bw, MIN_BW), MAX_BW)
    med = q(0.5)
    return dict(n=len(x_s), y=y, w=w, bw=bw, succ=succ, succ_raw=succ, years=used, nsucc=len(x_s),
                nfail=sum(1 for r in sel if not r[2]), natt=len(sel), neff=neff,
                sd=sd, se=sd / math.sqrt(neff),          # błąd standardowy średniej (wariant 3)
                median=float(med if linear else np.exp(med)))


def sample(model, event, shape, rng, shift=None):
    """Losuje wyniki (bez DNF) z KDE; zwraca wartości w jednostkach WCA.
    shift: (N,) przesunięcie formy na symulowane zawody (wariant 3), w skali KDE."""
    idx = rng.choice(len(model['y']), size=shape, p=model['w'])
    v = model['y'][idx] + rng.normal(0, model['bw'], size=shape)
    if shift is not None:
        v = v + shift[:, None]
    if event not in LINEAR_EVENTS:
        v = np.exp(v)
    if event in ('333fm', '333mbf'):
        v = np.maximum(np.round(v), 1)
    else:
        v = np.round(v)       # centysekundy
    return v


def simulate_attempts(model, event, n_att, tl, cumulative, N, rng, shift=None, seq=None):
    """Macierz (N, n_att) wyników; DNF = inf. Dla MBF wartości = -punkty (mniej = lepiej).
    seq (CFL, rundy Ao5): zachowanie zależne od stanu rundy — {'safe': (N,) bool, 'alpha', 'beta', 'gamma'}.
    Po 1. DNF (gdy safe): DNF rate × alpha, czas × (1 + beta); po 2+ DNF: DNF rate × gamma.
    Zużycie generatora liczb losowych jest takie samo jak bez seq."""
    if model['n'] == 0:
        return np.full((N, n_att), INF)
    t = sample(model, event, (N, n_att), rng, shift)
    u = rng.random((N, n_att))
    if seq is not None and not cumulative and event not in ('333fm', '333mbf'):
        p = 1.0 - model['succ']
        dnf = np.zeros((N, n_att), bool)
        d = np.zeros(N, int)
        for k in range(n_att):
            safe = seq['safe'] & (d == 1)
            pk = np.where(safe, p * seq['alpha'], np.where(d >= 2, min(1.0, p * seq['gamma']), p))
            t[:, k] = np.where(safe, np.round(t[:, k] * (1 + seq['beta'])), t[:, k])
            dk = u[:, k] > 1.0 - pk
            if tl is not None:
                dk |= t[:, k] > tl
            dnf[:, k] = dk
            d += dk
        return np.where(dnf, INF, t)
    dnf = u > model['succ']
    if event == '333mbf':
        res = np.where(dnf, INF, -t)
        return res
    if tl is not None:
        if cumulative:
            # czas zużyty także przez próby DNF; po przekroczeniu limitu kolejne próby = DNF
            spent = np.cumsum(t, axis=1)
            over = spent > tl
            dnf |= over
        else:
            dnf |= t > tl
    return np.where(dnf, INF, t)


def kth_of_others(prim, part, k):
    """Próg „z wyłączeniem siebie”: dla każdego zawodnika k-ty najlepszy wynik pozostałych uczestników rundy.
    prim: (C, N) wynik rundy (mniej = lepiej), part: (C, N) kto startował, k: int lub (N,).
    Zawodnik osiąga cel, jeśli jego wynik <= próg (remis = sukces)."""
    C, N = prim.shape
    vals = np.where(part, prim, INF)
    srt = np.sort(vals, axis=0)
    kk = np.clip(np.broadcast_to(np.asarray(k, int), (N,)), 1, C)
    cols = np.arange(N)
    a = srt[kk - 1, cols]                                         # k-ty najlepszy wśród wszystkich
    b = np.where(kk < C, srt[np.minimum(kk, C - 1), cols], INF)   # (k+1)-ty
    return np.where(part & (vals <= a[None, :]), b[None, :], a[None, :])


def q_stats(e, x):
    """Mediana i P5–P95 w jednostkach wyświetlania; None = wystarczy dowolny ważny wynik."""
    q = np.quantile(x, [0.05, 0.5, 0.95], method='lower')
    return dict(p5=to_display(e, q[0]), med=to_display(e, q[1]), p95=to_display(e, q[2]),
                any_share=round(float(np.isinf(x).mean()), 4))


def round_result(att, fmt):
    """(primary, secondary) dla rundy; mniej = lepiej; DNF = inf."""
    best = att.min(axis=1)
    if fmt == 'D':
        # Dual rounds (Etna Open 2026): dwie rundy Ao5 bez eliminacji, liczy się lepsza średnia; remis = lepszy single z obu
        a1, _ = round_result(att[:, :5], 'a'); a2, _ = round_result(att[:, 5:], 'a')
        return np.minimum(a1, a2), best
    if fmt == 'a':
        s = np.sort(att, axis=1)
        mid = s[:, 1:4]
        avg = np.where(np.isinf(mid).any(axis=1), INF, np.round(mid.mean(axis=1)))
        return avg, best
    if fmt == 'm':
        avg = np.where(np.isinf(att).any(axis=1), INF, np.round(att.mean(axis=1) * 100) / 100)
        return avg, best
    return best, np.zeros_like(best)      # best-of: remis bezwzględny


def ranks(prim, sec, active):
    """Miejsca (1 = najlepszy) z remisami; prim/sec: (C, N), active: (C, N) bool."""
    C, N = prim.shape
    p = np.where(active, prim, INF)
    s = np.where(active, sec, INF)
    out = np.empty((C, N), int)
    for n in range(N):
        o = np.lexsort((s[:, n], p[:, n]))
        pp, ss = p[o, n], s[o, n]
        new = np.r_[True, (pp[1:] != pp[:-1]) | (ss[1:] != ss[:-1])]
        out[o, n] = np.maximum.accumulate(np.where(new, np.arange(1, C + 1), 0))
    return out


ROUND_LABEL = {1: 'R1', 2: 'R2', 3: 'R3'}


def to_display(e, v):
    """Wartość wyniku do wyświetlenia: sekundy / ruchy / punkty; DNF -> None."""
    if not np.isfinite(v):
        return None
    if e == '333mbf':
        return float(-v)
    if e == '333fm':
        return round(float(v), 2)
    return round(float(v) / 100, 2)


def kde_curve(model, event, rng, n=20000, bins=50):
    """Histogram gęstości pojedynczego udanego ułożenia (do profilu zawodnika)."""
    if model['n'] == 0:
        return None
    v = sample(model, event, (n,), rng)
    if event != '333mbf' and event != '333fm':
        v = v / 100
    lo, hi = np.quantile(v, [0.005, 0.995])
    if hi <= lo:
        hi = lo + 1
    h, edges = np.histogram(v, bins=bins, range=(lo, hi))
    return dict(x=[round(float((edges[i] + edges[i + 1]) / 2), 3) for i in range(bins)],
                y=[round(float(c / n / (edges[1] - edges[0])), 5) for c in h],
                q=[round(float(x), 2) for x in np.quantile(v, [0.1, 0.5, 0.9])])


AVG_FORMATS = ('a', 'm', 'D')     # rekord życiowy średniej: Ao5 / Mo3 ...
AVG_EXTRA = {('333bf', '5')}   # ... oraz 3BLD w formacie Bo5, gdzie WCA liczy średnią Ao5


def has_average(event, fmt):
    return fmt in AVG_FORMATS or (event, fmt) in AVG_EXTRA


def personal_bests(person, event):
    """(PB single, PB średnia) w jednostkach symulacji (cs / ruchy / -punkty); None, jeśli brak."""
    rk = person.get('rank') or {}
    single = next((x['best'] for x in rk.get('singles', []) if x['eventId'] == event), None)
    avg = next((x['best'] for x in rk.get('averages', []) if x['eventId'] == event), None)
    if event == '333mbf':
        return (-mbf_points(single) if single else None), None
    if event == '333fm' and avg is not None:
        avg = avg / 100                    # WCA zapisuje średnią FMC ×100
    return single, avg


TOP_SHOWN = 60        # ilu najlepszych (oczekiwane miejsce) trafia do szczegółów każdej konkurencji
MIN_FINAL = 0.005     # ... oraz każdy z co najmniej taką szansą na finał
HOME = 'PL'           # ... i wszyscy z tego kraju
N_SAMPLE = 40       # liczba losowych symulacji zapisywanych w pełnych szczegółach


def wca_int(e, v, is_avg):
    """Wynik w formacie WCA (int): czasy w cs, FMC w ruchach (średnia ×100), MBF w punktach; DNF = -1."""
    if not np.isfinite(v):
        return -1
    if e == '333mbf':
        return int(round(-v))
    if e == '333fm':
        return int(round(v * 100)) if is_avg else int(round(v))
    return int(round(v))


VARIANTS = {
    'orig': 'Model podstawowy',
    'v1': 'Wariant 1: skuteczność ściągnięta do średniej',
    'v3': 'Wariant 3: niepewność formy',
}
SHRINK_ALPHA = 10      # wariant 1: liczba „wirtualnych” prób o skuteczności równej średniej stawki


def EST(person, model):
    """Oznaczenie wyników szacowanych: 'new' = debiutant bez WCA ID, 'nores' = brak udanych ułożeń w konkurencji."""
    if not person.get('competitionIds'):
        return 'new'
    if model['n'] == 0:
        return 'nores'
    return None


def run_event(roster_path, rounds_path, event_id, N=10000, seed=2026, outdir=None, variant='orig'):
    rng = np.random.default_rng([seed, zlib.crc32(event_id.encode())])
    # próbka symulacji do podglądu: osobny generator, więc nie zmienia wyników samej symulacji
    SAMPLE = np.sort(np.random.default_rng(seed + 7).choice(N, size=min(N_SAMPLE, N), replace=False))
    sims_out = {}
    roster = json.load(open(roster_path, encoding='utf-8'))
    rounds_cfg = json.load(open(rounds_path, encoding='utf-8'))
    dates = json.load(open(os.path.join(DATA, 'comp_dates.json')))
    version = json.load(open(os.path.join(DATA, 'version.json')))
    hist = json.load(open(os.path.join(DATA, 'mp_history.json'), encoding='utf-8'))
    HP = hist['persons']
    persons = {r['id']: json.load(open(os.path.join(DATA, 'persons', r['id'] + '.json'), encoding='utf-8'))
               for r in roster if event_id in r['events']}
    for p in persons.values():
        p['name'] = p['name'].split(' (')[0]      # bez zapisu w alfabecie lokalnym (nazwiska na wykresach)
    summary = dict(events={})
    per_event = {}
    golds, n_entered = {}, {}           # złote medale na symulację, sumowane po konkurencjach (pkt 8)
    medals_tot = {}                     # łączna liczba medali na symulację
    players = {}                        # podsumowanie dla stron zawodników
    for ev in [x for x in rounds_cfg if x['id'] == event_id]:
        e = ev['id']
        comp = [r for r in roster if e in r['events']]
        if not comp:
            continue
        ids = [r['id'] for r in comp]
        polish = np.ones(len(comp), bool) if CLASSIFY_ALL else np.array([r['country'] == 'Poland' for r in comp])
        models = [build_model(persons[i], e, dates) for i in ids]
        C = len(ids)
        p0 = float(np.mean([m['succ_raw'] for m in models if m['natt'] > 0]))
        if variant == 'v1':
            # ściągnięcie skuteczności do średniej stawki: (udane + α·p0) / (próby + α)
            for m in models:
                m['succ'] = (m['succ_raw'] * m['natt'] + SHRINK_ALPHA * p0) / (m['natt'] + SHRINK_ALPHA)
        shifts = [None] * C
        if variant == 'v3':
            # forma na zawody: jedno przesunięcie na zawodnika i symulację, sd = błąd standardowy średniej
            shifts = [rng.normal(0, m['se'], N) if m['n'] > 0 and m['se'] > 0 else None for m in models]
        active = np.ones((C, N), bool)
        last_rank = np.zeros((C, N), int)      # miejsce w ostatniej rozegranej rundzie (wśród Polaków)
        reached = []                           # reached[r] = (C, N) bool: startował w rundzie r
        times, time_labels = {}, {}
        nrounds = len(ev['rounds'])
        round_snaps = []                       # podgląd wybranych symulacji, runda po rundzie

        def snapshot(e, fmt, att, prim, sec, rk, act, polish, nxt, skipm=None):
            # kopie tylko wybranych symulacji; wiersze powstają po symulacji, gdy wiadomo, kogo pokazujemy
            return dict(fmt=fmt, att=att[:, SAMPLE].copy(), prim=prim[:, SAMPLE], sec=sec[:, SAMPLE], rk=rk[:, SAMPLE],
                        act=act[:, SAMPLE], nxt=None if nxt is None else nxt[:, SAMPLE],
                        skipm=None if skipm is None else skipm[:, SAMPLE].copy())

        def snap_rows(S):
            fmt, att, prim, sec, rk, act, nxt, skipm = (S[k] for k in ('fmt', 'att', 'prim', 'sec', 'rk', 'act', 'nxt', 'skipm'))
            out = []
            for s_i in range(len(SAMPLE)):
                cs = np.where(act[:, s_i] & shown)[0]
                cs = cs[np.lexsort((sec[cs, s_i], prim[cs, s_i]))]
                out.append(dict(
                    c=[pos_shown[c] for c in cs],
                    a=[[0 if (skipm is not None and skipm[c, s_i, j]) else wca_int(e, v, False)
                        for j, v in enumerate(att[c, s_i])] for c in cs],
                    r=[wca_int(e, prim[c, s_i], fmt in AVG_FORMATS) for c in cs],
                    k=[int(rk[c, s_i]) if polish[c] else None for c in cs],
                    q=[int(bool(nxt[c, s_i])) for c in cs] if nxt is not None else None))
            return out
        thr = {}                               # progi z wyłączeniem siebie: klucz -> (C, N)
        thr_labels = {}
        own = None                             # wynik zawodnika w 1. rundzie (wszystkie symulacje)
        prims, thr_round = [], {}              # wyniki rund (C, N) i runda, z której pochodzi próg
        best_single = np.full((C, N), INF)     # najlepsze pojedyncze na MP (pkt 2)
        best_avg = np.full((C, N), INF)        # najlepsza średnia na MP (Ao5/Mo3)
        any_dnf = np.zeros((C, N), bool)       # co najmniej jedna próba DNF w zawodach
        raw_rounds = []                        # CFL: surowe wyniki rund do punktacji ligowej
        for ri, rnd in enumerate(ev['rounds']):
            fmt = rnd['format']
            n_att = NATTEMPTS[fmt]
            tl = rnd.get('timeLimit')
            cumulative = rnd.get('cumulative', False)
            if e in ('333fm', '333mbf'):
                tl = None
            seqs = [None] * C
            bp = BEHAVIOR.get(e)
            if bp and fmt == 'a':
                # tryb bezpieczny tylko w rundach z awansem i u zawodników wyraźnie lepszych od progu:
                # typowy wynik (mediana pojedynczego) ×(1+beta) lepszy o SAFE_MARGIN od szacowanego progu awansu
                safe_ok = np.zeros((C, N), bool)
                if ri < nrounds - 1 and bp['alpha'] < 1.0:
                    typ = np.array([m['median'] if m['n'] > 0 else INF for m in models])
                    adv = rnd['advancementCondition']
                    n_act = active.sum(axis=0)
                    Xr = np.full(N, adv['level']) if adv['type'] != 'percent' else np.floor(n_act * adv['level'] / 100)
                    Xr = np.maximum(np.minimum(Xr, np.floor(n_act * 0.75)), 1).astype(int)
                    thr_est = kth_of_others(np.broadcast_to(typ[:, None], (C, N)), active, Xr)
                    safe_ok = active & (typ[:, None] * (1 + bp['beta']) < (1 - SAFE_MARGIN) * thr_est)
                seqs = [dict(safe=safe_ok[c], alpha=bp['alpha'], beta=bp['beta'], gamma=bp['gamma']) for c in range(C)]
            att = np.empty((C, N, n_att), np.float32)      # float32: dokładne dla centysekund, połowa pamięci
            for c, m in enumerate(models):
                att[c] = simulate_attempts(m, e, n_att, tl, cumulative, N, rng, shifts[c], seqs[c])
            skipm = np.zeros(att.shape, bool)          # próby niewykonane (brak cutoffu)
            cut = rnd.get('cutoff')
            if cut:
                n_c = cut['numberOfAttempts']
                if fmt == 'D':      # cutoff osobno w każdej z dwóch rund
                    skipm = np.zeros(att.shape, bool)
                    for h in (0, 5):
                        made = (att[:, :, h:h + n_c] < cut['attemptResult']).any(axis=2)
                        skipm |= (~made)[:, :, None] & ((np.arange(n_att) >= h + n_c) & (np.arange(n_att) < h + 5))[None, None, :]
                else:
                    made = (att[:, :, :n_c] < cut['attemptResult']).any(axis=2)          # (C, N)
                    skipm = (~made)[:, :, None] & (np.arange(n_att) >= n_c)[None, None, :]
                att = np.where(skipm, INF, att)          # średnia = DNF, ranking wg best z pierwszych prób
            prim = np.empty((C, N)); sec = np.empty((C, N))
            for c in range(C):
                prim[c], sec[c] = round_result(att[c].astype(float), fmt)
            pl_active = active & polish[:, None]
            reached.append(pl_active.copy())
            best_single = np.where(pl_active, np.minimum(best_single, att.min(axis=2)), best_single)
            any_dnf |= pl_active & (np.isinf(att) & ~skipm).any(axis=2)
            if fmt in AVG_FORMATS:
                best_avg = np.where(pl_active, np.minimum(best_avg, prim), best_avg)
            elif (e, fmt) in AVG_EXTRA:
                ao5 = np.stack([round_result(att[c].astype(float), 'a')[0] for c in range(C)])
                best_avg = np.where(pl_active, np.minimum(best_avg, ao5), best_avg)
            rk_pl = ranks(prim, sec, pl_active)
            raw_rounds.append(dict(active=pl_active.copy(), rank=rk_pl.astype(np.int16),
                                   succ=pl_active & np.isfinite(att).any(axis=2)))
            last_rank = np.where(pl_active, rk_pl, last_rank)
            pl_prim = np.sort(np.where(pl_active, prim, INF), axis=0)   # (C, N) posortowane wyniki Polaków
            prims.append(prim.copy())
            if ri == 0:
                own = prim.copy()
            if ri == nrounds - 1:
                thr_round['win'] = thr_round['medal'] = ri
                # złoto i medal z ostatniej rundy (próg liczony także, gdy zawodnik do niej nie wszedł)
                thr['win'] = kth_of_others(prim, pl_active, 1); thr_labels['win'] = 'Złoto'
                thr['medal'] = kth_of_others(prim, pl_active, 3); thr_labels['medal'] = 'Medal'
            if ri == nrounds - 1:
                valid = pl_active & np.isfinite(prim)
                place = np.where(valid, rk_pl, 0)
                round_snaps.append(snapshot(e, fmt, att, prim, sec, rk_pl, active, polish, None, skipm))
                for k, lab in ((1, '1. miejsce'), (3, '3. miejsce')):
                    key = f'F-{k}'
                    times[key] = [to_display(e, v) for v in pl_prim[k - 1]]
                    time_labels[key] = ('Finał — ' if nrounds > 1 else '') + lab
                break
            adv = rnd['advancementCondition']
            n_pl = pl_active.sum(axis=0)
            if adv['type'] == 'percent':
                X = np.floor(n_pl * adv['level'] / 100)
            else:
                X = np.full(N, adv['level'])
            X = np.minimum(X, np.floor(n_pl * 0.75)).astype(int)     # reg. 9p1
            # awans z tej rundy: X-ty najlepszy wynik pozostałych uczestników rundy
            akey = 'final' if ri == nrounds - 2 else f'r{ri + 2}'
            thr[akey] = kth_of_others(prim, pl_active, X)
            thr_round[akey] = ri
            thr_labels[akey] = 'Awans do finału' if ri == nrounds - 2 else ('Awans do półfinału' if ri == nrounds - 3 else f'Awans do rundy {ri + 2}')
            key = f'{ROUND_LABEL[ri + 1]}-awans'
            cut = pl_prim[np.clip(X - 1, 0, C - 1), np.arange(N)]
            times[key] = [to_display(e, v) for v in cut]
            lvl = f"{adv['level']}%" if adv['type'] == 'percent' else f"top {adv['level']}"
            time_labels[key] = f"{'Półfinał' if (nrounds >= 3 and ri == nrounds - 2) else ROUND_LABEL[ri + 1]} — ostatni awans ({lvl})"
            valid = np.isfinite(np.where(active, prim, INF))
            prev_active = active
            active = pl_active & valid & (rk_pl <= X[None, :])
            round_snaps.append(snapshot(e, fmt, att, prim, sec, rk_pl, prev_active, polish, active, skipm))
        if outdir and os.environ.get('CFL_RAW'):
            os.makedirs(os.path.join(outdir, 'raw'), exist_ok=True)
            np.savez_compressed(os.path.join(outdir, 'raw', f'{e}.npz'), ids=np.array(ids),
                                active=np.stack([r['active'] for r in raw_rounds]),
                                rank=np.stack([r['rank'] for r in raw_rounds]),
                                succ=np.stack([r['succ'] for r in raw_rounds]),
                                best=np.where(np.isfinite(best_single), best_single, -1).astype(np.int32))
        # ── miejsce końcowe w konkurencji (wśród Polaków) ──
        reach_idx = np.sum(reached, axis=0) - 1                  # (C, N): ostatnia rozegrana runda
        score_all = reach_idx * 100000 - last_rank                 # wyżej = lepiej
        overall = ranks(-score_all.astype(float), np.zeros((C, N)), np.ones((C, N), bool))
        exp_all = overall.mean(axis=1)
        p_fin = reached[-1].mean(axis=1) if nrounds > 1 else ((place >= 1) & (place <= 3)).mean(axis=1)
        home = np.array([persons[i].get('country') == HOME for i in ids])
        shown = home | (p_fin >= MIN_FINAL) | (exp_all <= np.sort(exp_all)[min(TOP_SHOWN, C) - 1])
        pos_shown = {int(c): k for k, c in enumerate(np.where(shown)[0])}
        for i in ids:
            n_entered[i] = 1
        adv_keys = [k for k in thr if k not in ('win', 'medal')]

        def success(c, f, add=0.0):
            """Szanse (awans do finału, medal, złoto) przy wynikach zawodnika przekształconych: v·f + add."""
            path = np.ones(N, bool)
            for k in adv_keys:
                v = prims[thr_round[k]][c] * f + add
                path &= np.isfinite(v) & (v <= thr[k][c])
            v = prims[-1][c] * f + add
            ok = path & np.isfinite(v)
            return dict(final=float(path.mean()) if nrounds > 1 else None,
                        medal=float((ok & (v <= thr['medal'][c])).mean()),
                        win=float((ok & (v <= thr['win'][c])).mean()))

        def sensitivity(c):
            if e == '333mbf':      # MBF: wynik = −punkty, punkty są całkowite → ±1 punkt zamiast ±1%
                return dict(base=success(c, 1.0), better=success(c, 1.0, -1.0), worse=success(c, 1.0, 1.0))
            return dict(base=success(c, 1.0), better=success(c, 0.99), worse=success(c, 1.01))
        # ── szanse ─────────────────────────────────────────
        chances = []
        topk = []                         # CFL: bez szans na TOP5
        has_avg = any(has_average(e, r['format']) for r in ev['rounds'])
        for c, i in enumerate(ids):
            if not shown[c]:
                continue
            pl = place[c]
            row = {'Name': persons[i]['name'], 'id': i,
                   '1 msc': float((pl == 1).mean()), '2 msc': float((pl == 2).mean()),
                   '3 msc': float((pl == 3).mean()),
                   'Medal': float(((pl >= 1) & (pl <= 3)).mean())}
            lr = last_rank[c]
            for k in topk:
                row[f'TOP{k}'] = float(((lr >= 1) & (lr <= k)).mean())
            for r in range(nrounds - 1, 0, -1):      # kolejność kolumn: Finał, Półfinał
                lab = 'Finał' if r == nrounds - 1 else ('Półfinał' if r == nrounds - 2 else f'Runda {r + 1}')
                row[lab] = float(reached[r][c].mean())
            row['country'] = persons[i].get('country')
            row['est'] = EST(persons[i], models[c])
            row['median_place'] = float(np.median(lr))
            # progi potrzebne do celu (mediana i P5–P95) oraz typowy wynik samego zawodnika
            row['thr'] = [dict(key=k, label=thr_labels[k], **q_stats(e, thr[k][c])) for k in thr]
            row['own'] = q_stats(e, own[c])
            # pkt 9: wrażliwość — szanse przy formie o 1% lepszej / gorszej (progi z wyłączeniem siebie)
            row['sens'] = sensitivity(c)
            row['exp_place'] = float(overall[c].mean())
            # pkt 7: historia MP w tej konkurencji
            hv = HP.get(i, {}).get(e)
            row['hist'] = dict(g=hv['g'], s=hv['s'], b=hv['b'], medals=hv['medals']) if hv else None
            row['best_place'] = int(lr.min())
            # pkt 5: ryzyko wpadki
            row['risk'] = dict(
                no_final=float(1 - reached[-1][c].mean()) if nrounds > 1 else None,
                final_dnf=float((reached[-1][c] & (pl == 0)).mean()),
                off_podium=float(1 - row['Medal']),
                off_top5=float((overall[c] > 5).mean()),
                any_dnf=float(any_dnf[c].mean()),
                p95_place=int(np.ceil(np.quantile(overall[c], 0.95))))
            # pkt 2: szansa na rekord życiowy (ściśle lepszy wynik niż obecny PB)
            pbs, pba = personal_bests(persons[i], e)
            row['pb'] = dict(
                single=to_display(e, pbs) if pbs is not None else None,
                p_single=float((best_single[c] < pbs).mean()) if pbs is not None else None,
                avg=(to_display(e, pba) if e != '333fm' else round(pba, 2)) if pba is not None and has_avg else None,
                p_avg=float((best_avg[c] < pba).mean()) if pba is not None and has_avg else None)
            golds[i] = golds.get(i, np.zeros(N, int)) + (pl == 1)
            medals_tot[i] = medals_tot.get(i, np.zeros(N, int)) + ((pl >= 1) & (pl <= 3))
            chances.append(row)
        chances.sort(key=lambda r: (-r['1 msc'], -r['Medal'], r['median_place']))
        # pkt 6: psych sheet (rekord życiowy) kontra model (oczekiwane miejsce)
        use_avg = any(r['format'] in AVG_FORMATS for r in ev['rounds'])
        def pb_key(r):
            rk = persons[r['id']].get('rank') or {}
            a = next((x['best'] for x in rk.get('averages', []) if x['eventId'] == e), None) if use_avg else None
            s_ = next((x['best'] for x in rk.get('singles', []) if x['eventId'] == e), None)
            if e == '333mbf':
                return (0, s_ if s_ else 10**12, 0)        # niższa zakodowana wartość = lepszy wynik
            return (0 if a else 1, a if a else (s_ or 10**12), s_ or 10**12)
        seed_of = {r['id']: k + 1 for k, r in enumerate(sorted([dict(id=i) for i in ids], key=pb_key))}
        for r in chances:
            r['seed'] = seed_of[r['id']]
            r['seed_by'] = 'średnia' if use_avg and pb_key(r)[0] == 0 else 'pojedyncze'
        mr = {ids[c]: k + 1 for k, c in enumerate(np.argsort(exp_all, kind='stable'))}
        for r in chances:
            r['model_rank'] = mr[r['id']]
        # pkt 7: debiutanci na podium, nowy mistrz, obrona tytułu
        pid = {i: c for c, i in enumerate(ids)}
        no_medal = np.array([not (r['hist'] and (r['hist']['g'] + r['hist']['s'] + r['hist']['b'])) for r in chances])
        no_gold = np.array([not (r['hist'] and r['hist']['g']) for r in chances])
        pl_idx = [pid[r['id']] for r in chances]
        medal_mat = (place[pl_idx] >= 1) & (place[pl_idx] <= 3)                  # (P, N)
        win_mat = place[pl_idx] == 1
        debut = (medal_mat & no_medal[:, None]).sum(axis=0)
        ch = hist['champions_2025'].get(e) or {}
        champ_row = next((r for r in chances if r['id'] == ch.get('id')), None)
        history = dict(
            debut_exp=round(float(debut.mean()), 3), debut_any=float((debut > 0).mean()),
            debut_all=float((debut >= 3).mean()),
            new_champion=float((win_mat & no_gold[:, None]).any(axis=0).mean()),
            champion=dict(name=ch.get('name'), id=ch.get('id'), starts=champ_row is not None,
                          p_defend=champ_row['1 msc'] if champ_row else None,
                          p_medal=champ_row['Medal'] if champ_row else None),
            prior_medalists=int((~no_medal).sum()), prior_champions=int((~no_gold).sum()))
        # pkt 4: efektywna liczba kandydatów do złota = exp(entropia rozkładu zwycięzców)
        wp = np.array([r['1 msc'] for r in chances])
        wp = wp[wp > 0] / wp.sum() if wp.sum() > 0 else wp
        eff = float(np.exp(-(wp * np.log(wp)).sum())) if len(wp) else 0.0

        def eff_of(key):
            # ta sama miara dla k miejsc: rozkład szans znormalizowany do 1; k pewnych kandydatów daje k
            v = np.array([r[key] for r in chances if r.get(key)])
            if not len(v) or v.sum() <= 0:
                return None
            v = v / v.sum()
            return round(float(np.exp(-(v * np.log(v)).sum())), 3)
        eff_medal = eff_of('Medal')
        eff_final = eff_of('Finał') if nrounds > 1 else None
        final_slots = None
        if nrounds > 1:
            adv = ev['rounds'][-2]['advancementCondition']
            final_slots = adv['level'] if adv['type'] == 'ranking' else None
        # pkt 7: pojedynki — P(A zajmuje wyższe miejsce niż B); kolejność = kolejność w `chances`
        idx_of = {i: c for c, i in enumerate(ids)}
        order = [idx_of[r['id']] for r in chances]
        score = score_all[order]
        P = len(order)
        ahead = np.zeros((P, P), int)
        for a in range(P):
            ahead[a] = np.round((score[a][None, :] > score).mean(axis=1) * 10000)
        h2h = dict(ids=[r['id'] for r in chances], ahead=ahead.tolist())
        # ── typowanie: podium i skład finału ─────────────────
        cidx = [idx_of[r['id']] for r in chances]                 # indeksy w kolejności `chances`
        name_of = {r['id']: r['Name'] for r in chances}
        # podium: przypisanie 3 zawodników do miejsc 1–3 maksymalizujące sumę szans na dokładne miejsce
        # (pełne przeszukanie wśród 15 najlepszych po szansie na medal — równoważne algorytmowi węgierskiemu)
        cand = sorted(chances, key=lambda r: -r['Medal'])[:15]
        best_sum, best = -1, None
        for perm in itertools.permutations(cand, 3):
            sm = perm[0]['1 msc'] + perm[1]['2 msc'] + perm[2]['3 msc']
            if sm > best_sum:
                best_sum, best = sm, perm
        pick = []
        if best:
            pc = [idx_of[r['id']] for r in best]
            exact = np.ones(N, bool); same = np.ones(N, bool)
            for k, c in enumerate(pc):
                exact &= place[c] == k + 1
                same &= (place[c] >= 1) & (place[c] <= 3)
            pick = [dict(id=r['id'], Name=r['Name'], place=k + 1, p=r[f'{k + 1} msc'], medal=r['Medal'])
                    for k, r in enumerate(best)]
            podium_pick = dict(pick=pick, exp_hits=round(best_sum, 4),
                               p_exact=float(exact.mean()), p_same=float(same.mean()), mode=None)
        else:
            podium_pick = None
        # finał: F zawodników z największą szansą na awans maksymalizuje oczekiwaną liczbę trafień
        final_pick = None
        if nrounds > 1 and final_slots:
            fin = sorted(chances, key=lambda r: -r['Finał'])[:final_slots]
            fc = [idx_of[r['id']] for r in fin]
            in_final = reached[-1]                                   # (C, N)
            hits = in_final[fc].sum(axis=0)
            others = np.ones(C, bool); others[fc] = False
            exact_set = (hits == len(fc)) & ~(in_final[others].any(axis=0))
            final_pick = dict(
                slots=final_slots,
                pick=[dict(id=r['id'], Name=r['Name'], p=r['Finał']) for r in fin],
                exp_hits=round(float(hits.mean()), 3),
                hits_dist=[round(float(x), 5) for x in np.bincount(hits, minlength=len(fc) + 1) / N],
                p_exact=float(exact_set.mean()),
                next=[dict(id=r['id'], Name=r['Name'], p=r['Finał'])
                      for r in sorted(chances, key=lambda r: -r['Finał'])[final_slots:final_slots + 3]])
        picks = dict(podium=podium_pick, final=final_pick)
        
        # ── dane do stron zawodników ─────────────────────────
        for a, r in enumerate(chances):
            col = [ahead[j][a] if j != a else -1 for j in range(P)]
            j = int(np.argmax(col)) if P > 1 else None
            players.setdefault(r['id'], dict(Name=r['Name'], id=r['id'], events=[]))['events'].append(dict(
                ev=e, n=C, rounds=nrounds, est=r['est'], win=r['1 msc'], p2=r['2 msc'], p3=r['3 msc'], medal=r['Medal'],
                final=r.get('Finał'), median_place=r['median_place'], best_place=r['best_place'],
                rank=a + 1, risk=r['risk'], pb=r['pb'], thr=r['thr'], own=r['own'],
                sens=r['sens'], seed=r['seed'], model_rank=r['model_rank'], hist=r['hist'],
                rival=dict(id=chances[j]['id'], Name=chances[j]['Name'], p=col[j] / 10000) if j is not None else None))
        # ── kombinacje podium ──────────────────────────────
        pidx = np.where(polish)[0]
        combos = {}
        pl_place = place[pidx]                             # (P, N)
        for s in range(N):
            col = pl_place[:, s]
            who = []
            for k in (1, 2, 3):
                w = pidx[np.where(col == k)[0]]
                who.append(' / '.join(persons[ids[j]]['name'] for j in w) if len(w) else '—')
            combos[tuple(who)] = combos.get(tuple(who), 0) + 1
        podiums = [dict(p1=k[0], p2=k[1], p3=k[2], count=v, pct=v / N)
                   for k, v in sorted(combos.items(), key=lambda x: -x[1])][:200]
        if podium_pick and podiums:
            m0 = podiums[0]
            if (m0['p1'], m0['p2'], m0['p3']) != tuple(x['Name'] for x in podium_pick['pick']):
                podium_pick['mode'] = m0      # najczęstsze dokładne podium, gdy różni się od typu
        # ── model ──────────────────────────────────────────
        model_rows = []
        for c, i in enumerate(ids):
            if not shown[c]:
                continue
            m = models[c]
            unit = 'pkt' if e == '333mbf' else 'ruchy' if e == '333fm' else 's'
            med = m.get('median')
            if med is not None and unit == 's':
                med = med / 100
            model_rows.append(dict(
                Name=persons[i]['name'], id=i, polish=bool(polish[c]), est=EST(persons[i], m),
                succ=round(m['succ'], 4), succ_raw=round(m['succ_raw'], 4),
                se=round(m['se'], 4), nsucc=m['nsucc'], nfail=m['nfail'], years=m['years'],
                neff=round(m.get('neff', 0), 1), bw=round(m.get('bw', 0), 4),
                median=round(med, 2) if med is not None else None,
                kde=kde_curve(m, e, rng)))
        fav = chances[0] if chances else None
        summary['events'][e] = dict(
            n=C, shown=int(shown.sum()), rounds=nrounds,
            chances=[{k: r[k] for k in ('Name', 'id', '1 msc', '2 msc', '3 msc', 'Medal', 'est')} for r in chances],
            favorite=fav['Name'] if fav else None, fav_win=fav['1 msc'] if fav else None, eff=round(eff, 3),
            eff_medal=eff_medal, eff_final=eff_final, final_slots=final_slots, history=history)
        snaps = [snap_rows(S) for S in round_snaps]
        sims_out[e] = dict(event=e, n_sims=N, sample=[int(x) + 1 for x in SAMPLE],
                           competitors=[dict(id=i, Name=persons[i]['name'], polish=bool(polish[c])) for c, i in enumerate(ids) if shown[c]],
                           rounds=[dict(format=r['format']) for r in ev['rounds']],
                           sims=[[rs[k] for rs in snaps] for k in range(len(SAMPLE))])
        per_event[e] = dict(event=e, n_sims=N, n_competitors=C, n_shown=int(shown.sum()), rounds=ev['rounds'], p0=round(p0, 4),
                            chances=chances, times=times, time_labels=time_labels,
                            podiums=podiums, model=model_rows, eff=round(eff, 3), h2h=h2h,
                            eff_medal=eff_medal, eff_final=eff_final, final_slots=final_slots, picks=picks,
                            history=history)
        print(e, C, 'zawodników', file=sys.stderr)
    names = {i: p['name'] for i, p in persons.items()}
    return summary['events'], per_event, sims_out, golds, medals_tot, n_entered, players, names


def run(roster_path, rounds_path, N=10000, seed=2026, outdir=None, variant='orig', workers=4):
    evs = [r['id'] for r in json.load(open(rounds_path, encoding='utf-8'))]
    version = json.load(open(os.path.join(DATA, 'version.json')))
    HP = json.load(open(os.path.join(DATA, 'mp_history.json'), encoding='utf-8'))['persons']
    summary, per_event, sims_out = dict(events={}), {}, {}
    golds, medals_tot, n_entered, players, names = {}, {}, {}, {}, {}
    with ProcessPoolExecutor(workers) as ex:
        futs = [ex.submit(run_event, roster_path, rounds_path, e, N, seed, outdir, variant) for e in evs]
        for f in futs:
            se, pe, so, g, m, ne, pl, nm = f.result()
            summary['events'].update(se); per_event.update(pe); sims_out.update(so); names.update(nm)
            for src, dst in ((g, golds), (m, medals_tot), (ne, n_entered)):
                for i, v in src.items():
                    dst[i] = dst.get(i, 0) + v
            for i, p in pl.items():
                players.setdefault(i, dict(Name=p['Name'], id=i, events=[]))['events'] += p['events']
    meta = dict(
        competition='WCA World Championship 2027', data_export_date=version['export_date'],
        simulated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        N=N, seed=seed, thresholds=K, min_bw=MIN_BW, max_bw=MAX_BW, bw_factor=BW_FACTOR,
        variant=variant, variant_name=VARIANTS[variant], shrink_alpha=SHRINK_ALPHA,
        weights={'2026': 'cbrt(miesiąc)', **{str(k): v for k, v in WEIGHTS_OLD.items()}, '<=2023': WEIGHT_ANCIENT})
    summary['meta'] = meta
    # pkt 8: rozkład liczby złotych medali (konkurencje symulowane niezależnie)
    gl = []
    for i, g in golds.items():
        n = n_entered[i]
        dist = np.bincount(g, minlength=n + 1)[:n + 1] / N
        if dist[1:].sum() < 0.01:
            continue
        gl.append(dict(Name=names[i], id=i, events=n, mean=round(float(g.mean()), 3),
                       dist=[round(float(x), 5) for x in dist], p_all=round(float(dist[n]), 5)))
    gl.sort(key=lambda r: -r['mean'])
    summary['golds'] = gl
    for i, pdata in players.items():
        n = n_entered[i]
        g, m = golds[i], medals_tot[i]
        career = HP.get(i, {})
        prior = sum(v['g'] + v['s'] + v['b'] for v in career.values())
        pdata['career'] = dict(medals=prior, golds=sum(v['g'] for v in career.values()),
                               events={k: dict(g=v['g'], s=v['s'], b=v['b']) for k, v in career.items()},
                               p_first_medal=float((m > 0).mean()) if prior == 0 else None)
        pdata.update(n_events=n, exp_golds=round(float(g.mean()), 3), exp_medals=round(float(m.mean()), 3),
                     p_any_gold=float((g > 0).mean()), p_any_medal=float((m > 0).mean()),
                     gold_dist=[round(float(x), 5) for x in np.bincount(g, minlength=n + 1)[:n + 1] / N],
                     medal_dist=[round(float(x), 5) for x in np.bincount(m, minlength=n + 1)[:n + 1] / N])
        pdata['events'].sort(key=lambda x: -x['medal'])
    players_out = dict(meta=meta, players=players)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        os.makedirs(os.path.join(outdir, 'sims'), exist_ok=True)
        for e, d in sims_out.items():
            d['meta'] = meta
            json.dump(d, open(os.path.join(outdir, 'sims', f'{e}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
        for e, d in per_event.items():
            d['meta'] = meta
            json.dump(d, open(os.path.join(outdir, f'{e}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
        json.dump(summary, open(os.path.join(outdir, 'summary.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, separators=(',', ':'))
        json.dump(players_out, open(os.path.join(outdir, 'players.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, separators=(',', ':'))
    return summary


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--roster', default=os.path.join(DATA, 'roster.json'))
    ap.add_argument('--rounds', default=os.path.join(DATA, 'rounds.json'))
    ap.add_argument('--N', type=int, default=10000)
    ap.add_argument('--variant', choices=list(VARIANTS), default='orig')
    ap.add_argument('--outdir', default=None)
    a = ap.parse_args()
    out = a.outdir or os.path.join(ROOT, '..', 'site', 'data', *([] if a.variant == 'orig' else [a.variant]))
    run(a.roster, a.rounds, a.N, outdir=out, variant=a.variant)
