"""Paired DC probes. Both stages receive normalized test inputs independently."""
from concurrent.futures import ThreadPoolExecutor
from bridge import run,measure,save,HERE,np
CASES={
    'no_board_C':dict(cp=0),'nominal':{},'large_C':dict(cp=1),
    'together':dict(advance=0),'signal_first':dict(advance=-.012),
    'fast':dict(speed=500),'slow':dict(speed=100),
    'skew':dict(skew_ns=.5),'mismatch':dict(mismatch=.01),
    'dummy25':dict(mismatch=.01,dummy=.25),'dummy50':dict(mismatch=.01,dummy=.5),
    'dummy75':dict(mismatch=.01,dummy=.75),
    'mismatch_skew':dict(mismatch=.01,skew_ns=.5),
    'fine':dict(fine=True),'fine_no_C':dict(cp=0,fine=True),
    'fine_signal_first':dict(fine=True,advance=-.012),
    'low':dict(level=.1),'half':dict(level=.5),'fast_half':dict(speed=500,level=.5),
    'small':dict(width=.5),'wide':dict(width=2),
    'fast_wide':dict(speed=500,width=2),'fast_small':dict(speed=500,width=.5),
    'high_N':dict(n=4000),'low_N':dict(n=1000)}
def signed(job):
    k,polarity=job
    opts=dict(cycles=7,**CASES[k])
    opts['value']=polarity*opts.pop('level',1)
    return measure(run(k+('pos' if polarity==1 else 'neg'),**opts),**opts)

def collect(keys):
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=pool.map(signed,[(key,p) for key in keys for p in (1,-1)])
        rows=[]
        for key in keys:
            opts=CASES[key]
            plus,minus=next(data),next(data)
            q,y,cq,cy=(plus+minus)/2
            g,h,_,_=(plus-minus)/(2*opts.get('level',1))
            r=dict(case=key,N=opts.get('n',2000),speed=opts.get('speed',200),
                level=opts.get('level',1),cp_pF=opts.get('cp',.2),advance_T=opts.get('advance',.012),
                width=opts.get('width',1),skew_ns=opts.get('skew_ns',0),mismatch=opts.get('mismatch',0),
                dummy=opts.get('dummy',0),q_ppm=(g-1)*1e6,y_ppm=(h-1)*1e6,
                q_offset_ppm=q*1e6,y_offset_ppm=y*1e6,q_cm_mVs=cq*1000,y_cm_mVs=cy*1000)
            print(key,*np.round([(g-1)*1e6,(h-1)*1e6,q*1e6,y*1e6,cq*1e3,cy*1e3],3),flush=True)
            rows.append(r)
    return rows
if __name__=='__main__':
    save(HERE/'bridge.csv',collect(list(CASES)))
