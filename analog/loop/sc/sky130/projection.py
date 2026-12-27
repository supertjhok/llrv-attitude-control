"""Map ngspice retention and offset probes into the nonlinear MIT pilot."""
from cell import ROOT,np,write,csv,size
import sys
sys.path.insert(0,str(ROOT.parent))
from study import solve,assess,reference,kernel,target
from sweep import pulses,match
from concurrent.futures import ThreadPoolExecutor

def data(name):
    with (ROOT/name).open() as f:
        return {r['case']:{k:float(v) for k,v in r.items() if k not in ('case','corner')} for r in csv.DictReader(f)}
def fit(probes,stem):
    # Fractional memory error is even under exchange of the two arms.
    rows=[probes[stem+'_'+i] for i in ('low','mid','high')]
    return np.polynomial.polynomial.polyfit([r['pre']**2 for r in rows],
        [r['retention_ppm']*1e-6 for r in rows],2)
def late_fit(s,key):
    with (ROOT/'steady.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if int(r['S'])==s and r['stage']==key and int(r['cycle'])>142]
    assert len(rows)==150
    x=np.array([float(r['x'])**2 for r in rows])
    return np.polynomial.polynomial.polyfit(x,[float(r['drift_ppm'])*1e-6 for r in rows],2)

def model(s,case):
    probes=data('probes.csv')
    pair=data('pair.csv')
    a,b=[f'{k}_read{s}' for k in 'qy']
    if case in ('no_cds','no_cds_offset'):a=b=f'normal_{s}'
    if case=='no_dummy':a=b=f'cds_{s}'
    params=dict(ramp=True,memory=np.r_[fit(probes,a),fit(probes,b)])
    if case not in ('no_cds','no_cds_offset','no_dummy','early_fit'):
        params['memory']=np.r_[late_fit(s,'q'),late_fit(s,'y')]
    if case=='ideal':params['memory']=np.zeros(6)
    if case in ('no_cds_offset','offset'):
        params.update(bq=2000*(probes[a+'_offset']['increment']-probes[a+'_zero']['increment']),
                      by=2000*(probes[b+'_offset']['increment']-probes[b+'_zero']['increment']))
    if case=='fixed_trim':
        # Same receiving gain in both channels, measured in bipolar rate steps.
        gain=(pair[f'trim{s}']['dq']-pair[f'trimneg{s}']['dq'])/2
        params.update(gq=gain,gy=gain)
    if case=='uncorrected':
        gain=pair[f'read{s}']['dq']
        params.update(gq=gain,gy=gain)
    if case=='gen2_read':
        # Reuse just the fitted aperture and readout response, not the Gen2
        # packet gains. This assumes ideal level conversion at the interface.
        sys.path.insert(0,str(ROOT.parent/'gen2'))
        from system_study import table,fit as fit_pump,SELECTED
        params['pump']=fit_pump(table('chain'),SELECTED[s],s)['pump']
    if case=='residual':
        # Ideal 2-coefficient trim per stage cancelling linear and cubic drift.
        params['memory'][[0,1,3,4]]=0
    return params

def compute(job):
    s,case,i,kw=job
    if case in ('thermal','packet','read'):
        # 2 independently thermalized plate samples, differenced arms.
        kt=1.380649e-23*300.15
        cs=size(4)*1e-15
        packet=np.sqrt(kt*cs)/(2000*cs*.18)
        read=np.sqrt(kt/(2*size(22)*1e-15))/.18
        if case=='packet':read=0
        if case=='read':packet=0
        kw=dict(kw,nq=packet,ny=packet,rq=read,ry=read,seed=15771+i)
    r=assess(2000,points=25013,shift=(i%8)/8,**kw)
    return dict(S=s,case=case,draw=i,phase=(i%8)/8,count=r['openings'],miss=r['miss'],extra=r['extra'],
                rms_us=r['open_ms']*1000,last_us=r['last_ms']*1000,width_us=r['width_ms']*1000,
                angle_deg=r['angle_deg'],rate_deg_s=r['rate_deg_s'])
if __name__=='__main__':
    kernel()
    reference()
    target(25013)
    cases=['ideal','no_cds','no_cds_offset','no_dummy','uncorrected','fixed_trim','calibrated','offset','packet','read','thermal','residual','early_fit','gen2_read']
    rows=[]
    with ThreadPoolExecutor(4) as p:
        for s in (200,500):
            for case in cases:
                kw=model(s,case)
                group=list(p.map(compute,[(s,case,i,kw) for i in range(32 if case in ('thermal','read','packet') else 8)]))
                rows.extend(group)
                print(s,case,round(np.sqrt(np.mean([r['rms_us']**2 for r in group])),2),
                      max(r['miss']+r['extra'] for r in group),min(r['count'] for r in group),flush=True)
    write('projection.csv',rows)
