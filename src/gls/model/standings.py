"""Klasyfikacja GLS 2026 przed finałem, liczona z wyników WCA (wca-rest-api)."""
import json, os, sys, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
PTS = [0,200,185,170,160,150,140,130,120,110,100] + [98-2*i for i in range(9)] + [81] + list(range(80,0,-1))
assert len(PTS)==101 and PTS[20]==81 and PTS[21]==80 and PTS[100]==1 and PTS[19]==82
COMPS = ['GLSBigCubesGdansk2026','GLSGdanskII2026','GLSGdanskIII2026','GLSGdanskIV2026','GLSSideChallengeGdansk2026','GLSGdanskVI2026','GLSGdanskVII2026']
RORD = {'First round':1,'Second round':2,'Semi Final':3,'Final':9,'Qualification round':0,'Combined First round':1,'Combined Final':9,'Combined Second round':2}
def pts(p): return PTS[p] if 1<=p<=100 else 0
def event_places(items):
    """items: wyniki jednej konkurencji -> {person: place or 0}"""
    by = collections.defaultdict(list)
    for it in items: by[it['personId']].append(it)
    out = {}
    for pid, rs in by.items():
        rs.sort(key=lambda r: RORD.get(r['round'], 5))
        last = rs[-1]; anyok = any(r['best']>0 for r in rs)
        # bez udanej próby = 0 pkt; wyjątek odtwarzający gls.pawelduraj.dev: wynik z niewykonanymi próbami (0, np. Bo3 w formacie 5 pól, cutoff) dostaje pozycję WCA
        pad = any(0 in r.get('solves',[]) for r in rs)
        out[pid] = last['position'] if (anyok or pad) else 0
    return out
def load(c):
    return json.load(open(os.path.join(D,'results',c+'.json')))['items']
def compute(comps=COMPS, seniors=()):
    names = {}; tot = collections.Counter(); per = collections.defaultdict(dict); sen = collections.Counter(); senper = collections.defaultdict(dict)
    for c in comps:
        items = load(c); evs = collections.defaultdict(list)
        for it in items: evs[it['eventId']].append(it)
        for e, its in evs.items():
            pl = event_places(its)
            for pid, p in pl.items():
                v = pts(p); tot[pid] += v; per[pid][c] = per[pid].get(c,0)+v
            if e=='333' and seniors:
                ss = sorted([(p,pid) for pid,p in pl.items() if pid in seniors and p>0])
                for i,(p,pid) in enumerate(ss):
                    rk = 1+sum(1 for q,_ in ss if q<p); sen[pid]+=pts(rk); senper[pid][c]=pts(rk)
    return tot, per, sen, senper
if __name__=='__main__':
    tot, per, *_ = compute()
    pers = {}
    for i,(pid,v) in enumerate(tot.most_common(40)): print(i+1, pid, v, per[pid])
