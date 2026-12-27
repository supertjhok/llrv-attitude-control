"""Perturb external components without editing the vendor models."""
from concurrent.futures import ThreadPoolExecutor
from macro import HERE, WORK, EXE, net, csv, np, re, subprocess, os
from pathlib import Path

def table(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))

TUNED={int(t['S']):(float(t['ci10_pF']),float(t['ci15_pF']))
       for t in table('phase.csv') if t['case']=='tuned' and '_' not in t['name']}
STAGES=['10','5','15','1']
# Each bound is one half range. Strays to ground are one-sided.
LIMITS={'Ri10':.001,'Rf10':.001,'Ri5':.001,'Cf5':.01,'Ri15':.001,'Rf15':.001,'Ri1':.001,'Cf1':.01,
        'Ci10':.2,'Cf10':.2,'Ci15':.2,'Cf15':.2,
        **{'Cs'+k:2. for k in STAGES},**{'Cl'+k:5. for k in STAGES},'Cp5':.4,'Cp1':.4}
def vary(text,delta):
    lines=[]
    for line in text.splitlines():
        k=line.split(' ')[0]
        if k in delta:
            pre,num=line.rsplit(' ',1)
            val=float(num[:-1])*1e-12 if num.endswith('p') else float(num)
            e=delta[k]
            expr=f'{val:.15g}+(1p)*({e})' if k in ['Ci10','Cf10','Ci15','Cf15'] else f'{val:.15g}*(1+({e}))'
            line=pre+' {'+expr+'}'
        if line.startswith('.options'):
            for key,node in [('Cp5','a10 n5'),('Cp1','a15 n1')]:
                if key in delta: lines.append(f'{key} {node} {{1e-18+1p*({delta[key]})}}')
            for j in STAGES:
                for k,node in [('Cs','n'),('Cl','a')]:
                    if k+j in delta:
                        lines.append(f'{k+j} {node+j} 0 {{1e-18+1p*({delta[k+j]})}}')
        lines.append(line)
    return '\n'.join(lines)+'\n'

def batch(name,body):
    text=body.replace('.options ','.options threads=1 ')
    deck=WORK/(name+'.cir')
    out,log=deck.with_suffix('.raw'),deck.with_suffix('.log')
    def success():
        if not (log.exists() and out.exists() and out.stat().st_size>0): return False
        msg=log.read_text(errors='replace').upper()
        return 'TOTAL ELAPSED TIME' in msg and 'ERROR:' not in msg and 'WARNING:' not in msg
    if deck.exists() and deck.read_text()==text and success(): return out
    deck.write_text(text,encoding='ascii')
    proc=subprocess.run([str(EXE),'-b',deck.name],cwd=WORK,timeout=1200,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if proc.returncode or not success():
        raise RuntimeError((name,proc.returncode,log.read_text(errors='replace')[-480:] if log.exists() else 'no log'))
    print(name,flush=True)
    return out

def ac(s):
    # sweep selector -20 through 20. Ground capacitances start at zero.
    d={k:f'{v}*if(sel=={i},1,if(sel=={-i},{0 if k[:2] in ("Cs","Cl","Cp") else -1},0))'
       for i,(k,v) in enumerate(LIMITS.items(),1)}
    body=vary(net(s,None,TUNED[s],ac=True),d)
    body=body.replace('.ac dec 50 .1 100Meg',f'.step param sel -{len(d)} {len(d)} 1\n.ac lin 2 {1.162*s} {20*s}')
    return batch(f'uc_ac{s}ext',body)

def noise(s,key):
    t=net(s,None,TUNED[s],ac=True).split('.save')[0]
    output='rate' if key=='rate' else 'attitude'
    if key=='local':
        t=t.replace('Ri15 a5','Ri15 cmd').replace('Ci15 a5','Ci15 cmd')
    return batch(f'uc_{key}{s}',t+f'.noise V({output}) Vcmd dec 30 .001 100Meg\n.end\n')

def tran(s,key):
    cases={'lead+':{'Ci10':.2},'lead-':{'Ci10':-.2},
           'board':{k:(.2 if k[:2] not in ('Cs','Cl') else v/2) for k,v in list(LIMITS.items())[8:20]},
           'bridge':{'Cp5':.2,'Cp1':.2},
           'untrimmed':{'Cf1':.01,'Ri5':.001},
           'trim':{'Ri1':25e-6},'stray':{'Ci10':.2,'Cl5':5,'Cs10':2,'Cf15':.2,'Ri5':-25e-6,'Ri1':5e-6}}
    t=net(s,None,TUNED[s],limit=250,trip=.02,method='gear').replace('reltol=1e-6','reltol=1e-4')
    if key in ('mean','adjusted'):
        d,targets=mean_board(s,key=='adjusted')
        if min(targets)<=0:
            raise ValueError("Layout needs a lag adjustment. Lead capacitors alone cannot correct it.")
    else:
        d=cases[key]
    return batch(f'uc_tran{s}{key}',vary(t,d))

def mean_board(s,trim):
    # A specific held-out layout example. Parallel strays on each Ri and Cf.
    from macro import values
    _,r,u,c5,c1,_=values(s)
    d={k:.2 for k in ['Ci10','Ci15','Cf10','Cf15','Cp5','Cp1']}
    d.update({k:v/2 for k,v in LIMITS.items() if k[:2] in ('Cs','Cl')})
    d.update(Cf5=.2e-12/c5,Cf1=.2e-12/c1)
    targets=list(TUNED[s])
    if trim:
        for i,(suffix,ratio,rf,ri,integrator) in enumerate([
                ('10',2,r,.4/(s*c5),'5'),('15',1,u,np.pi/(1.8*s*c1),'1')]):
            d['Ri'+integrator]=1/(1+d['Cf'+integrator])-1
            # Cancel expected extra lag. Round physical settings separately.
            dp=.2*(rf-ratio*rf-ri*(1+d['Ri'+integrator]))/(ratio*rf)
            targets[i]=round(targets[i]+dp,1)
            d['Ci'+suffix]+=targets[i]-TUNED[s][i]
    return d,targets

if __name__=='__main__':
    import sys
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[]
        for s in TUNED:
            if 'ac' in sys.argv: jobs.append(pool.submit(ac,s))
            if 'noise' in sys.argv:
                for key in ('rate','local','total'): jobs.append(pool.submit(noise,s,key))
        if 'tran' in sys.argv:
            for key in ('lead+','lead-','stray','board','trim','bridge','untrimmed','mean','adjusted'):
                for s in (200,1000,5000):
                    jobs.append(pool.submit(tran,s,key))
        for j in jobs: j.result()
