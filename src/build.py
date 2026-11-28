import json
d=json.load(open('data.json'))
for p in d['roster']: p.pop('solves',None)
d['icons']=json.load(open('icons.json'))
d['groups']=json.load(open('groups.json'))
d['tb']=json.load(open('../cfl_res/tiebreak.json'))
d['cflrec']=json.load(open('cflrec.json'))
d['pbavg']=json.load(open('pbavg.json'))
dj=json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
mj=open('models.json').read().replace('</','<\\/')
s=open('src.html').read()
out=s.replace('/*DATA*/',dj).replace('/*MODELS*/',mj)
# każda publikacja = nowe losowanie demo (prośba Krzysztofa 28.11); SEED=… python3 build.py wymusza konkretne
import re,os,random
seed=int(os.environ.get('SEED') or random.randint(1000,999999))
out,nsub=re.subn(r'const DEMO_SEED = \d+;', 'const DEMO_SEED = %d;'%seed, out); assert nsub==1
print('DEMO_SEED',seed)
open('cf-live.html','w').write(out); print(len(out))
