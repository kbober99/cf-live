"""Z publicznego WCIF i historii WCA robi pliki src/brizzon/*.json (python3 prep.py <wcif.json> <dane: persons/, comp_dates.json> <sim.py dir>)."""
import json, os, sys, re, math
wcif, D, SIM = sys.argv[1:4]; O = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SIM); import sim, numpy as np
w = json.load(open(wcif)); dates = json.load(open(D+'/comp_dates.json')); dump = lambda n, o: json.dump(o, open(f'{O}/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
P = [p for p in w['persons'] if p.get('registration') and p['registration']['status'] == 'accepted' and p['registration']['isCompeting']]
roster = [{'id': p['wcaId'] or 'NOWY_%d' % p['registrantId'], 'name': p['name'], 'events': p['registration']['eventIds'], 'reserve': False} for p in P]
acts, sched, gt = {}, {}, {}
for v in w['schedule']['venues']:
    for r in v['rooms']:
        for a in r['activities']:
            c = a['activityCode']
            if re.match(r'^\w+-r\d+$', c): sched[c] = min(sched.get(c, '9'), a['startTime'])
            for ch in a['childActivities']:
                m = re.match(r'^(\w+)-r1-g(\d+)$', ch['activityCode'])
                if m:
                    acts[ch['id']] = (m[1], int(m[2])); g = gt.setdefault(int(m[2]), {'n': int(m[2]), 'start': ch['startTime'], 'end': ch['endTime']})
                    g['start'] = min(g['start'], ch['startTime']); g['end'] = max(g['end'], ch['endTime'])
groups = {}
for p in P:
    for a in p['assignments']:
        if a['assignmentCode'] == 'competitor' and a['activityId'] in acts:
            e, g = acts[a['activityId']]; groups.setdefault(e, {})[p['name']] = g
rounds = []; shared = None
for e in w['events']:
    rs = []
    for r in e['rounds']:
        tl = r['timeLimit']; cum = tl['cumulativeRoundIds']
        if len(cum) > 1: shared = {'cs': tl['centiseconds'], 'rounds': [c.replace('-r', '-') for c in cum]}
        rs.append({'id': r['id'], 'format': r['format'], 'timeLimit': None if len(cum) > 1 else tl['centiseconds'], 'cumulative': len(cum) == 1, 'advancementCondition': r['advancementCondition'], 'cutoff': r['cutoff']})
    rounds.append({'id': e['id'], 'rounds': rs})
per = {r['id']: json.load(open(f"{D}/persons/{r['id']}.json")) if os.path.exists(f"{D}/persons/{r['id']}.json") else {'results': {}} for r in roster}
out = {}; pb = {'singles': {}, 'averages': {}}
for ev in rounds:
    e = ev['id']; ms = {r['id']: sim.build_model(per[r['id']], e, dates) for r in roster if e in r['events']}
    p0 = float(np.mean([m['succ_raw'] for m in ms.values() if m['natt'] > 0]))
    for i, m in ms.items():
        d = {'s': round((m['succ_raw']*m['natt'] + sim.SHRINK_ALPHA*p0)/(m['natt'] + sim.SHRINK_ALPHA), 5)}
        if m['n']:
            g = {}
            for y, q in zip(m['y'], m['w']/m['w'].max()): g.setdefault(round(float(q), 5), []).append(int(round(float(np.exp(y)))))
            d['g'] = [[q, [v[0]] + [v[k]-v[k-1] for k in range(1, len(v))]] for q, v in ((q, sorted(v)) for q, v in sorted(g.items(), reverse=True))]
            d['bw'] = round(float(m['bw']), 6); d['md'] = round(float(m['median']), 1)
        else: print('brak wyników:', i, e)
        out.setdefault(i, {})[e] = d
        for t in pb:
            x = next((x['best'] for x in (per[i].get('rank') or {}).get(t, []) if x['eventId'] == e), None)
            if x: pb[t].setdefault(i, {})[e] = x
dump('models', {'models': out, 'behavior': {k: v for k, v in sim.BEHAVIOR.items() if k in ('clock', 'minx')}, 'safeMargin': sim.SAFE_MARGIN})
dump('roster', roster); dump('groups', groups); dump('rounds', rounds); dump('pbsgl', pb['singles']); dump('pbavg', pb['averages']); dump('schedule', {'start': sched, 'shared': shared, 'groupTimes': [gt[k] for k in sorted(gt)]})
print(len(roster), shared, sched, {e: sorted(set(g.values())) for e, g in groups.items()}, {e: len(g) for e, g in groups.items()})
