"""Punktacja GLS 2026 na symulacjach finału (sim.py, CFL_RAW=1).
Za każdą konkurencję: punkty wg miejsca końcowego (miejsce w ostatniej rundzie, do której wszedł),
tabela 200,185,170,160,150,140,130,120,110,100,98,96…82,81,80…1 (100. miejsce = 1 pkt); bez udanej próby = 0.
OPEN = klasyfikacja przed finałem + suma punktów ze wszystkich konkurencji finału.
Seniorzy = tylko 3x3, miejsce wśród seniorów (najlepszy senior 200). Remisy: wspólne miejsce."""
import json, os, sys, math
import numpy as np
PTS = [0,200,185,170,160,150,140,130,120,110,100] + [98-2*i for i in range(9)] + [81] + list(range(80,0,-1))
assert len(PTS) == 101 and PTS[20] == 81 and PTS[100] == 1
PTSA = np.array(PTS + [0]*400)
EVENTS = ['333','222','444','555','333oh','pyram','skewb']

def event_place(active, rank, succ):
    R = active.shape[0]
    last = (np.arange(R)[:, None, None] * active).max(axis=0)
    rk_last = np.take_along_axis(rank, last[None], 0)[0]
    anys = (active & succ).any(axis=0)
    return np.where(active[0] & anys, rk_last, 0).astype(np.int64)

def shared_rank(points):
    order = -points; srt = np.sort(order, axis=0)
    return np.stack([np.searchsorted(srt[:, s], order[:, s], side='left') + 1 for s in range(points.shape[1])], axis=1)

def tsv(p):
    return [[l.split('\t')[0], int(l.rstrip('\n').split('\t')[1])] for l in open(p, encoding='utf-8') if l.strip()]

def run(raw_dir, roster_path, open_tsv, sen_tsv, out_path):
    roster = json.load(open(roster_path, encoding='utf-8'))
    ids = [r['id'] for r in roster]; name = {r['id']: r['name'] for r in roster}
    P = len(ids); pidx = {i: k for k, i in enumerate(ids)}
    st_open = tsv(open_tsv); st_sen = tsv(sen_tsv)
    seniors = {n for n, _ in st_sen}
    open_pts = None; ev_pts = {}; sen_pts = None; places = {}
    for e in EVENTS:
        z = np.load(os.path.join(raw_dir, f'{e}.npz'))
        eids = list(z['ids']); N = z['best'].shape[1]
        if open_pts is None:
            open_pts = np.zeros((P, N), int); sen_pts = np.zeros((P, N), int)
        place = event_place(z['active'], z['rank'], z['succ'])
        pts = PTSA[place]
        rows = [pidx[i] for i in eids]
        evp = np.zeros((P, N), int); evp[rows] = pts; ev_pts[e] = evp; open_pts += evp
        pl = np.zeros((P, N), int); pl[rows] = place; places[e] = pl
        if e == '333':
            m = np.array([name[i] in seniors for i in eids])
            q = np.where(m[:, None] & (place > 0), place, 10**6)
            pos = (q[None, :, :] < q[:, None, :]).sum(axis=1) + 1
            sp = np.where(q < 10**6, PTSA[np.clip(pos, 0, 500)], 0)
            sen_pts[rows] = sp
    N = open_pts.shape[1]
    n_ev = {name[i]: len([e for e in EVENTS if e in r['events']]) for r in roster for i in [r['id']]}

    def table(cur_list, final_pts, members=None, max_gain=None):
        names = [n for n, _ in cur_list]; cur = {n: p for n, p in cur_list}
        for i in ids:
            n = name[i]
            if n not in cur and (members is None or n in members): names.append(n); cur[n] = 0
        byname = {name[i]: pidx[i] for i in ids}
        fin = np.zeros((len(names), N))
        for k, n in enumerate(names):
            if n in byname: fin[k] = final_pts[byname[n]]
        tot = np.array([[cur[n]] for n in names], float) + fin
        rk = shared_rank(tot)
        cur_rank = {n: 1 + sum(1 for m in names if cur[m] > cur[n]) for n in names}
        mg = {n: (max_gain(n) if n in byname else 0) for n in names}
        def certainty(n, j):
            can_catch = sum(1 for m in names if m != n and cur[m] + mg[m] >= cur[n])
            surely_above = sum(1 for m in names if m != n and cur[m] > cur[n] + mg[n])
            if can_catch < j: return 1
            if surely_above >= j: return -1
            return 0
        rows = []
        for k, n in enumerate(names):
            r = rk[k]
            if (r <= 12).mean() == 0 and n not in byname: continue
            row = dict(name=n, at_final=n in byname, id=next((i for i in ids if name[i] == n), None),
                       cur=int(cur[n]), cur_rank=cur_rank[n], fin_mean=round(float(fin[k].mean()), 1),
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

    out = dict(meta=dict(N=int(N), events=EVENTS, notes='Remisy w klasyfikacji: wspólne miejsce.'),
               open=table(st_open, open_pts, max_gain=lambda n: 200 * n_ev[n]),
               cats=dict(seniorzy=table(st_sen, sen_pts, seniors, max_gain=lambda n: 200 if n_ev[n] else 0)))
    comp = {}
    for i in ids:
        k = pidx[i]
        comp[name[i]] = {e: round(float(ev_pts[e][k].mean()), 1) for e in EVENTS if (ev_pts[e][k] > 0).any()}
    out['components'] = comp
    json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return out

if __name__ == '__main__':
    G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    D = '/mnt/project-files/gls/data'
    o = run(os.path.join(G, 'site/data/raw'), os.path.join(G, 'data/roster.json'), f'{D}/standings_open.tsv', f'{D}/standings_seniorzy.tsv', os.path.join(G, 'site/data/gls.json'))
    for r in o['open'][:12]: print(r['name'], r['cur'], r['fin_mean'], r['tot_mean'], r['p1'], r['p3'], r['p10'])
    print()
    for r in o['cats']['seniorzy'][:8]: print(r['name'], r['cur'], r['fin_mean'], r['p1'], r['p3'])
