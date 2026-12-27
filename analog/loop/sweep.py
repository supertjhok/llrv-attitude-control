"""Matched Monte Carlo experiments for a 100 s pilot step, plus a 2 s guard."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import csv
import numpy as np
from loop import Circuit, compile_kernel, HERE

DEG = .1*180/np.pi
SIZES = {1:1000, 2:1000, 5:1000, 10:1000, 20:1000, 50:220, 100:100,
         200:100, 500:22, 1000:10, 2000:10, 5000:2.2, 10000:1}
BOARDS = [('OPA189','OPA189'),('OPA828','OPA828'),('OPA140','OPA140'),
          ('OPA189','OPA828'),('OPA828','OPA189')]
N = 20001
SEED = 17319


def pulses(edges):
    idx = np.flatnonzero(edges[:,1])
    stop = np.r_[edges[:,0],np.nan][idx+1]
    return np.column_stack((edges[idx],stop))


def match(ref, obs, gate=.18):
    """Track local phase by matching same-direction openings, never reusing one."""
    links = np.full(len(ref),-1,int)
    i = j = extra = 0
    phase = 0.
    while i<len(ref) and j<len(obs):
        delta = obs[j,0]-ref[i,0]-phase
        if delta < -gate:
            extra += 1
            j += 1
        elif delta > gate:
            i += 1
        elif ref[i,1]!=obs[j,1]:
            i += 1
            j += 1
            extra += 1
        else:
            links[i] = j
            phase += delta
            i += 1
            j += 1
    if i==len(ref):
        extra += np.count_nonzero(obs[j:,0] < 100+phase)
    return links, extra


def rms(x, axis=None):
    return np.sqrt(np.mean(x*x,axis=axis))


def summarize(ref, runs, key):
    pe = pulses(ref.events)
    pe = pe[pe[:,0]<100]
    err = np.stack([r.trajectory[:N,:2]-ref.trajectory[:N,:2] for r in runs])*DEG
    e = err[:,:,0]
    start, stop = np.full((2,len(runs),len(pe)),np.nan)
    extra, observed, past = [], [], []
    for k,r in enumerate(runs):
        obs = pulses(r.events)
        ix,x = match(pe,obs)
        hit = ix>=0
        start[k,hit] = obs[ix[hit],0]
        stop[k,hit] = obs[ix[hit],2]
        extra.append(x)
        observed.append(np.sum(obs[:,0]<100))
        past.append(np.sum(start[k]>=100))
    opening = 1000*(start-pe[:,0])
    closing = 1000*(stop-pe[:,2])
    closing[:,pe[:,2]>=100] = np.nan
    width = closing-opening
    if np.any(~np.isfinite(opening)):
        raise RuntimeError(f'Unmatched firing in {key}. Inspect the event log before aggregating.')
    last = opening[:,-1]
    trajectory = rms(e,1)
    raw = np.stack([r.trajectory[:N,0] for r in runs])*DEG
    # Remove phase by interpolating onto the reference opening times, only inside overlap.
    aligned = []
    grid = np.arange(N)/200
    for row, observed_t in zip(raw,start):
        interior = (grid>=pe[0,0]) & (grid<=pe[-1,0])
        t = np.interp(grid[interior],pe[:,0],observed_t)
        usable = t<=100
        aligned.append(rms((np.interp(t[usable],grid,row) -
                            ref.trajectory[:N,0][interior][usable]*DEG)))
    stats = dict(**key,n=len(runs),angle_rms_deg=rms(e),rate_rms_deg_s=rms(err[:,:,1]),
        angle_run_p95_deg=np.percentile(trajectory,95),angle_peak_deg=np.max(np.abs(e)),
        first10_rms_deg=rms(e[:,:2001]),last10_rms_deg=rms(e[:,-2001:]),
        aligned_rms_deg=rms(np.array(aligned)),angle_scatter_deg=rms(e.std(axis=0)),
        first_open_ms=opening[:,0].mean(),final_open_ms=last.mean(),
        final_sd_ms=last.std(),final_p05_ms=np.percentile(last,5),final_p95_ms=np.percentile(last,95),
        firing_rms_ms=rms(opening),width_rms_ms=rms(width[:,:-1]),
        openings_min=min(observed),openings_max=max(observed),delayed_past_end=np.mean(past),
        missing=int(np.isnan(start).sum()),extra=sum(extra),peak_V=np.max([r.peaks for r in runs]))
    if stats['peak_V']>10:
        raise RuntimeError(f'Stage voltage outside design window for {key}')
    return stats,(opening,closing,width),err


def save(path, rows):
    with path.open('w', newline='') as f:
        wr = csv.DictWriter(f,fieldnames=rows[0].keys())
        wr.writeheader()
        for row in rows:
            wr.writerow({k:('' if np.isnan(x) else f'{x:.9g}') if isinstance(x,float) else x
                         for k,x in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hz',type=int,default=2000)
    parser.add_argument('--trials',type=int,default=64)
    parser.add_argument('--speeds',type=int,nargs='+',choices=list(SIZES),default=list(SIZES))
    parser.add_argument('--ppm',type=float,default=25.)
    parser.add_argument('--workers',type=int,default=6)
    parser.add_argument('--out',type=Path,default=HERE)
    args=parser.parse_args()
    if args.trials<4 or args.ppm<0:
        parser.error('Choose >=4 trials and nonnegative gain spread.')
    args.out.mkdir(parents=True,exist_ok=True)
    kernel=compile_kernel()
    ref=Circuit(kernel,hz=args.hz,seconds=102).run()
    pe=pulses(ref.events)
    pe=pe[pe[:,0]<100]
    assert len(pe)==230 and pe[-1,2]>=100
    stats, details, history = [], [], []
    with ThreadPoolExecutor(args.workers) as pool:
        for s in args.speeds:
            for summer, integrator in BOARDS:
                c=Circuit(kernel,s,SIZES[s]*1e-9,summer,integrator,hz=args.hz,seconds=102)
                for mode,n in [('nominal',1),('spread',args.trials),('noise',args.trials//2),
                               ('both',args.trials)]:
                    key=dict(S=s,summer=summer,integrator=integrator,C_nF=SIZES[s],
                             solve_s=100/s,mode=mode,hz=args.hz,ppm=args.ppm)
                    runs=list(pool.map(lambda i:c.run(SEED+i,mode,args.ppm),range(n)))
                    row, (op,cl,w),err=summarize(ref,runs,key)
                    stats.append(row)
                    if mode!='both':
                        continue
                    lo,hi=np.percentile(op,[5,95],axis=0)
                    for j,(t,d,end) in enumerate(pe):
                        details.append(dict(S=s,summer=summer,integrator=integrator,
                           firing=j+1,direction=int(d),ref_s=t,ref_off_s=end if end<100 else np.nan,
                           open_ms=op[:,j].mean(),open_sd_ms=op[:,j].std(),p05_ms=lo[j],p95_ms=hi[j],
                           close_ms=cl[:,j].mean(),width_ms=w[:,j].mean(),width_sd_ms=w[:,j].std(),
                           hardware_open_us=1000*op[:,j].mean()/s,
                           beyond_100s=int(np.sum(t+op[:,j]/1000>=100))))
                    if s in (1,5,20,200,1000,10000) and summer==integrator and summer!='OPA140':
                        for j in range(0,N,10):
                            history.append(dict(S=s,amp=summer,t_s=j/200,
                                ref_deg=ref.trajectory[j,0]*DEG,ref_deg_s=ref.trajectory[j,1]*DEG,
                                mean_error_deg=err[:,j,0].mean(),sd_deg=err[:,j,0].std(),
                                mean_rate_error_deg_s=err[:,j,1].mean()))
            print('Finished',s,'x',flush=True)
    save(args.out/'summary.csv',stats)
    save(args.out/'firings.csv',details)
    if history:
        save(args.out/'trajectories.csv',history)


if __name__=='__main__':
    main()
