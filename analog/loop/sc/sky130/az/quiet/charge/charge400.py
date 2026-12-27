"""Charge-noise experiments at 400 kHz on the input-AZ cell."""
from pathlib import Path
import sys, csv
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
from dataclasses import dataclass,replace,asdict
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from lab import lines,sim,run,ROOT,mos,PDK,F,control
from cell import mim,size
from budget import group
from timegrid import solve

@dataclass(frozen=True)
class Cell:
    length:float=1.0
    unit:float=4
    tap:float=4
    trim:float=2.8
    load:float=10
    sw:float=2.2
    seed:float=1
    early:float=0
    @property
    def cf(self):return 2000*size(self.unit)
    @property
    def mid(self):return size(self.tap)**2/(self.cf*self.trim*1e-6)-2*size(self.tap)
    @property
    def width(self):return .025+(np.sqrt(.76**2+8*self.mid)-.76)/4
    @property
    def area(self):
        # 4 halves. Averaging and output caps at 2 fF/um^2. No routing.
        return 4e-6*(2001*self.unit**2+56**2+2*self.tap**2+self.width**2+500*(self.load+2))
    def deck(self,p=1280,refine=False,**kw):
        # unit sets both the #2000 feedback bank and the single input sampler.
        a=lines(dict(cz=56,sw=self.sw,load=self.load,comp=self.trim,unit=self.unit,relax=True,seed=self.seed,refine=refine,early=self.early),
                p=p,m=6,steps=1,**kw)
        if refine and refine>1:
            j=next(i for i,s in enumerate(a) if s.startswith('tran '))
            a[j]=a[j].rsplit(' ',1)[0]+f' {1/F/refine:.14g}'
        if self.seed and self.seed!=1:
            i=next(i for i,s in enumerate(a) if s.startswith('Iseed '))
            a[i]=a[i].replace(' 1u ',f' {self.seed}u ')
        for k in 'pm':
            def change(key,line):
                idx=next(i for i,s in enumerate(a) if s.startswith(key+' '))
                a[idx]=line
            if self.length!=1:
                change('Xin'+k,mos('in'+k,'n','a'+k,'gate' if k=='p' else 'gm','tail',32*self.length,self.length))
            for name,x,y,w in [('pick','tap'+k,'mid'+k,self.tap),('inj','mid'+k,'bot'+k,self.tap),('load','mid'+k,'vc',self.width)]:
                change('Xcap'+name+k,mim(name+k,x,y,w))
        return a
def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
def tag(name,p):return f'charge_{name}_{p}'
def path(name,p):return ROOT/'runs'/tag(name,p)
def orbit(name,cfg,p):
    a=cfg.deck(p)
    out=path(name,p)
    if not ((out/'orbit.npz').exists() and (out/'test.cir').read_text()=='\n'.join(a)):
        sim(tag(name,p),a,dump=True)
    with np.load(out/'orbit.npz') as z:return dict(z)
def transient(cfg,n=12,**kw):
    deck=cfg.deck(cycles=n,**kw)
    z=run(deck,'lf')
    t=z['time']*F
    assert abs(t[-1]-n-.02)<1e-5
    x=(z['v(op)']-z['v(om)'])/.36
    cm=(z['v(op)']+z['v(om)'])/2
    return t,x,cm,z
base=Cell()
start={
    'ref':base,'tap':Cell(tap=2.5),'pair8':Cell(length=.8),'pair6':Cell(length=.6),
    'short':Cell(length=.6,tap=2.5),'short8':Cell(length=.8,tap=2.5),
    'bank5':Cell(unit=5,tap=2.5),'bank6':Cell(unit=6,tap=2.5),
    'mix':Cell(length=.6,unit=5,tap=2.5),'mid':Cell(length=.8,unit=5,tap=2.5),
}
def dc(job):
    name,cfg=job
    try:
        t,x,c,z=transient(cfg,pre=.2)
        d=np.interp(np.arange(12)+.90,t,x)
        drift=1e6*np.mean(np.diff(d)[5:]/d[5:-1])
        print(name,'drift',round(drift,4),'cm',c[-1],flush=True)
        return dict(name=name,drift=drift,cm=c[-1],area=cfg.area,**asdict(cfg))
    except Exception as e:print('FAIL',name,str(e)[-240:],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        rows=[r for r in pool.map(dc,start.items()) if r]
    save('initial.csv',rows)
