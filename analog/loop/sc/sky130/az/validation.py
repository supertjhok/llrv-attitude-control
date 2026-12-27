"""Matched baseline and held-out intermediate states."""
from tune import *
from pitch import params
def check(s,v,feedback):
    cfg=selected(s)
    row=single((s,'check',dict(cycles=32,seedcm=feedback,pre=v,comp=cfg['comp'] if feedback else 0)))
    coef=params(s,'tuned')['memory'][:3]
    row['fit_ppm']=1e6*np.polynomial.polynomial.polyval(v*v,coef) if feedback else ''
    return row
if __name__=='__main__':
    jobs=[(s,v,v in (.4,.8)) for s in (200,500) for v in (.2,.4,.6,.8,1.)]
    with ThreadPoolExecutor(5) as pool:
        save('validation.csv',list(pool.map(lambda j:check(*j),jobs)))
