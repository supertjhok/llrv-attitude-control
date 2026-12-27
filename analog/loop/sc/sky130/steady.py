"""Check the transfer map after the slow CM sensing network has settled."""
from measure import *
def sample(job):
    name,s,x,n=job
    opts=dict(DESIGNS[name],read=True,cycles=n,f=s*2000,level=0,pre=x)
    t,d,c,z=trace(**opts)
    ti=np.arange(n)+.9
    core=np.interp(ti,t,d)
    read=1.01129*np.interp(ti,t,(z['v(diffp)']-z['v(diffm)'])/.36)
    return [dict(stage=name,S=s,x=x,cycle=i+1,cm=v,state=a,output=b,
                 drift_ppm=1e6*(a/core[i-1]-1) if i>=3 else 0)
            for i,(v,a,b) in enumerate(zip(np.interp(ti,t,c),core,read))]
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        groups=pool.map(sample,[(stage,s,x,192) for s in (200,500) for stage in ['q','y'] for x in (.2,.6,1)])
        write('steady.csv',[r for grp in groups for r in grp])
