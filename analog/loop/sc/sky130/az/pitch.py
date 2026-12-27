"""Conditional 100 model second projections using native folded spectra."""
from bench import *
from projection import compute,reference,kernel,target,model

N=2000
def rows(file,s):
    with (HERE/file).open() as stream:
        return [r for r in csv.DictReader(stream) if int(r['S'])==s]

def spectrum(s,mode,m):
    file='refined.csv' if mode=='tuned' else 'noise.csv'
    a=[(float(r['Hz']),float(r['V2_Hz'])) for r in rows(file,s)
       if r['mode']==mode and int(r['M'])==m]
    hz,psd=np.array(a).T
    assert np.all(np.diff(hz)>0) and np.all(psd>0)
    # Convert differential volts to normalized coordinates.
    return hz,psd*((1.01129 if mode=='old' else 1)/.36)**2

def synth(s,mode,m,seed,n=N):
    # Unit variance real white noise has one-sided PSD 2/fs. Scale its
    # complex amplitudes, preserving Hermitian symmetry and the measured band.
    f,p=spectrum(s,mode,m)
    fs=s*N
    size=102*n
    grid=np.fft.rfftfreq(size,1/fs)
    response=np.sqrt(fs/2*np.interp(grid,f,p,left=0,right=0))
    white=np.random.default_rng(seed).standard_normal((2,size))
    return np.fft.irfft(np.fft.rfft(white)*response,n=size).T

def params(s,case):
    if case=='old':return model(s,'calibrated')
    if case=='ideal':return dict(memory=np.zeros(6),ramp=True)
    raw=case=='raw'
    rs=[r for r in rows('validation.csv' if raw else 'tuned.csv',s)
        if (not raw or float(r['comp'])==0) and int(r['fine'])==int(case=='fine')]
    hold=[(float(r['pre'])**2,float(r['late_ppm'])*1e-6) for r in rs if float(r['pre'])]
    coeff=np.polynomial.polynomial.polyfit(*np.array(hold).T,2)
    kw=dict(memory=np.tile(coeff,2),ramp=True)
    slopes={(int(r['drive']),float(r['vos_mV'])):float(r['gain_or_bias']) for r in rs if not float(r['pre'])}
    if case=='gain':kw.update(gq=(slopes[1,0]-slopes[-1,0])/2,gy=(slopes[1,0]-slopes[-1,0])/2)
    if case=='offset':kw.update(bq=slopes[0,1]-slopes[0,0],by=slopes[0,1]-slopes[0,0])
    return kw

def evaluate(j):
    s,case,m,i=j
    data=params(s,case)
    samples=synth(s,'old' if case=='old' else 'tuned',m,1611+i) if m else np.zeros((102*N,2))
    result=compute((s,case,i,dict(data,samples=samples)))
    return dict(result,M=m)
if __name__=='__main__':
    kernel()
    reference()
    target(25013)
    runs=[]
    summary=[]
    with ThreadPoolExecutor(3) as pool:
        for s in (200,500):
            for case in ('ideal','raw','gain','offset','old','tuned','fine'):
                orders={'old':[0,16,26],'tuned':[0,16,26],'gain':[0,26],'fine':[0,26]}
                for m in orders.get(case,[0]):
                    group=list(pool.map(evaluate,[(s,case,m,i) for i in range(32 if m else 8)]))
                    runs.extend(group)
                    def rms(k):return np.sqrt(np.mean([r[k]**2 for r in group]))
                    summary.append(dict(S=s,mode=case,M=m,runs=len(group),open_us=rms('rms_us'),angle_deg=rms('angle_deg'),
                        width_us=rms('width_us'),min_count=min(r['count'] for r in group),max_count=max(r['count'] for r in group),
                        max_unmatched=max(r['miss']+r['extra'] for r in group)))
                    print(s,case,m,round(rms('rms_us'),2),flush=True)
    save('ensemble.csv',runs)
    save('summary.csv',summary)
