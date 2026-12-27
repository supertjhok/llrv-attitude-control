from az import *
from chip import write
def save(name,rows):
    write('az/'+name,rows)

def design(s,mode='trim'):
    return dict(speed=s,comp=({200:2.69,500:3.32}[s] if mode=='trim' else 0),early=0 if s==200 else -.018)

def single(job):
    s,mode,kw=job
    opts=design(s,mode)
    opts.update(kw)
    t,x,z=capture(**opts)
    n=kw['cycles']
    i=np.arange(n)+.9
    cm=np.interp(i,t,(z['v(op)']+z['v(om)'])/2)
    d=np.interp(i,t,x)
    a=np.diff(d)
    b=a[-min(32,n//2):]
    pre=kw.get('pre',0)
    row=dict(S=s,mode=mode,comp=opts['comp'],n=n,pre=pre,drive=kw.get('level',0),vos_mV=1e3*kw.get('vos',0),
        corner=kw.get('corner','tt'),fine=int(kw.get('fine',False)),cm=cm[-1],last=d[-1],
        gain_or_bias=2000*b.mean(),early_ppm=1e6*np.mean(a[3:8])/pre if pre else 0,
        late_ppm=1e6*np.mean(b/d[-len(b)-1:-1]) if pre else 0)
    print(s,mode,kw,round(row['late_ppm'],5) if pre else round(row['gain_or_bias'],8),flush=True)
    return row

def jobs():
    for mode in ('trim','raw'):
        for s in (200,500):
            for v in (.2,.6,1):
                yield s,mode,dict(pre=v,cycles=32 if (s,mode,v)==(500,'raw',1) else 128)
    for s in (200,500):
        for v in (.2,.6,1):
            yield s,'warm',dict(comp=design(s)['comp'],pre=v,cycles=32,seedcm=True)
    for s in (200,500):
        for kw in [dict(level=1),dict(level=-1),dict(vos=.001),dict(level=0),dict(pre=1,fine=True),dict(pre=.2,fine=True),dict(pre=1,corner='ss'),dict(pre=1,corner='ff')]:
            yield s,'trim',dict(cycles=32,**kw)
if __name__=='__main__':
    with ThreadPoolExecutor(8) as pool:
        save('cells.csv',list(pool.map(single,jobs())))
