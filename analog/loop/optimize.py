"""First-order co-design of Bell pitch stages. See OPTIMIZATION.md."""
import itertools as it
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import csv
import numpy as np
from delay import delays
from derivatives import tangents, LEADS, LABELS
from sweep import SIZES, summarize, N, DEG, save
from loop import Circuit, compile_kernel, HERE, P4
from performance import PARTS, CAPS, CIN

# Characteristic scales for a dimensionless sum of mean square errors.
METRICS=['angle_rms_deg','rate_rms_deg_s','firing_rms_ms','width_rms_ms']
UNITS=np.array([.001,.01,1.,.1])
WEIGHTS={'balanced':[1,1,1,1], 'trajectory':[1,1,.01,.01], 'timing':[.01,.01,1,1]}
TRIMS=np.array(list(it.combinations(range(4),2)))
SEED=28701


def stage_pair(j,s,inverter,integrator,r,c):
    return [(PARTS[inverter],r*(2 if j==0 else 1),r,10e-12),
            (PARTS[integrator],(.4 if j==0 else 1/P4)/(s*c),1e4/c,c)]


def correction(p):
    a,b=delays(p)
    return np.array([a/p[0][1],(b-a)/p[2][1]])


def metrics(traj,t):
    return (traj[:,0],traj[:,1],t[:460:2],t[1:458:2]-t[:458:2])


def gram(columns):
    out=[]
    for vectors in zip(*columns):
        x=np.stack(vectors)
        out.append(x@x.T/x.shape[1])
    return np.array(out)


def anchor(s,k,dual,ref):
    # Local linear prediction around a compensated OPA189 at this speed.
    p=sum((stage_pair(j,s,'OPA189','OPA189',4990,SIZES[s]*1e-9) for j in (0,2)),[])
    c=Circuit(k,s,seconds=102,parts=p,lead=correction(p))
    run=c.run()
    error=metrics(DEG*(run.trajectory[:N,:2]-ref.trajectory[:N,:2]),
                  1000*(run.events[:460,0]-ref.events[:460,0]))
    columns=[error]
    for i,key in enumerate(LEADS):
        # Convert from response per pF of Ci to response per ns of positive group lag.
        factor=-1000/p[2*i][1]
        columns.append(tuple(x*factor for x in metrics(*tangents(c,dual,key))))
    for label in LABELS:
        columns.append(metrics(*tangents(c,dual,label+'.gain')))
    g=gram(columns)
    var=[]
    for j,label in enumerate(LABELS):
        v=[]
        for term in ['Vos','Ib']:
            ts=metrics(*tangents(c,dual,label+'.'+term))
            v.append([np.mean(x*x) for x in ts])
        var.append(v)
    return p,g,np.array(var)


def gain_loss(stage,j):
    amp,ri,rf,cf=stage
    w=2*np.pi*amp.unity*1e6
    if j%2==0:
        return -(1+rf/ri)*10**(-amp.gain/20)
    return -((1+CIN/cf)*10**(-amp.gain/20)+(1/ri+1/rf)/(cf*w))


