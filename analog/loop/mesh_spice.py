"""Measure LTspice nonuniform stepping, edge localization and matched differences."""
import csv
import os
import subprocess
from pathlib import Path
import numpy as np
from loop import Circuit,compile_kernel,HERE
from compare_spice import RUNS,batch
from optimized_spice import deck
from optimize import build
from sweep import save,rms,DEG


def measure(a):
    t=a['time']*200
    v=a['switched']
    d=np.diff(t)
    i=np.flatnonzero(np.diff(np.rint(v)))[:460]
    h=(np.rint(v[i])+np.rint(v[i+1]))/2
    edge=t[i]+d[i]*(h-v[i])/(v[i+1]-v[i])
    f=a['filt']
    u=(f>.2).astype(int)-(f<-.2).astype(int)
    j=np.flatnonzero(np.diff(u))[:460]
    np.testing.assert_array_equal(u[j+1],np.rint(v[i+1]))
    cross=t[j]+d[j]*(.2*(u[j]+u[j+1])-f[j])/(f[j+1]-f[j])
    return edge,np.rint(v[i+1]),dict(points=len(t),median_us=np.median(d)*1e6,
        p10_us=np.percentile(d,10)*1e6,max_us=d.max()*1e6,
        valve_bracket_max_us=d[i].max()*1e6,valve_bracket_median_us=np.median(d[i])*1e6,
        raw_pickoff_max_us=np.max(abs(t[i+1]-edge))*1e6,
        valve_minus_crossing_max_us=np.max(abs(edge-cross-.04))*1e6)


def setup(k,hz):
    with (HERE/'designs.csv').open() as f:
        s,p,lead,_=build(next(x for x in csv.DictReader(f) if x['goal']=='balanced' and x['S']=='200'))
    templates={}
    traces={}
    for name in ['ideal','lead','bare']:
        ci=lead if name=='lead' else np.full(2,1e-18)
        net=deck(s,p,ci)
        if name=='ideal':
            net=net[:net.index('Epatch')]+"""Gq 0 rate thrust 0 {S*1u}
Cq rate 0 1u IC=0
Gtheta 0 attitude rate 0 {S*1u}
Ctheta attitude 0 1u IC=0
"""+net[net.index('.save'):]
            c=Circuit(k,seconds=102,hz=hz)
        else:
            c=Circuit(k,s,seconds=102,parts=p,lead=ci,hz=hz)
        templates[name]=net
        traces[name]=c.run()
    return templates,traces


GRID=[(500,.2),(250,.2),(125,.2),(1000,.2),(62.5,.2),(500,.02),(125,.02),(62.5,.02)]


def main(grid=GRID):
    exe=Path(os.environ.get('LTSPICE_EXE',Path(os.environ.get('LOCALAPPDATA','.'))/
                            'Programs/ADI/LTspice/LTspice.exe'))
    RUNS.mkdir(exist_ok=True)
    k=compile_kernel()
    mesh=[]
    for hz in [2000,4000,8000,16000,32000]:
        templates,ref=setup(k,hz)
        mesh.append(dict(hz=hz,**{name+'_s':r.events[458,0] for name,r in ref.items()},
                         reduction_ms=(ref['bare'].events[458,0]-ref['lead'].events[458,0])*1e3))
    with (HERE/'mesh_reference.csv').open('w',newline='') as fh:
        writer=csv.DictWriter(fh,fieldnames=mesh[0].keys())
        writer.writeheader()
        writer.writerows(mesh)
    rows=[]
    if (HERE/'mesh.csv').exists():
        with (HERE/'mesh.csv').open() as fh:
            rows=[r for r in csv.DictReader(fh) if (float(r['limit_us']),float(r['trip_us'])) not in grid]
    for limit,trip in grid:
        for name in templates:
            path=RUNS/f'mesh_{name}_{limit}_{trip}.cir'
            text=templates[name].replace('{500u/S}',f'{{{limit}u/S}}').replace('{.2u/S}',f'{{{trip}u/S}}')
            path.write_text(text,encoding='ascii')
            if (limit,trip,name)==(62.5,.02,'lead'):
                (HERE/'precision_200.cir').write_text(text,encoding='ascii')
            try:
                a=batch(exe,path,.51)
            except (subprocess.CalledProcessError,RuntimeError) as e:
                print('Incomplete case',path.name,str(e)[-200:],flush=True)
                continue
            edge,state,stats=measure(a)
            np.testing.assert_array_equal(state,ref[name].events[:460,1])
            err=(edge-ref[name].events[:460,0])*1e6
            x=np.interp(np.arange(20001)/200,a['time']*200,a['attitude'])
            stats.update(last_error_us=err[458],first_error_us=err[0],max_error_us=np.max(abs(err)),
                         attitude_rms_deg=DEG*rms(x-ref[name].trajectory[:20001,0]))
            row=dict(limit_us=limit,trip_us=trip,case=name,**stats)
            rows.append(row)
            save(HERE/'mesh.csv',rows)
            print(limit,trip,name,stats['last_error_us'],stats['valve_minus_crossing_max_us'],flush=True)


if __name__=='__main__':
    main()
