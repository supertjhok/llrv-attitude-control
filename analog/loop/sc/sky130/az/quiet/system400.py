"""Matched, band-limited pitch projections. Both cells read at 0.90 T."""
from budget import *
from pitch import params,compute,reference,kernel,target,N
def parameters(k):
    if k=='base5120':return params(200,'tuned')
    with (ROOT/'holds.csv').open() as f:
        a=[(float(r['value'])**2,float(r['result'])*1e-6) for r in csv.DictReader(f)
            if r['kind']=='pre' and r['case']=='nominal' and float(r['value']) in (.2,.6,1)]
    return dict(memory=np.tile(np.polynomial.polynomial.polyfit(*np.array(a).T,2),2),ramp=True)
def groupcase(k,mode,calibrated=True):
    kw=parameters(k)
    if not calibrated:
        if k=='base5120':kw=params(200,'gain')
        else:
            with (ROOT/'holds.csv').open() as f:
                gain=sum(float(r['value'])*float(r['result']) for r in csv.DictReader(f) if r['kind']=='level')/2
            kw.update(gq=gain,gy=gain)
    if mode!='quiet':
        d=load(k,mode)
        f,p=d['hz'],d['psd'].sum(axis=0)/.36**2
        fs=F
        grid=np.fft.rfftfreq(102*N,1/fs)
        response=np.sqrt(fs*.5*np.interp(grid,f,p,left=0,right=0))
    def once(i):
        samples=np.zeros((102*N,2))
        if mode!='quiet':
            white=np.random.default_rng(1611+i).standard_normal((2,102*N))
            samples=np.fft.irfft(np.fft.rfft(white)*response).T
        return dict(compute((200,k,i,dict(kw,samples=samples))),band=mode,calibrated=int(calibrated))
    with ThreadPoolExecutor(4) as pool:
        runs=list(pool.map(once,range(8 if mode=='quiet' else 32)))
    def rms(col):return np.sqrt(np.mean([r[col]**2 for r in runs]))
    return runs,dict(case=k,band=mode,calibrated=int(calibrated),count=len(runs),open_ms=rms('rms_us')/1000,angle_deg=rms('angle_deg'),width_us=rms('width_us'),
                     min_count=min(r['count'] for r in runs),max_count=max(r['count'] for r in runs),
                     unmatched=max(r['miss']+r['extra'] for r in runs))
if __name__=='__main__':
    kernel();reference();target(25013)
    allruns=[];summary=[]
    for band,cal in [('quiet',True),('bdf2_16',True),('full',True),('quiet',False),('full',False)]:
        for k in ['base5120','opt5120']:
            r,s=groupcase(k,band,cal)
            allruns.extend(r)
            summary.append(s)
            print(s,flush=True)
    write('pitch_runs.csv',allruns)
    write('pitch_summary.csv',summary)
