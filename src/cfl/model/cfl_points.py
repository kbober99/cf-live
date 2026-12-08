"""Punktacja Cube Factory League 2026 na podstawie symulacji finału (sim.py, CFL_RAW=1).

OPEN (cube-factory.pl/punktacja-cfl):
  * punkty bazowe za miejsce w ostatniej rozegranej rundzie (top 60, tabela BASE);
    awans bez udanej próby w kolejnej rundzie = ostatnie miejsce tej rundy; bez udanej próby w R1 = 0,
  * bonus R1: 11 − miejsce dla top 10 R1 (0 przy braku udanej próby),
  * bonus za najlepsze ułożenie zawodów w konkurencji: 5 pkt (remis: każdy),
  * bonus ogólny: średnia ze współczynników wszystkich konkurencji zawodów (brak startu
    lub brak udanej próby = 0); współczynnik = Σ pokonanych / Σ możliwych do pokonania po rundach,
    ×100 i w dół.
Klasyfikacje konkurencji ligowych: bazowe + bonus R1 + bonus za najlepsze ułożenie.
Kategorie (Łódzkie, Kobiety, Seniorzy): miejsce w „małej tabeli” wg miejsca OPEN w ostatniej rundzie
(tabela CAT, top 20) + 10 pkt za udaną próbę w ostatniej rundzie.
Remisy w klasyfikacjach: suma punktów bazowych, potem liczba 1., 2., 3.… miejsc (sezon z tiebreak.json + finał);
bez tb_path wspólne miejsce.
"""
import json, os, csv, math
import numpy as np

