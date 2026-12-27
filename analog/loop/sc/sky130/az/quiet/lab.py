"""Single 400 kHz input-AZ cell. All dimensions in um or pF."""
import sys,os,tempfile,subprocess,csv,re,hashlib
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from az import build
from periodic import periodic
from chip import run,NG,control,PDK,mos
F=400000
BASE=dict(comp=2.83)
def write(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def lines(cfg=BASE,p=1024,m=26,steps=4,**test):
    kw={**BASE,**cfg}
    load=kw.pop('load',1)
    pair=kw.pop('pair',32)
    top=kw.pop('ptop',36.64)
    seed=kw.pop('seed',1)
    relax=kw.pop('relax',False)
    refine=kw.pop('refine',False)
    if test:
        a,end=build(**kw,**test,seedcm=bool(seed))
        if relax:a.insert(4,'.option abstol=1e-11 vntol=1e-6')
        if refine:
            a.insert(5,'.option reltol=8e-6 abstol=2e-12 vntol=2e-7')
            end[4]=end[4].rsplit(' ',1)[0]+' 8.33333333333n'
    else:
        a=periodic(m=m,pts=p,steps=steps,**kw)
        end=[]
    for k in 'pm':
        if load!=1:a[a.index(f'Cl{k} o{k} 0 1p')]=f'Cl{k} o{k} 0 {load}p'
        if pair!=32:
            j=next(i for i,s in enumerate(a) if s.startswith('Xin'+k+' '))
            a[j]=mos('in'+k,'n','a'+k,'gate' if k=='p' else 'gm','tail',pair,1)
        if top!=36.64:
            j=next(i for i,s in enumerate(a) if s.startswith('Xtop'+k+' '))
            a[j]=mos('top'+k,'p','b'+k,'ctrl','vdd',top,top/36.64)
    if not seed:a=[s for s in a if not s.startswith('Iseed ')]
    return a+end

def sim(tag,deck,dump=False,fast=True):
    body='\n'.join(deck)
    key=hashlib.sha256((body+str(fast)+str(dump)+str(NG)).encode()).hexdigest()[:12]
    out=ROOT/'runs'/tag
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='llrv-quiet-') as tmp:
        path=Path(tmp)
        (path/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\nset ng_nomodcheck\nset num_threads=1\noption klu\n')
        (path/'test.cir').write_text(body)
        (out/'test.cir').write_text(body)
        env=dict(os.environ,LLRV_BUDGET='1')
        # Explicit flags must win even when launched from a diagnostic shell.
        env.pop('LLRV_FAST',None)
        env.pop('LLRV_DUMP',None)
        if fast:env['LLRV_FAST']='1'
        if dump:env['LLRV_DUMP']='1'
        # The progress stream can interrupt the diagnostic printf halfway through a row.
        with (out/'log').open('w') as f:
            proc=subprocess.run([NG,'-b','test.cir'],cwd=path,env=env,stdout=f,stderr=subprocess.PIPE,timeout=900)
        with (out/'log').open('ab') as f:f.write(b'\n'+proc.stderr)
        msg=(out/'log').read_text(errors='replace')
        if proc.returncode or 'aborted' in msg or 'PSS periodic operating point retained' not in msg or 'cyclostationary' not in msg or 'BUDGET ' not in msg:
            raise RuntimeError(tag+' '+msg[-700:])
        a=np.loadtxt(path/'trace.dat',skiprows=1,ndmin=2)
        np.savetxt(out/'trace',a)
        parts={}
        for hz,name,v in re.findall(r'BUDGET (\S+) (\S+) (\S+)',msg):
            parts.setdefault(name,np.zeros(len(a)))[np.argmin(abs(a[:,0]-float(hz)))]+=float(v)
        np.testing.assert_allclose(sum(parts.values()),a[:,1],rtol=1e-9)
        res=float(re.search('normalized residual ([0-9.eE+-]+)',msg)[1])
        assert res<=1 and np.isfinite(a).all() and (a[:,1]>0).all()
        if dump:
            from fold import decode
            decode(path,out,deck,a)
        np.savez_compressed(out/'native.npz',hz=a[:,0],names=list(parts),psd=list(parts.values()),res=res,key=key)
        print(tag,res,a[-1,2]*1e6,a[-1,1],flush=True)
    return out

if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        tasks=[pool.submit(sim,'native',lines()),pool.submit(sim,'dump',lines(p=1280,m=6,steps=1),True),pool.submit(sim,'reference',lines(m=16,steps=1),False,False)]
        for t in tasks:t.result()
