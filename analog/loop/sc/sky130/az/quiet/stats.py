"""Matched-seed uncertainty and pooled independent transient checks."""
from lab import *
def data(file):
    with (ROOT/file).open() as f:return list(csv.DictReader(f))
if __name__=='__main__':
    tn=data('transient.csv')
    for f in (41600000,102400000):
        for tag in ('original','quiet'):
            v=np.array([[float(r['uV']) for r in tn if r['case']==tag and int(r['Hz'])==f and int(r['seed'])==s] for s in [401,433]])
            assert v.shape==(2,32)
            print(f,tag,np.sqrt(np.mean(np.var(v,axis=1,ddof=1))))
    runs=data('pitch_runs.csv')
    rng=np.random.default_rng(418)
    # Resample paired seed indices within each of the eight phase strata.
    idx=(8*rng.integers(4,size=(10000,4,8))+np.arange(8)).reshape(-1,32)
    rows=[]
    for cal in ['0','1']:
        for field in ('rms_us','angle_deg','width_us'):
            def samples(tag):
                a=[r for r in runs if r['case']==tag and r['calibrated']==cal and r['band']=='full']
                assert [int(r['draw']) for r in a]==list(range(32))
                return np.array([float(r[field])**2 for r in a])
            a,b=samples('base5120'),samples('opt5120')
            change=100*(1-np.sqrt(b[idx].mean(1)/a[idx].mean(1)))
            low,high=np.percentile(change,[2.5,97.5])
            rows.append(dict(calibrated=cal,metric=field,reduction_pct=100*(1-np.sqrt(b.mean()/a.mean())),low_pct=low,high_pct=high))
    write('paired.csv',rows)
