from scipy.integrate import trapezoid
from charge400 import *
cases={'ref':base,'tap':Cell(tap=2.5,seed=0,trim=2.735),
       'short':Cell(length=.6,tap=2.5,seed=.073,trim=1.22),
       'short8':Cell(length=.8,tap=2.5,seed=.026,trim=1.87),
       'bank5':Cell(unit=5,tap=2.5,seed=0,trim=1.815),
       'bank6':Cell(unit=6,tap=2.5,seed=0,trim=1.31),
       'mix':Cell(length=.6,unit=5,tap=2.5,seed=.073,trim=.82),
       'mid':Cell(length=.8,unit=5,tap=2.5,seed=.026,trim=1.245)}
def analyze(name,cfg,p,steps,order=2):
    a=orbit(name,cfg,p)
    f=np.geomspace(1.96,196000,steps*5+1)
    v,err=solve(a,f,order=order)
    np.savez_compressed(path(name,p)/f'spec{order}_{steps}',names=a['names'],hz=f,psd=v,res=err)
    print('done',name,p,steps,np.sqrt(trapezoid(v.sum(0)[:steps+1],f[:steps+1]))*1e6,flush=True)
def screen(name):
    try:analyze(name,cases[name],1280,4)
    except Exception as e:print(name,'FAIL',str(e)[-700:],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:list(pool.map(screen,cases))
