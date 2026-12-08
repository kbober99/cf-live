"""Rozkład nagród pieniężnych CFL 2026 (OPEN top10, 9 konkurencji ligowych top3, 3 kategorie top3)
z 10 000 symulacji finału. Remis punktowy rozstrzygany regulaminowo (suma bazowych, potem liczba 1., 2., 3.… miejsc,
sezon z tiebreak.json + finał); nagrody dzielone po równo tylko przy pełnym remisie wszystkich kryteriów."""
import json, os, csv, numpy as np
import cfl_points as P

def prize_split(tot, prizes):
    """tot: (K, N) punkty; zwraca (K, N) nagrody z podziałem remisów."""
    K, N = tot.shape
    out = np.zeros((K, N))
    pr = np.array(list(prizes) + [0] * K, float)
    order = np.argsort(-tot, axis=0, kind='stable')
    for s in range(N):
        t = tot[order[:, s], s]
        i = 0
        while i < K and i < len(prizes):
            j = i
            while j + 1 < K and t[j + 1] == t[i]: j += 1
            out[order[i:j + 1, s], s] = pr[i:j + 1].mean()
            i = j + 1
    return out

def run(raw_dir, roster_path, standings_path, csv_path, out_path, tb_path=None):
    TB = json.load(open(tb_path, encoding='utf-8')) if tb_path else {}
    fb, fpl = {}, {}
    roster = json.load(open(roster_path, encoding='utf-8'))
    st = json.load(open(standings_path, encoding='utf-8'))
    name = {r['id']: r['name'] for r in roster}
    regs = list(csv.DictReader(open(csv_path, encoding='utf-8')))
    female = {r['Name'] for r in regs if r['Gender'] == 'f'}
    cats = {'lodzkie': {n for n, _ in st['2_0']}, 'kobiety': {n for n, _ in st['3_0']} | female,
            'seniorzy': {n for n, _ in st['4_0']}}
    ck = {'lodzkie': '2_0', 'kobiety': '3_0', 'seniorzy': '4_0'}
    CAT = np.array(P.CAT + [0] * 300)
    fin_open, fin_ev, fin_cat = {}, {}, {c: {} for c in cats}
    coef = {}
    for e in P.EVENTS:
        z = np.load(os.path.join(raw_dir, f'{e}.npz')); ids = list(z['ids'])
        base, r1, single, cf, place = P.event_points(z['active'], z['rank'], z['succ'], z['best'])
        last = (np.arange(z['active'].shape[0])[:, None, None] * z['active']).max(axis=0)
        sc = z['succ'].any(axis=0)  # +10 za udaną próbę w dowolnej rundzie (Krzysztof 26.11)
        fin_ev[e] = {}; fb[e] = {}; fpl[e] = {}
        for k, i in enumerate(ids):
            n = name[i]; p = base[k] + r1[k] + single[k]
            fb[e][n] = base[k]; fpl[e][n] = place[k]
            fin_ev[e][n] = p
            fin_open[n] = fin_open.get(n, 0) + p
            coef[n] = coef.get(n, 0) + cf[k]
        for c, mem in cats.items():
            m = np.array([name[i] in mem for i in ids])
            pl = np.where(m[:, None] & (place > 0), place, 10**6)
            pos = (pl[None] < pl[:, None]).sum(axis=1) + 1
            pts = np.where(pl < 10**6, CAT[np.clip(pos, 0, 300)], 0) + np.where(m[:, None] & sc & (place > 0), 10, 0)
            for k, i in enumerate(ids):
                if m[k]: fin_cat[c][name[i]] = fin_cat[c].get(name[i], 0) + pts[k]
    for n in fin_open: fin_open[n] = fin_open[n] + P.general_bonus(coef[n], len(P.EVENTS))
    N = 10000
    tables = [('OPEN', st['1_0'], fin_open, P.PRIZE_OPEN)]
    tables += [(f'ev:{e}', st[P.EV_KEY[e]], fin_ev[e], P.PRIZE_EVENT) for e in P.EVENTS]
    tables += [(f'cat:{c}', st[ck[c]], fin_cat[c], P.PRIZE_CAT) for c in cats]
    money = {}; parts = {}
    for lab, cur_list, fin, prizes in tables:
        cur = dict(cur_list)
        for n in fin:
            if n not in cur and (not lab.startswith('cat:') or n in cats[lab[4:]]): cur[n] = 0
        names = list(cur)
        tot = np.array([np.broadcast_to(cur[n] + (fin[n] if n in fin else 0), (N,)) for n in names], float)
        if TB:
            evs = [lab[3:]] if lab.startswith('ev:') else P.EVENTS
            tot = -P.tb_rank(tot, P.TieBreak(names, evs, TB, fb, fpl)).astype(float)
        pz = prize_split(tot, prizes)
        for k, n in enumerate(names):
            if pz[k].any():
                money[n] = money.get(n, 0) + pz[k]
                parts.setdefault(n, {})[lab] = pz[k]
    rows = []
    for n, m in money.items():
        vals, cnt = np.unique(np.round(m), return_counts=True)
        top = sorted(zip(cnt, vals), reverse=True)[:3]
        rows.append(dict(name=n, at_final=n in fin_open, exp=round(float(m.mean()), 1),
                         p10=int(np.percentile(m, 10)), p50=int(np.percentile(m, 50)), p90=int(np.percentile(m, 90)),
                         mn=int(m.min()), mx=int(m.max()), p_any=round(float((m > 0).mean()), 4),
                         likely=[[int(v), round(c / N, 3)] for c, v in top],
                         parts={k: round(float(v.mean()), 1) for k, v in sorted(parts[n].items(), key=lambda x: -x[1].mean())}))
    rows.sort(key=lambda r: -r['exp'])
    total = float(sum(m.mean() for m in money.values()))
    json.dump(dict(rows=rows, pool=total), open(out_path, 'w', encoding='utf-8'), ensure_ascii=False)
    return rows, total

if __name__ == '__main__':
    import sys
    rows, total = run('../out/raw', '../data/roster.json', '../gc/standings.json',
                      '/mnt/user-data/uploads/ec14b88e-CFLFinalStrykow2026-registration_1.csv', '../out/prizes.json')
    print('pula', round(total))
    for r in rows:
        print(f"{r['name']:28s} exp {r['exp']:7.1f} P10/50/90 {r['p10']}/{r['p50']}/{r['p90']} min {r['mn']} max {r['mx']} p_any {r['p_any']} likely {r['likely']} {r['parts']}")