def pairs(j,s,base,g,v):
    # Hold high-frequency gain ratios fixed and round the feedforward target to 0.1 pF.
    for inv,integ,r in it.product(PARTS,PARTS,(3320,4990,10000,20000)):
        legal=[]
        for cap in reversed(CAPS):
            pair=stage_pair(j,s,inv,integ,r,cap)
            ri=pair[1][1]
            if 1/(1/ri+1/r)>=1999.99 and ri<=4.001e6:
                legal.append(pair)
        for p in legal[:2]:
            a,b=p
            w0,w1=[2*np.pi*x[0].unity*1e6 for x in p]
            delay=delays(p)[0]
            ci=round(delay/a[1]*1e13)*1e-13
            residual=(delay-ci*a[1])*1e9
            # One-sigma contribution from each independent bounded uniform variable.
            spread=np.array([.2e-12*a[2],.2e-12*a[1],
                             .10*(1+a[2]/a[1])/w0,.10*(1+CIN/b[3])/w1])*1e9
            var=g[:,1+j//2,1+j//2]*(spread@spread)/3
            gain=[]
            for n,part in enumerate(p,j):
                amp,ri,rf,cf=part
                ref,r0,f0,_=base[n]
                gain.append((gain_loss(part,n)-gain_loss(base[n],n))/25e-6)
                var+=(v[n,0]*(amp.vos/ref.vos)**2+
                      v[n,1]*(amp.ib/ref.ib*(ri/r0 if n%2 else rf/f0))**2)/3
            yield p,ci,residual,gain,var


def describe(s,p,lead,ppm):
    names=[next(name for name,amp in PARTS.items() if amp==x[0]) for x in p]
    return dict(S=s,bench_s=100/s,**dict(zip(LABELS,names)),
                R10_ohm=p[0][2],R15_ohm=p[2][2],R5_ohm=p[1][1],R1_ohm=p[3][1],
                C5_nF=p[1][3]*1e9,C1_nF=p[3][3]*1e9,
                Ci10_pF=lead[0]*1e12,Ci15_pF=lead[1]*1e12,
                **{l+'_ppm':u for l,u in zip(LABELS,ppm)})


def optimize(s,k,dual,ref):
    base,g,v=anchor(s,k,dual,ref)
    left,right=[list(pairs(j,s,base,g,v)) for j in (0,2)]
    p,q=np.indices((len(left),len(right))).reshape(2,-1)
    x=np.array([[1,l[2],r[2],*l[3],*r[3]] for l,r in it.product(left,right)])
    error=np.array([np.sum((x@m)*x,axis=1) for m in g]).T
    error+=np.stack([l[4] for l in left])[p]+np.stack([r[4] for r in right])[q]
    budget=np.full((len(TRIMS),4),25.)
    budget[np.arange(len(TRIMS))[:,None],TRIMS]=5.
    gain_var=(budget/25)**2@np.diagonal(g,axis1=1,axis2=2)[:,3:].T/3
    shortlisted=[]
    for goal,weights in WEIGHTS.items():
        cost=np.array(weights)/UNITS**2
        best=int(np.argmin(error@cost))
        trim=int(np.argmin(gain_var@cost))
        a,b=left[p[best]],right[q[best]]
        parts=a[0]+b[0]
        lead=np.array([a[1],b[1]])
        predicted=np.sqrt(error[best]+gain_var[trim])
        shortlisted.append((goal,parts,lead,budget[trim],predicted))
    return shortlisted,len(x)*len(TRIMS)


def build(row):
    s=int(row['S'])
    p=sum((stage_pair(j,s,row[LABELS[j]],row[LABELS[j+1]],
              float(row['R'+LABELS[j][1:]+'_ohm']),float(row['C'+LABELS[j+1][1:]+'_nF'])*1e-9)
              for j in (0,2)),[])
    return s,p,np.array([float(row[k])*1e-12 for k in ('Ci10_pF','Ci15_pF')]),np.array(
                         [float(row[l+'_ppm']) for l in LABELS])


def trial(k,s,p,lead,ppm,i,seed=SEED,hz=2000,band=.1,parasitic=.2):
    # Matched random draws between designs. Recompute all matrices after each draw.
    rng=np.random.default_rng(seed+100000+i)
    fw=rng.uniform(1-band,1+band,4)
    caperr=rng.uniform(-parasitic,parasitic,4)*1e-12
    parts=[]
    for j,(amp,ri,rf,cf) in enumerate(p):
        parts.append((replace(amp,unity=amp.unity*fw[j]),ri,rf,cf+(caperr[j//2] if j%2==0 else 0)))
    ci=np.where(lead>0,lead+caperr[2:],0)
    return Circuit(k,s,seconds=102,parts=parts,lead=ci,hz=hz).run(seed+i,'both',ppm=ppm)


def check(k,ref,pool,s,goal,p,lead,ppm,n=64,seed=SEED):
    runs=list(pool.map(lambda i:trial(k,s,p,lead,ppm,i,seed),range(n)))
    row,(op,cl,w),_=summarize(ref,runs,dict(goal=goal,**describe(s,p,lead,ppm)))
    row['final_rms_ms']=np.mean(op[:,-1]**2)**.5
    row['score']=np.sqrt(np.mean((np.array([row[m] for m in METRICS])/UNITS)**2))
    details=[]
    for i in range(230):
        details.append(dict(S=s,goal=goal,firing=i+1,ref_s=ref.events[2*i,0],
                       opening_ms=op[:,i].mean(),opening_sd_ms=op[:,i].std(),
                       opening_rms_ms=np.mean(op[:,i]**2)**.5,width_ms=w[:,i].mean(),
                       width_sd_ms=w[:,i].std()))
    return row,details


def baseline(s):
    name='OPA189' if s<100 else 'OPA828'
    p=sum((stage_pair(j,s,name,name,4990,SIZES[s]*1e-9) for j in (0,2)),[])
    return p,np.zeros(2),np.full(4,25.)


def main():
    k=compile_kernel()
    dual=compile_kernel(True)
    ref=Circuit(k,seconds=102).run()
    plans=[]
    for s in SIZES:
        choices,count=optimize(s,k,dual,ref)
        for goal,p,lead,ppm,pred in choices:
            plans.append(dict(goal=goal,screened=count,**describe(s,p,lead,ppm),
                              **{'pred_'+m:v for m,v in zip(METRICS,pred)}))
        print(s,count,plans[-3],flush=True)
    save(HERE/'designs.csv',plans)
    results,events=[],[]
    with ThreadPoolExecutor(6) as pool:
        for s in SIZES:
            cache={}
            for goal,p,lead,ppm in [('baseline',*baseline(s))]+[
                    (x['goal'],*build(x)[1:]) for x in plans if x['S']==s]:
                key=str(describe(s,p,lead,ppm))
                if key not in cache:
                    cache[key]=check(k,ref,pool,s,goal,p,lead,ppm)
                row,details=cache[key]
                results.append(dict(row,goal=goal))
                events.extend(dict(r,goal=goal) for r in details)
            print('Validated',s,flush=True)
    save(HERE/'tradeoff.csv',results)
    save(HERE/'optimized_firings.csv',events)


if __name__=='__main__':
    main()
