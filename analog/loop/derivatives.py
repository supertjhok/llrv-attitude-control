"""Analytic signal and switching sensitivities for the two pitch experiments."""
from dataclasses import replace
import numpy as np
from loop import Circuit, HERE, SCALE, compile_kernel, response
from performance import system, stages, increment, transition, evaluate, IDEAL
from sweep import DEG, N, SIZES, rms, save, SEED

LABELS = ['A10','A5','A15','A1']
KNOBS = [f'{s}.{p}' for s in LABELS for p in ('Ri','Rf','Cf','A0','fu')]+['Rsum','S']
LEADS = ['A10.Ci','A15.Ci']


def direction(key,j):
    # Log variations of Ri,Rf,Cf,A0,fu. C held fixed when retiming.
    if key=='Rsum' and j in (0,2):
        return 1,1,0,0,0
    if key=='S' and j in (1,3):
        return -1,0,0,0,0
    return [int(key==LABELS[j]+'.'+p) for p in ('Ri','Rf','Cf','A0','fu')]


def perturb(parts,key,eps):
    out=[]
    for j,(amp,ri,rf,cf) in enumerate(parts):
        i,f,c,g,w = np.exp(eps*np.array(direction(key,j)))
        out.append((replace(amp,gain=amp.gain+20*np.log10(g),unity=amp.unity*w),ri*i,rf*f,cf*c))
    return out


