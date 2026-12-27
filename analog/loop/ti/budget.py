"""Linearized uncertainty about each retuned TI plant. All differences in model time."""
from propagate import (np,TUNED,LIMITS,ac_slopes,jacobian,replay,delta,metrics,groups,table,
                       design,values,rms,save,HERE,WORK,checked)
from var_spice import STAGES,mean_board
from report import read
from performance import PARTS

KEYS=['angle_deg','rate_deg_s','opening_ms','width_ms','last_ms']
def fmt(v):
    return dict(zip(KEYS,v))

def offsets(hz=4000):
    base=replay(hz)
    out=[]
    for k in (2,6):
        f=np.zeros((102*hz,9))
        f[:,k]=1e-6/hz
        if k==2: f[:,6]=f[:,2]*.5/hz
        out.append((delta(replay(hz,f),base)-delta(replay(hz,-f),base))*.5)
    return np.stack(out)

def project(v,s):
    return v[:4]*[1,1,s*.001,s*.001]

def components(s,ac):
    # Unit inputs below run from -1 to +1 independently. All unlabelled caps
    # are absolute pF. Resistances and the large capacitors use fractional error.
    specs=design(s)
    parts,r,u,c5,c1,ci=values(s)
    gains=[float(specs['A'+k+'_ppm']) for k in STAGES]
    passive={}
    for j,k in enumerate(STAGES):
        ri=ac['Ri'+k]
        other=('Cf' if j%2 else 'Rf')+k
        # Adjust Ri against the measured Rf or integration C, retain trim error.
        ratio=-1 if j%2 else 1
        passive[other]=LIMITS[other]*(ac[other]+ratio*ri)
        passive['trim'+k]=ri*gains[j]*1e-6
    small={k:ac[k]*.2 for k in list(LIMITS)[8:12]}
    # All bridge strays are uniform 0..0.4 pF. Ci and Cf have a separate
    # symmetric manufacturing tolerance of +/-0.2 pF.
    board={k:ac[k]*(v/2 if k[:2] in ('Cl','Cs') else .2) for k,v in list(LIMITS.items())[8:]}
    for k,c in [('Cf5',c5),('Cf1',c1)]: board[k]=ac[k]*.2e-12/c
    # Separate active stress without touching TI's model. Infer the
    # aggregate amplifier lag of each loaded pair by removing Rf Cf.
    row=next(x for x in table('phase.csv') if x['name']==str(s) and x['case']=='bare')
    active=[float(row['qfit_ns'])-r*.01,float(row['extrafit_ns'])-u*.01]
    bw={'rateLag':np.eye(8)[2]*.1*active[0],'angleLag':np.eye(8)[3]*.1*active[1]}
    ground={k:v for k,v in board.items() if k[:2] in ('Cs','Cl')}
    bridges={k:v for k,v in board.items() if k not in ground}
    # Conservative, external offset envelopes, independent of the nominal
    # TI operating point. Express equivalent drives in micro-units/model s.
    off=[]
    for j,(rf,ri,c,scale) in enumerate([(r,2*r,c5,.5),(u,u,c1,np.pi/3.6)]):
        a,b=(PARTS['OPA'+m] for m in parts[2*j:2*j+2])
        drift=scale/(s*c*float(specs['R'+('5' if j==0 else '1')+'_ohm']))
        off.append([a.vos*(1+rf/ri)*drift,a.ib*1e-6*rf*drift,b.vos*drift,b.ib*1e-6*scale/(c*s)])
    return dict(calibration=passive,small_caps=small,bridges=bridges,ground=ground,
                active_lag=bw),np.linalg.norm(off,axis=1)

def check_transients(s,ac,J):
    base=read(WORK/f'ti{s}tuned_250_0.02_102.raw',s)
    cases={'lead+':{'Ci10':.2},'lead-':{'Ci10':-.2},
           'board':{k:v/2 if k[:2] in ('Cl','Cs') else .2 for k,v in list(LIMITS.items())[8:20]},
           'trim':{'Ri1':25e-6},'stray':{'Ci10':.2,'Cl5':5,'Cs10':2,'Cf15':.2,'Ri5':-25e-6,'Ri1':5e-6},
           'bridge':{'Cp5':.2,'Cp1':.2},'untrimmed':{'Cf1':.01,'Ri5':.001}}
    for k in ('mean','adjusted'):
        cases[k]=mean_board(s,k=='adjusted')[0]
    rows=[]
    for k,d in cases.items():
        obs=read(checked('tran'+str(s)+k),s)
        def ordered(r):
            from macro import DEG
            return r[2]*DEG,np.stack([r[0][:460],r[1][:460]],axis=1)
        v=delta(ordered(obs),ordered(base))
        z=sum(ac[j]*x for j,x in d.items())
        pred=project(z,s)@J
        row=dict(S=s,case=k)
        ideal=read(WORK/f'ti{s}ref_250_0.02_102.raw',s)
        row['opening_vs_ideal_ms']=metrics(delta(ordered(obs),ordered(ideal)))[2]
        row['angle_vs_ideal_deg']=metrics(delta(ordered(obs),ordered(ideal)))[0]
        for label,x in [('actual',v),('predicted',pred),('residual',v-pred)]:
            row.update({label+'_'+key:t for key,t in fmt(metrics(x)).items()})
        rows.append(row)
    return rows