BASE = [0, 100, 95, 90, 85, 80, 76, 72, 68, 64, 60, 57, 54, 51, 49, 47] + list(range(45, 0, -1))
assert len(BASE) == 61 and BASE[60] == 1 and BASE[16] == 45
CAT = [0, 40, 30, 25, 20, 18, 16, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
EVENTS = ['333', '222', '444', '333bf', '333oh', 'clock', 'minx', 'pyram', 'skewb']
EV_KEY = {'333': '1_1', '222': '1_2', '444': '1_3', '333bf': '1_7', '333oh': '1_9', 'clock': '1_10',
          'minx': '1_11', 'pyram': '1_12', 'skewb': '1_13'}
PRIZE_OPEN = [1100, 900, 800, 700, 600, 550, 500, 450, 400, 350]
PRIZE_EVENT = [175, 150, 120]
PRIZE_CAT = [325, 220, 170]


def event_points(active, rank, succ, best):
    """active/rank/succ: (R, C, N); best: (C, N) najlepsza próba (−1 = brak).
    Zwraca: base, r1, single, coef (C, N), place (C, N) — miejsce OPEN w ostatniej rundzie (0 = brak)."""
    R, C, N = active.shape
    n = active.sum(axis=1)                                   # (R, N) liczba startujących w rundzie
    last = (np.arange(R)[:, None, None] * active).max(axis=0)   # (C, N) ostatnia rozegrana runda
    entered = active[0]
    rk_last = np.take_along_axis(rank, last[None], 0)[0]
    sc_last = np.take_along_axis(succ, last[None], 0)[0]
    n_last = np.take_along_axis(np.broadcast_to(n[:, None, :], (R, C, N)), last[None], 0)[0]
    place = np.where(sc_last, rk_last, np.where(last > 0, n_last, 0))
    place = np.where(entered, place, 0)
    base = np.where((place >= 1) & (place <= 60), np.array(BASE)[np.clip(place, 0, 60)], 0)
    r1 = np.where(succ[0] & (rank[0] <= 10), 11 - rank[0], 0)
    b = np.where(best > 0, best, np.iinfo(np.int32).max)
    bmin = b.min(axis=0)
    single = np.where((best > 0) & (b == bmin[None, :]), 5, 0)
    beaten = np.where(active & succ, n[:, None, :] - rank, 0).sum(axis=0)
    possible = np.where(active, n[:, None, :] - 1, n[:, None, :]).sum(axis=0)
    any_succ = (active & succ).any(axis=0)
    coef = np.where(entered & any_succ & (possible > 0), beaten / np.maximum(possible, 1), 0.0)
    return base, r1, single, coef, place


def general_bonus(coefs, n_events):
    """coefs: (C, N) suma współczynników po konkurencjach; średnia po wszystkich konkurencjach zawodów."""
    return np.floor(coefs / n_events * 100 + 1e-9).astype(int)


def shared_rank(points):
    """points: (P, N) → miejsce (1 = najwięcej), remis = wspólne miejsce."""
    order = -points
    srt = np.sort(order, axis=0)
    return np.stack([np.searchsorted(srt[:, s], order[:, s], side='left') + 1 for s in range(points.shape[1])], axis=1)


def tb_norm(name):
    """Klucz osoby jak w tiebreak.json / CF Live: małe litery, bez polskich znaków."""
    import unicodedata
    n = name.lower().replace('ł', 'l')
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', n) if not unicodedata.combining(c)).split())


TB_PLACES = 20   # liczba kolejnych miejsc (1., 2., …) branych pod uwagę przy remisie


def tb_rank(points, keys):
    """points: (P, N); keys: lista (P, N) kryteriów remisowych (większe = lepiej), w kolejności ważności.
    Miejsce: najpierw punkty, potem kolejne kryteria; wspólne miejsce tylko przy pełnym remisie."""
    K = np.stack([-points] + [-k for k in keys])             # (K, P, N), mniejsze = lepiej
    order = np.lexsort(K[::-1], axis=0)                      # (P, N) indeksy wg kolejności
    srt = np.take_along_axis(K, order[None], 1)              # (K, P, N)
    new = np.ones(points.shape, bool)
    new[1:] = (srt[:, 1:] != srt[:, :-1]).any(axis=0)
    idx = np.arange(points.shape[0])[:, None] * np.ones((1, points.shape[1]), int)
    start = np.maximum.accumulate(np.where(new, idx, 0), axis=0)
    rk = np.empty_like(order); np.put_along_axis(rk, order, start + 1, 0)
    return rk


def _test_example():
    """Przykład „Piotr” z regulaminu: 3x3 (100/75/10, miejsca 8/6/9) i Pyraminx (80/60/10, miejsca 43/27)."""
    def ev(sizes, ranks):
        R = len(sizes); C = max(sizes); N = 1
        active = np.zeros((R, C, N), bool); rank = np.zeros((R, C, N), np.int16); succ = np.zeros((R, C, N), bool)
        for r, sz in enumerate(sizes):
            active[r, :sz, 0] = True; rank[r, :sz, 0] = np.arange(1, sz + 1); succ[r, :sz, 0] = True
        # zawodnik 0 = Piotr: przestawiamy miejsca
        for r, rk in enumerate(ranks):
            other = np.where(rank[r, :, 0] == rk)[0][0]
            rank[r, other, 0], rank[r, 0, 0] = rank[r, 0, 0], rk
        for r in range(len(ranks), R):        # Piotr nie wszedł do tej rundy
            if active[r, 0, 0]:
                swap = np.where(~active[r, :, 0])[0][0]
                for arr in (active, rank, succ):
                    arr[r, swap, 0], arr[r, 0, 0] = arr[r, 0, 0], arr[r, swap, 0]
        best = np.full((C, N), 5000, np.int32); best[1, 0] = 1000
        return event_points(active, rank, succ, best)
    b1, r1a, s1, c1, p1 = ev([100, 75, 10], [8, 6, 9])
    b2, r1b, s2, c2, p2 = ev([80, 60, 10], [43, 27])
    assert (b1[0, 0], b2[0, 0]) == (64, 34), (b1[0, 0], b2[0, 0])
    assert (r1a[0, 0], r1b[0, 0]) == (3, 0)
    gb = general_bonus(c1[:1] + c2[:1], 2)[0, 0]
    assert gb == 68, gb
    total = b1[0, 0] + b2[0, 0] + r1a[0, 0] + r1b[0, 0] + s1[0, 0] + s2[0, 0] + gb
    assert total == 169, total
    return round(float(c1[0, 0]), 3), round(float(c2[0, 0]), 3), int(gb), int(total)


if __name__ == '__main__':
    print('przykład z regulaminu:', _test_example())


def season(raw_dir, roster_path, standings_path, csv_path, out_path, N_keep=None, tb_path=None):
    roster = json.load(open(roster_path, encoding='utf-8'))
    st = json.load(open(standings_path, encoding='utf-8'))
    ids = [r['id'] for r in roster]
    name = {r['id']: r['name'] for r in roster}
    P = len(ids); pidx = {i: k for k, i in enumerate(ids)}
    # kategorie: Łódzkie / Seniorzy = osoby z punktami w kategorii w sezonie; Kobiety = jw. + płeć z rejestracji
    regs = list(csv.DictReader(open(csv_path, encoding='utf-8')))
    female = {r['Name'] for r in regs if r['Gender'] == 'f'}
    cats = {'lodzkie': {n for n, _ in st['2_0']}, 'kobiety': {n for n, _ in st['3_0']} | female,
            'seniorzy': {n for n, _ in st['4_0']}}
    cat_key = {'lodzkie': '2_0', 'kobiety': '3_0', 'seniorzy': '4_0'}
    open_pts = None; ev_pts = {}; cat_pts = {c: None for c in cats}; coef_sum = None
    detail = {}
    for e in EVENTS:
        z = np.load(os.path.join(raw_dir, f'{e}.npz'))
        eids = list(z['ids']); N = z['best'].shape[1]
        if open_pts is None:
            open_pts = np.zeros((P, N), int); coef_sum = np.zeros((P, N))
            for c in cats: cat_pts[c] = np.zeros((P, N), int)
        base, r1, single, coef, place = event_points(z['active'], z['rank'], z['succ'], z['best'])
        rows = [pidx[i] for i in eids]
        evp = np.zeros((P, N), int); evp[rows] = base + r1 + single
        ev_pts[e] = evp
        open_pts += evp; coef_sum[rows] += coef
        detail[e] = dict(base=np.zeros((P, N), int), r1=np.zeros((P, N), int), single=np.zeros((P, N), int),
                         place=np.zeros((P, N), int))
        detail[e]['place'][rows] = place
        detail[e]['base'][rows] = base; detail[e]['r1'][rows] = r1; detail[e]['single'][rows] = single
        # kategorie: kolejność wg miejsca OPEN (miejsce > 0), remis = wspólne miejsce
        last = (np.arange(z['active'].shape[0])[:, None, None] * z['active']).max(axis=0)
        sc_last = z['succ'].any(axis=0)  # Krzysztof 26.11: +10 za udaną próbę w dowolnej rundzie
        for c, members in cats.items():
            m = np.array([name[i] in members for i in eids])
            if not m.any(): continue
            pl = np.where(m[:, None] & (place > 0), place, 10**6)
            pos = (pl[None, :, :] < pl[:, None, :]).sum(axis=1) + 1
            pts = np.where(pl < 10**6, np.array(CAT + [0] * 200)[np.clip(pos, 0, 220)], 0)
            pts = pts + np.where(m[:, None] & sc_last & (place > 0), 10, 0)
            cp = np.zeros((P, N), int); cp[rows] = pts
            cat_pts[c] += cp
    gb = general_bonus(coef_sum, len(EVENTS))
    open_pts += gb
    N = open_pts.shape[1]

    n_ev = {name[i]: len([e for e in EVENTS if e in next(r for r in roster if r['id'] == i)['events']]) for i in ids}

    # kryteria remisowe (regulamin, Krzysztof 26.11): suma punktów bazowych, potem liczba 1., 2., 3.… miejsc;
    # sezon z tiebreak.json (6 edycji CFL) + finał; OPEN i kategorie po wszystkich 9 konkurencjach
    TB = json.load(open(tb_path, encoding='utf-8')) if tb_path else {}

    def tb_keys(names, evs):
        byname = {name[i]: pidx[i] for i in ids}
        base = np.zeros((len(names), N)); cnt = np.zeros((TB_PLACES, len(names), N))
        for k, n in enumerate(names):
            s_ = TB.get(tb_norm(n), {})
            for e in evs:
                if e in s_:
                    base[k] += s_[e][0]
                    for pl in s_[e][1]:
                        if 1 <= pl <= TB_PLACES: cnt[pl - 1, k] += 1
                if n in byname:
                    j = byname[n]; base[k] += detail[e]['base'][j]; pl = detail[e]['place'][j]
                    for q in range(TB_PLACES): cnt[q, k] += (pl == q + 1)
        return [base] + list(cnt)

    def table(cur_list, final_pts, prizes, roster_only_members=None, max_gain=None, tb_evs=EVENTS):
        """cur_list: [[name, pts]] obecna klasyfikacja; final_pts: (P, N) punkty z finału dla zawodników roster."""
        names = [n for n, _ in cur_list]
        cur = {n: p for n, p in cur_list}
        for i in ids:  # zawodnicy finału bez punktów w tej klasyfikacji (tylko jeśli mogą punktować)
            n = name[i]
            if n not in cur and (roster_only_members is None or n in roster_only_members):
                names.append(n); cur[n] = 0
        byname = {name[i]: pidx[i] for i in ids}
        tot = np.array([[cur[n]] * N for n in names], float)
        fin = np.zeros_like(tot)
        for k, n in enumerate(names):
            if n in byname: fin[k] = final_pts[byname[n]]
        tot = tot + fin
        rk = tb_rank(tot, tb_keys(names, tb_evs)) if TB else shared_rank(tot)
        cur_rank = {n: 1 + sum(1 for m in names if cur[m] > cur[n]) for n in names}
        # pewność matematyczna: maksymalny możliwy przyrost punktów na finale
        mg = {n: (max_gain(n) if n in byname else 0) for n in names}

        def certainty(n, j):
            """1 = pewne miejsce ≤ j, −1 = niemożliwe, 0 = niepewne."""
            can_catch = sum(1 for m in names if m != n and cur[m] + mg[m] >= cur[n])
            surely_above = sum(1 for m in names if m != n and cur[m] > cur[n] + mg[n])
            if can_catch < j: return 1
            if surely_above >= j: return -1
            return 0
        rows = []
        for k, n in enumerate(names):
            r = rk[k]
            if (r <= max(10, len(prizes) + 2)).mean() == 0 and n not in byname: continue
            prize = sum(prizes[j] * float((r == j + 1).mean()) for j in range(len(prizes)))
            row = dict(name=n, at_final=n in byname, id=next((i for i in ids if name[i] == n), None),
                       cur=int(cur[n]), cur_rank=cur_rank[n],
                       fin_mean=round(float(fin[k].mean()), 1),
                       fin_p10=int(np.percentile(fin[k], 10)), fin_p90=int(np.percentile(fin[k], 90)),
                       tot_mean=round(float(tot[k].mean()), 1),
                       p1=round(float((r == 1).mean()), 4), p3=round(float((r <= 3).mean()), 4),
                       p10=round(float((r <= 10).mean()), 4),
                       med_rank=float(np.median(r)), best_rank=int(r.min()), worst_rank=int(r.max()),
                       cert1=certainty(n, 1), cert3=certainty(n, 3), cert10=certainty(n, 10),
                       dist=[round(float((r == j).mean()), 4) for j in range(1, 11)])
            cj = [None] + [certainty(n, j) for j in range(1, 11)]
            row['dist_cert'] = [1 if (cj[j] == 1 and (j == 1 or cj[j - 1] == -1)) else
                                (-1 if (cj[j] == -1 or (j > 1 and cj[j - 1] == 1)) else 0) for j in range(1, 11)]
            rows.append(row)
        rows.sort(key=lambda x: (-x['p1'], -x['p3'], -x['p10'], x['med_rank'], -x['tot_mean']))
        return rows

    out = dict(meta=dict(N=int(N), events=EVENTS,
                         notes=('Remisy: punkty bazowe, potem liczba 1., 2., 3.… miejsc (sezon + finał).' if tb_path else 'Remisy w klasyfikacji: wspólne miejsce (bez kryteriów medalowych).')),
               open=table(st['1_0'], open_pts, PRIZE_OPEN,
                          max_gain=lambda n: 115 * n_ev[n] + math.floor(100 * n_ev[n] / len(EVENTS))),
               events={e: table(st[EV_KEY[e]], ev_pts[e], PRIZE_EVENT,
                                max_gain=lambda n, e=e: 115 if e in next(r for r in roster if r['name'] == n)['events'] else 0,
                                tb_evs=[e])
                       for e in EVENTS},
               cats={c: table(st[cat_key[c]], cat_pts[c], PRIZE_CAT, cats[c], max_gain=lambda n: 50 * n_ev[n]) for c in cats})
    # rozbicie oczekiwanych punktów OPEN z finału na składniki
    comp = {}
    for i in ids:
        k = pidx[i]
        comp[name[i]] = dict(base=round(float(sum(detail[e]['base'][k].mean() for e in EVENTS)), 1),
                             r1=round(float(sum(detail[e]['r1'][k].mean() for e in EVENTS)), 1),
                             single=round(float(sum(detail[e]['single'][k].mean() for e in EVENTS)), 1),
                             general=round(float(gb[k].mean()), 1))
    out['components'] = comp
    json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return out