def matrices(parts,s,key,closed,lead=(0.,0.)):
    """Model-time matrix and exact log derivative in charge coordinates."""
    from performance import CIN
    a,b,*_=system(parts,100*s,lead)
    if any(lead) and key not in LEADS:
        raise ValueError('For compensated circuits only Ci derivatives are implemented')
    da,db=np.zeros_like(a),np.zeros_like(b)
    for j,(amp,ri,rf,cf) in enumerate(parts):
        i,f,c,g,w=direction(key,j)
        z,y=2*j,2*j+1
        if key in LEADS:
            if j==2*LEADS.index(key):
                # Absolute sensitivity per pF of input compensation capacitance.
                total=cf+CIN+lead[j//2]
                dh=-cf*1e-12/total**2
                dk=(cf+CIN)*1e-12/total**2
                g=(1/ri+1/rf)/cf
                omega=2*np.pi*amp.unity*1e6
                da[z,y]=dh*g
                da[y,y]=-dh*(g+omega)
                if j:
                    da[z,z-2:z]=dk*g
                    da[y,z-2:z]=-dk*(g+omega)
                else:
                    db[z,8]=dk*g
                    db[y,8]=-dk*(g+omega)
            continue
        h=cf/(cf+CIN)
        dh=h*(1-h)*c
        omega=2*np.pi*amp.unity*1e6
        da[z,z]=-(f+c)*a[z,z]
        da[z,y]=(dh*(1/ri+1/rf)-h*i/ri+(1-h)*f/rf)/cf-c*a[z,y]
        if j:
            da[z,z-2:z]=-(i+c)*a[z,z-2:z]
        else:
            db[z,8]=-(i+c)*b[z,8]
        da[y],db[y]=-da[z],-db[z]
        da[y,z:y+1]-=omega*10**(-amp.gain/20)*(w-g)
        da[y,y]-=omega*(dh+h*w)
    a,b,da,db=a/s,b/s,da/s,db/s
    if key=='S':
        da[:8]-=a[:8]
        db-=b
    u,du=b[:,8].copy(),db[:,8].copy()
    if closed:
        a[:8,8],da[:8,8]=1.6*u[:8],1.6*du[:8]
        a[8]=0
        a[8,8]=-20.
        u[:],du[:]=0,0
        u[8]=20.
    return a,u,da,du


def prop(a,t):
    """exp(A*t), preserving slow leakage terms."""
    k,dt=transition(a,t)
    d=increment(a*dt)
    for _ in range(k):
        d=2*d+d@d
    return np.eye(len(a))+d


def linear(parts,s,key):
    # Joint propagation of x, dx/dln(p), commanded voltage and its slope.
    a,u,da,du=matrices(parts,s,key,False)
    m=np.zeros((20,20))
    m[:9,:9]=m[9:18,9:18]=a
    m[9:18,:9]=da
    m[:9,18],m[9:18,18],m[18,19]=u,du,1
    times=[0,.9995,1.0005,1.9995,2.0005,4+1/(200*np.pi)]
    v=[0,0,4,4,0,0]
    x=np.zeros(20)
    for j,t in enumerate(np.diff(times)):
        x[18:]=v[j],(v[j+1]-v[j])/t
        x=prop(m,t)@x
    return x[8],x[17]


def plant_derivative(c,key):
    a,u,da,du=matrices(c.parts,c.speed,key,True,c.lead)
    m=np.zeros((19,19))
    m[:9,:9]=m[9:18,9:18]=a
    m[9:18,:9]=da
    m[:9,18],m[9:18,18]=u,du
    dF=prop(m,1/c.hz)[9:18,:9]
    step=prop(m,1/(512*c.hz))
    x=np.eye(19)[-1]
    dp=np.zeros_like(c.pulse)
    for j in range(512):
        x=step@x
        dp[j+1]=x[9:18]
    return dF,dp


def tangents(c,kernel,key):
    """Derivative at unit fractional gain or one room-temperature data-sheet limit."""
    dg,df=np.zeros(4),np.zeros(9)
    dF,dp=np.zeros_like(c.F),np.zeros_like(c.pulse)
    if key in KNOBS+LEADS:
        dF,dp=plant_derivative(c,key)
    else:
        name,term=key.split('.')
        j=LABELS.index(name)
        if term=='gain':
            dg[j:]=SCALE[j:]*25e-6
        else:
            ix=2*j+['Ib','Vos'].index(term)
            df=c.dcmap[ix]*c.dc[ix]
    def pair(x,dx=0):
        return np.ascontiguousarray(np.stack([x,np.broadcast_to(dx,x.shape)],axis=-1))
    out=np.zeros((c.seconds*200+1,3,2))
    edges=np.zeros((c.seconds*50,2,2))
    n=kernel(c.seconds*c.hz,c.hz,c.hz//200,0,len(edges),
             pair(c.F,dF),pair(c.pulse,dp),c.L,pair(np.zeros(9)),
             pair(np.zeros((c.seconds*200,9)),df),pair(SCALE,dg),out,edges,np.zeros(4))
    assert n>=460
    return out[:N,:2,1]*DEG, edges[:460,0,1]*1000


def finite(c,key,eps):
    """Independent central perturbation, used only as a check."""
    def sample(sign):
        h=sign*eps
        parts=perturb(c.parts,key,h)
        s=c.speed*np.exp(h*(key=='S'))
        a,u,*_=matrices(parts,s,key,True)
        f=prop(a,1/c.hz)
        pulse=response(a,u,1/c.hz)
        out=np.zeros((c.seconds*200+1,3))
        edges=np.zeros((c.seconds*50,2))
        n=c.kernel(c.seconds*c.hz,c.hz,c.hz//200,0,len(edges),np.ascontiguousarray(f),
                   pulse,c.L,np.zeros(9),np.zeros((c.seconds*200,9)),SCALE,out,edges,np.zeros(4))
        assert n>=460
        return edges[:460,0]*1000
    return (sample(1)-sample(-1))/(2*eps)


def main():
    import csv
    kernel,dual=compile_kernel(),compile_kernel(True)
    with (HERE/'summary.csv').open() as fh:
        mc={(int(r['S']),r['summer']):r for r in csv.DictReader(fh)
            if r['mode']=='spread' and r['summer']==r['integrator']}
    lin,local,compare,curves=[],[],[],[]
    for s,name in [(1,'OPA189'),(5,'OPA189'),(20,'OPA189'),(200,'OPA189'),
                   (200,'OPA140'),(200,'OPA828'),(1000,'OPA828')]:
        cap=SIZES[s]*1e-9
        p=stages(s,cap,name,name,10000)
        c=Circuit(kernel,s,cap,name,name,seconds=102)
        key=dict(S=s,amp=name,C_nF=SIZES[s])
        baseline=evaluate(s,cap,name,name)['output_V']
        for knob in KNOBS:
            v,d=linear(p,s,knob)
            np.testing.assert_allclose(v,baseline,atol=2e-10,rtol=0)
            def varied(h):
                return linear(perturb(p,knob,h),s*np.exp(h*(knob=='S')),knob)[0]
            fd=(varied(.0001)-varied(-.0001))/.0002
            lin.append(dict(**key,knob=knob,endpoint_V=v,dV_dlog=d,relative=d/v,
                            check_dV_dlog=fd,difference_V=d-fd))
            np.testing.assert_allclose(d,fd,atol=2e-8,rtol=1e-7)

        static=[f'{j}.{q}' for j in LABELS for q in ['gain','Vos','Ib']]
        Q=np.zeros((N,2))
        V=np.zeros(460)
        sig=np.zeros(229)
        by_pulse={}
        for knob in static+['Rsum','S','A1.Cf','A5.Cf','A10.fu','A15.fu']:
            traj,t=tangents(c,dual,knob)
            fd=np.nan
            if knob in static:
                # Each static perturbation is independently uniform on [-1,+1].
                Q+=traj**2/3
                V+=t**2/3
                sig+=(t[1:458:2]-t[:458:2])**2/3
            if knob in ['S','Rsum','A1.Cf']:
                step=1e-9 if knob=='A1.Cf' else 1e-7
                fd=finite(c,knob,step)[458]
                np.testing.assert_allclose(fd,t[458],atol=.006,rtol=.002)
            unit='25ppm' if knob.endswith('.gain') else ('limit' if knob in static else 'log')
            local.append(dict(**key,knob=knob,unit=unit,angle_rms_deg=rms(traj[:,0]),
                              rate_rms_deg_s=rms(traj[:,1]),first_open_ms=t[0],
                              final_open_ms=t[458],check_final_ms=fd))
            by_pulse[knob]=t[:460:2]
        # Apply the Jacobian to exactly the same component draws as the spread runs.
        draws,observed=[],[]
        nominal=c.run().events[:460:2,0]
        for seed in range(SEED,SEED+64):
            rng=np.random.default_rng(seed)
            off=rng.uniform(-1,1,9)
            gain=rng.uniform(-1,1,4)
            draws.append(np.column_stack((gain,off[1:8:2],off[:8:2])).ravel())
            run=c.run(seed,'spread')
            observed.append(1000*(run.events[:460:2,0]-nominal))
        observed=np.array(observed)
        predicted=np.array(draws)@np.stack([by_pulse[k] for k in static])
        errors=predicted-observed
        row=mc[s,name]
        np.testing.assert_allclose(observed[:,-1].std(),float(row['final_sd_ms']),atol=1e-7)
        compare.append(dict(**key,all_open_rmse_ms=rms(errors),all_open_shift_rms_ms=rms(observed),
                            pred_angle_sd_deg=np.sqrt(Q[:,0].mean()),
                            mc_angle_sd_deg=float(row['angle_scatter_deg']),
                            pred_final_sd_ms=np.sqrt(V[458]),mc_final_sd_ms=float(row['final_sd_ms'])))
        for i in range(230):
            curves.append(dict(**key,firing=i+1,pred_open_sd_ms=np.sqrt(V[2*i]),
                               mc_open_sd_ms=observed[:,i].std(),linearization_rmse_ms=rms(errors[:,i]),
                               pred_width_sd_ms=np.sqrt(sig[i]) if i<229 else np.nan,
                               **{'dt_ms_'+k:v[i] for k,v in by_pulse.items()}))
        print(compare[-1],flush=True)
    save(HERE/'linear_sensitivity.csv',lin)
    save(HERE/'loop_sensitivity.csv',local)
    save(HERE/'variance_check.csv',compare)
    save(HERE/'pulse_sensitivity.csv',curves)


if __name__=='__main__':
    main()
