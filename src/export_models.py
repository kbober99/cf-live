import json, sys, os, numpy as np
M=sys.argv[1]
sys.path.insert(0, M+'/model')
import sim
roster=json.load(open(f'{M}/data/roster.json')); dates=json.load(open(f'{M}/data/comp_dates.json'))
rounds=json.load(open(f'{M}/data/rounds.json'))
persons={}
for r in roster:
    p=f"{M}/data/persons/{r['id']}.json"
    persons[r['id']]=json.load(open(p)) if os.path.exists(p) else {'results':{}}
out={}; tot=0
for ev in rounds:
    e=ev['id']; comp=[r for r in roster if e in r['events']]
    models={r['id']:sim.build_model(persons[r['id']],e,dates) for r in comp}
    p0=float(np.mean([m['succ_raw'] for m in models.values() if m['natt']>0]))
    for i,m in models.items():
        succ=(m['succ_raw']*m['natt']+sim.SHRINK_ALPHA*p0)/(m['natt']+sim.SHRINK_ALPHA)
        d={'s':round(succ,5)}
        if m['n']>0:
            # scal identyczne wartości y (sumując wagi), żeby zmniejszyć plik
            # grupy wg wagi: [waga względna, wartości w cs posortowane i zapisane różnicowo]
            wr=m['w']/m['w'].max(); groups={}
            for y,w in zip(m['y'],wr): groups.setdefault(round(float(w),5),[]).append(int(round(float(np.exp(y)))))
            g=[]
            for w,vals in sorted(groups.items(),reverse=True):
                vals.sort(); g.append([w,[vals[0]]+[vals[k]-vals[k-1] for k in range(1,len(vals))]])
            d['g']=g; d['bw']=round(float(m['bw']),6); d['md']=round(float(m['median']),1)
            tot+=len(m['y'])
        out.setdefault(i,{})[e]=d
beh={k:v for k,v in sim.BEHAVIOR.items()}
s=json.dumps({'models':out,'behavior':beh,'safeMargin':sim.SAFE_MARGIN},separators=(',',':'))
open('models.json','w').write(s); print(len(s), tot)
