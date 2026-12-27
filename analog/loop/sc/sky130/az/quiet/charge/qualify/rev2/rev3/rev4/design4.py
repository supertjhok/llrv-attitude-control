"""SKY130 SC integrator revision 4."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from fast import short,metrics
from hardware import *
from final import cfg,convert
from lab import ROOT,sim
from timegrid import solve
from scipy.integrate import simpson
from hashlib import sha256

def write(name,rows):
    save(D/name,rows)

def periodic(case,p,code=Code()):
    """PSS at zero input, with physical MOS and noisy linearized resistors."""
    from circuit import change,initialize
    a=final.apply(convert(replace(cfg,early=final.early).deck(p=p)))
    if case=='ref':return a
    if case=='clock':return single(a,code=code,fastbank=True,blocks='c')
    if case not in ('settled','final'):raise ValueError(case)
    a=single(a,code=code,fastbank=True,blocks='cbd',linear=False)
    if case=='final':
        a=initialize(change(a,True),1.8,4,4,True)
    else:
        a=linearize(a)
    # Merge ideal zero-volt current probes, which are only used for power.
    a=[l for l in a if not l.startswith(('Vclkrail ','Vregrail ','Vdacrail ','Verr '))]
    for k,x in [('cv','vdd'),('av','vdd'),('dv','vdd'),('gate','gp')]:
        a=[l.replace(' '+k+' ',' '+x+' ').replace(' '+k+' ',' '+x+' ') for l in a]
    if case=='settled':
        a=[l.replace('400000 2e-05 op','400000 1e-05 op') if l.startswith('.pnoise') else l for l in a]
        a.insert(a.index('.control'),'.ic v(op)=.9 v(om)=.9 v(sense)=.9')
    a.insert(a.index('.control'),'.option klu gmin=1e-12')
    return a

def dump(case,p,code=Code()):
    a=periodic(case,p,code)
    tag=('rev2_' if case=='ref' else 'r4_')+sha256(('\n'.join(a)).encode()).hexdigest()[:16]
    path=ROOT/'runs'/tag
    print('run',case,p,tag,flush=True)
    if not all((path/name).exists() for name in ('orbit.npz','native.npz')):
        if case=='ref':
            sim(tag,a,dump=True)
        else:
            from orbit4 import export
            export(case,p,code)
    return path

if __name__=='__main__':
    dump(sys.argv[1],int(sys.argv[2]))
