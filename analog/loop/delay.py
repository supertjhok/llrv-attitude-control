"""Separate a transport lag from the accumulated timing of a relay oscillator."""
import numpy as np
from loop import Circuit, compile_kernel, HERE, SCALE, P4, response
from performance import CIN, PARTS
from derivatives import prop
from sweep import SIZES, save, rms, DEG, N, pulses


def delays(parts):
    # First moment at DC for summers. For integrators remove the slow pole first.
    lag=[]
    for j,(amp,ri,rf,cf) in enumerate(parts):
        inv=10**(-amp.gain/20)
        w=2*np.pi*amp.unity*1e6
        b0=1/rf+(1/ri+1/rf)*inv
        b1=cf+(1/ri+1/rf)/w+(cf+CIN)*inv
        b2=(cf+CIN)/w
        lag.append(2*b2/(b1+np.sqrt(b1*b1-4*b0*b2)) if j%2 else b1/b0)
    return sum(lag[:2]),sum(lag)


def reduced(c,mode):
    # Independent realization of the rational stage transfer functions in model time.
    # x is output voltage. Second state is its derivative times a characteristic time.
    a=np.zeros((9,9))
    s=c.speed
    for j,(amp,ri,rf,cf) in enumerate(c.parts):
        inv=10**(-amp.gain/20) if mode=='full' else 0.
        tau=0 if mode=='RC' else 1/(2*np.pi*amp.unity*1e6)
        if mode=='GBW' and j%2==0:
            cf=0
        gf=1/rf if j%2==0 or mode=='full' else 0.
        b0=gf+(1/ri+gf)*inv
        b1=(cf+(1/ri+gf)*tau+(cf+CIN)*inv)*s
        b2=(cf+CIN)*tau*s*s
        z=2*j
        prev=z-2 if j else 8
        drive=-(1. if j else 1.6)/ri
        if b2:
            scale=b2/b1
            a[z,z+1]=1/scale
            a[z+1,z],a[z+1,z+1],a[z+1,prev]=-b0/b1,-1/scale,drive/b1
        else:
            a[z,z],a[z,prev]=-b0/b1,drive/b1
    u=np.zeros(9)
    a[8,8],u[8]=-20.,20.
    # Simulator sums the two slots. Change coordinates to (x - scaled derivative, scaled derivative).
    transform=np.eye(9)
    for i in range(0,8,2):
        transform[i,i+1]=-1
    a=transform@a@np.linalg.inv(transform)
    f=prop(a,1/c.hz)
    step=response(a,u,1/c.hz)
    edges=np.empty((5000,2))
    n=c.kernel(c.seconds*c.hz,c.hz,c.hz//200,0,len(edges),np.ascontiguousarray(f),step,c.L,
               np.zeros(9),np.zeros((c.seconds*200,9)),SCALE,np.zeros((c.seconds*200+1,3)),edges,np.zeros(4))
    assert n>=460
    return edges[:460:2,0]


def main():
    k=compile_kernel()
    ref=Circuit(k,seconds=102).run()
    dummy=Circuit(compile_kernel(delayed=True),seconds=102)
    base=ref.events[:460:2,0]
    data=[]
    for name in ('OPA189','OPA828'):
        for rf in (20000,4990):
            for s,cap in SIZES.items():
                c=Circuit(k,s,cap*1e-9,name,name,seconds=102,feedback=rf)
                r=c.run()
                lagq,lagt=delays(c.parts)
                dummy.L.flat[:2]=np.array([lagq,lagt])*s*c.hz
                pure=dummy.run()
                # Same physical delays at EVERY speed, no timing curve fit.
                tw=1/(2*np.pi*PARTS[name].unity*1e6)
                fixed=np.array([rf*10e-12+2.5*tw,2*rf*10e-12+5.5*tw])
                dummy.L.flat[:2]=fixed*s*c.hz
                fixed_shift=(dummy.run().events[:460:2,0]-base)*1000
                openings=r.events[:460:2,0]
                delta=(openings-base)*1000
                shift=(pure.events[:460:2,0]-base)*1000
                variants={m:(reduced(c,m)-base)*1000 for m in ('full','RC','GBW','both')}
                assert np.max(abs(variants['full']-delta))<.01
                data.append(dict(amp=name,R_ohm=rf,S=s,lag_q_ns=lagq*1e9,lag_theta_ns=lagt*1e9,
                    first_ms=delta[0],last_ms=delta[-1],hardware_final_us=delta[-1]*1000/s,
                    slope_us_per_opening=np.polyfit(np.arange(30,230),delta[30:],1)[0]*1000,
                    pure_delay_ms=shift[-1],delay_residual_ms=rms(delta-shift),
                    fixed_rate_ns=fixed[0]*1e9,fixed_angle_ns=fixed[1]*1e9,
                    constant_lag_ms=fixed_shift[-1],constant_lag_residual_ms=rms(delta-fixed_shift),
                    rc_only_ms=variants['RC'][-1],gbw_only_ms=variants['GBW'][-1],
                    combined_ms=variants['both'][-1],direct_check_ms=max(abs(variants['full']-delta)),
                    fixed_output_residual_ms=delta.std(),mean_delay_ms=delta.mean()))
    save(HERE/'delay.csv',data)


if __name__=='__main__':
    main()