def main():
    J=jacobian()
    O=offsets()
    noise=table('ti_noise.csv')
    curves,rows,slopes,tests,byevent=[],[],[],[],[]
    ncurves=table('ti_noise_events.csv')
    for s in sorted(TUNED):
        ac=ac_slopes(s)
        if s in (200,1000,5000): tests.extend(check_transients(s,ac,J))
        gr,off=components(s,ac)
        gross=np.stack([ac[k]*LIMITS[k] for k in list(LIMITS)[:8]])
        gain=np.linalg.norm(gross[:,:2],axis=0)/np.sqrt(3)
        for k,v in ac.items():
            dx=LIMITS[k]
            axis=project(v,s)@J
            slopes.append(dict(S=s,part=k,unit='fraction' if k in list(LIMITS)[:8] else 'pF',
                  step=dx,rate_ppm=v[0],increment_ppm=v[1],rate_ns=v[2],increment_ns=v[3],
                  rate20_ns=v[6],increment20_ns=v[7],**fmt(metrics(axis))))
        variance={}
        def record(k,v):
            variance[k]=v
            rows.append(dict(S=s,source=k,**fmt(metrics(np.sqrt(v)))))
        for k,terms in gr.items():
            cols=np.stack([project(x,s) for x in terms.values()])@J
            record(k,np.sum(cols**2,axis=0)/3)
        record('active_dc',np.sum((O*off[:,None])**2,axis=0)/3)
        mean=sum(project(x,s) for key in ['bridges','ground'] for x in gr[key].values())@J
        common=sum(variance[x] for x in ('calibration','small_caps','ground','active_lag','active_dc'))
        static=common+variance['bridges']
        record('build',static)
        calibrated=variance['calibration']+variance['active_dc']+.05**2*((project(ac['Ci10'],s)@J)**2+
                                                          (project(ac['Ci15'],s)@J)**2)/3
        # Idealized finite trim precision on both complete pair phase errors,
        # with gain calibration retained. Board terms are then absorbed.
        record('phase_trim',calibrated)
        row=next(r for r in noise if int(r['S'])==s and r['hz']=='2000' and r['band_model_Hz']=='200')
        nv=np.array([float(row[k]) for k in KEYS])
        e=metrics(np.sqrt(static))
        b=metrics(mean)
        result=dict(S=s,bench_s=100/s,ci10=TUNED[s][0],ci15=TUNED[s][1],
                    raw_rate_ppm=gain[0],raw_increment_ppm=gain[1],
                    board_bias_ms=b[-1],board_opening_rms_ms=b[2])
        for kind,v in [('build',e),('noise',nv),('combined',np.hypot(e,nv)),
                       ('trimmed',np.hypot(metrics(np.sqrt(calibrated)),nv))]:
            result.update({kind+'_'+key:val for key,val in fmt(v).items()})
        for k,v in variance.items(): result[k+'_opening_ms']=metrics(np.sqrt(v))[2]
        for label,v in [('caps',gr['small_caps']),('pcb',gr['bridges']),('active',gr['active_lag'])]:
            result[label+'_rate_ns']=np.linalg.norm([x[2] for x in v.values()])/np.sqrt(3)
        result['rate_timing_ms_per_pF']=(project(ac['Ci10'],s)@J)[40231]
        result['pcb_mean_rate_ns']=sum(x[2] for x in gr['bridges'].values())
        coeffs=np.stack([v[:4] for terms in gr.values() for v in terms.values()])
        for label,v in [('rate',coeffs[:,2]),('angle',coeffs[:,2]+coeffs[:,3])]:
            lag_sd=np.linalg.norm(v)/np.sqrt(3)
            result[label+'_sd_ns']=lag_sd
            result[label+'_phase_sd_deg']=360*1.162*s*1e-9*lag_sd
        _,targets=mean_board(s,True)
        result.update(mean_ci10_pF=targets[0],mean_ci15_pF=targets[1],
                      mean_phase_trim_feasible=int(min(targets)>0))
        curves.append(result)
        nt=[float(r['sigma_ms']) for r in ncurves if int(r['S'])==s]
        for i,(a,t,n) in enumerate(zip(groups(static)[2],groups(calibrated)[2],nt)):
            byevent.append(dict(S=s,firing=i+1,build_ms=np.sqrt(a),noise_ms=n,
                                combined_ms=np.sqrt(a+n*n),trimmed_ms=np.sqrt(t+n*n),
                                board_bias_ms=groups(mean)[2][i]))
    save(HERE/'uncertainty.csv',curves)
    save(HERE/'sources_of_error.csv',rows)
    save(HERE/'component_slopes.csv',slopes)
    save(HERE/'direct_checks.csv',tests)
    save(HERE/'event_spread.csv',byevent)

if __name__=='__main__':
    main()
