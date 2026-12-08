"""Parametry zachowania po DNF w rundzie Ao5 (z historii zawodników finału, 2024+).
alpha: mnożnik DNF rate po 1. DNF w rundzie nie-finałowej (tryb bezpieczny),
beta: względne spowolnienie w tym trybie (czas po 1. DNF minus czas bez wcześniejszego DNF, w skali log),
gamma: mnożnik DNF rate po 2+ DNF (średnia stracona, tryb ryzyka; wszystkie rundy).
Parametry stosowane tylko przy wystarczającej liczbie prób; inaczej brak efektu (alpha=1, beta=0) lub gamma wspólna."""
import json, glob, collections, numpy as np, os
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
EVENTS = ['333', '222', '444', '333oh', 'clock', 'minx', 'pyram', 'skewb']
MIN_SAFE, MIN_RISK = 300, 100
dates = json.load(open(os.path.join(DATA, 'comp_dates.json')))
roster = json.load(open(os.path.join(DATA, 'roster.json'), encoding='utf-8'))
out, pooled = {}, [0, 0.0]
for e in EVENTS:
    acc = collections.defaultdict(lambda: [0, 0, 0.0, []])
    for r in roster:
        p = json.load(open(os.path.join(DATA, 'persons', r['id'] + '.json'), encoding='utf-8'))
        att = [(rd['round'], [x for x in rd['solves'] if x not in (0, -2)])
               for c, evs in p['results'].items() if dates.get(c, '2000') >= '2024' for rd in evs.get(e, [])]
        att = [(rn, s) for rn, s in att if len(s) == 5]
        allv = [x for _, s in att for x in s]
        ok = [x for x in allv if x > 0]
        if len(ok) < 10: continue
        base = sum(x == -1 for x in allv) / len(allv); med = np.median(np.log(ok))
        for rn, s in att:
            final = 'Final' in rn
            d = 0
            for x in s:
                key = ('risk',) if d >= 2 else (('safe' if not final else 'final1'),) if d == 1 else (('base_nf' if not final else 'base_f'),)
                a = acc[key[0]]; a[0] += 1; a[1] += (x == -1); a[2] += base
                if x > 0: a[3].append(np.log(x) - med)
                d += (x == -1)
    s, b, rk = acc['safe'], acc['base_nf'], acc['risk']
    alpha = s[1] / s[2] if s[0] >= MIN_SAFE and s[2] > 0 else 1.0
    beta = float(np.mean(s[3]) - np.mean(b[3])) if s[0] >= MIN_SAFE else 0.0
    if alpha >= 1.0:          # brak efektu bezpieczniejszej gry -> tryb wyłączony
        alpha, beta = 1.0, 0.0
    out[e] = dict(alpha=round(min(alpha, 1.0), 3), beta=round(max(beta, 0.0), 4), n_safe=s[0],
                  gamma=round(rk[1] / rk[2], 3) if rk[0] >= MIN_RISK else None, n_risk=rk[0])
    pooled[0] += rk[1]; pooled[1] += rk[2]
g = round(pooled[0] / pooled[1], 3)
for e in out:
    if out[e]['gamma'] is None: out[e]['gamma'] = g
out['_pooled_gamma'] = g
json.dump(out, open(os.path.join(DATA, 'behavior.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
