from results import *
from pitch import compute,kernel,reference,target,N
def project(k,mode):
    r=stats(k)
    a=np.polynomial.polynomial.polyfit([.04,.36,1],[r[x]*1e-6 for x in ('low','mid','high')],2)
    gain=1 if mode=='calibrated' else r['gain']
    model=dict(ramp=True,memory=np.tile(a,2),gq=gain,gy=gain)
    data=spectrum(k)
    f,p=data['hz'],data['psd'].sum(0)/.36**2
    response=np.sqrt(F*.5*np.interp(np.fft.rfftfreq(102*N,1/F),f,p,left=0,right=0))
    def once(i):
        samples=np.zeros((102*N,2))
        if mode!='quiet':
            white=np.random.default_rng(1611+i).standard_normal((2,102*N))
            samples=np.fft.irfft(np.fft.rfft(white)*response).T
        return dict(compute((200,k,i,dict(model,samples=samples))),mode=mode)
    with ThreadPoolExecutor(4) as pool:
        runs=list(pool.map(once,range(8 if mode=='quiet' else 32)))
    def rms(col):return np.sqrt(np.mean([r[col]**2 for r in runs]))
    return runs,dict(name=k,mode=mode,draws=len(runs),open_ms=rms('rms_us')/1000,angle_deg=rms('angle_deg'),width_us=rms('width_us'),
                     min_count=min(r['count'] for r in runs),max_count=max(r['count'] for r in runs),
                     unmatched=max(r['miss']+r['extra'] for r in runs))
if __name__=='__main__':
    kernel();reference();target(25013)
    allruns=[];summary=[]
    for k in ('ref',*designs):
        for mode in ['measured','quiet','calibrated']:
            r,s=project(k,mode)
            allruns.extend(r);summary.append(s)
            print(s,flush=True)
    save('draws.csv',allruns)
    save('mission.csv',summary)
