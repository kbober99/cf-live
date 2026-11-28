import json,sys,os
M=sys.argv[1]
roster=json.load(open(f'{M}/data/roster.json'))
dates=json.load(open(f'{M}/data/comp_dates.json'))
st=json.load(open(f'{M}/gc/standings.json'))
rounds=json.load(open(f'{M}/data/rounds.json'))
EV=['333','222','444','333bf','333oh','clock','minx','pyram','skewb']
demo=[]
for r in roster:
    p=f"{M}/data/persons/{r['id']}.json"
    sol={}
    if os.path.exists(p):
        d=json.load(open(p)); res=d.get('results') or {}
        comps=sorted([c for c in res if dates.get(c,'')>='2025-01-01'], key=lambda c:dates.get(c,''), reverse=True)
        for e in r['events']:
            s=[]
            for c in comps:
                for rr in res[c].get(e,[]):
                    s += [x for x in rr.get('solves',[]) if x!=0]
                if len(s)>=24: break
            if s: sol[e]=s[:24]
    demo.append({'id':r['id'],'name':r['name'],'events':r['events'],'reserve':r.get('reserve',False),'solves':sol})
out={'standings':st,'roster':demo,'rounds':rounds}
s=json.dumps(out,ensure_ascii=False,separators=(',',':'))
open('data.json','w').write(s); print(len(s))
print(sum(1 for d in demo if not d['solves']), [d['name'] for d in demo if not d['solves']])
