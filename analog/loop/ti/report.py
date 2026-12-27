"""Summarize complete, uncompressed vendor-model runs using matched ideal references."""
from experiment import *
def complete(path):
    log=path.with_suffix('.log')
    if not path.exists() or not log.exists():
        return False
    text=log.read_text(errors='replace')
    return 'Total elapsed time:' in text and not any(k in text.upper() for k in ('WARNING:', 'ERROR:'))


def read(path,s,stop=102):
    a=raw(path)
    t=a['time']*s
    assert abs(t[-1]-stop)<1e-6
    for k in ('rate','attitude','a10','a15'):
        if k in a:
            assert abs(a[k][0])<1e-3 and np.max(np.abs(a[k]))<12, (path,k)
    assert a['switched'][0]==0
    v=a['switched']
    u=np.rint(v)
    ix=np.flatnonzero(np.diff(u))
    h=(u[ix]+u[ix+1])/2
    edge=t[ix]+np.diff(t)[ix]*(h-v[ix])/(v[ix+1]-v[ix])
    assert np.all(np.abs(np.diff(u)[ix])==1)
    assert 1.14<edge[0]<1.15 and np.all(np.diff(edge[:460])>0),path
    y=np.column_stack([np.interp(np.arange(20001)/200,t,a[col]) for col in ['attitude','rate']])
    return edge,u[ix+1],y,len(t),max(abs(y[:,0]))


def compare(ref,other,s):
    base,states,ideal,*_=ref
    edges,u,y,n,peak=other
    assert len(edges)>=460 and len(base)>=460
    np.testing.assert_array_equal(u[:460],states[:460])
    delta=(edges[:460]-base[:460])*1e3
    opening=delta[::2]
    width=delta[1:458:2]-opening[:-1]
    e=(y-ideal)*DEG
    stats=dict(points=n,openings=int(np.sum(edges[::2]<100)),
               ideal230_s=base[458],actual230_s=edges[458],
               first_ms=opening[0],last_ms=opening[-1],last_bench_us=opening[-1]*1000/s,
               opening_rms_ms=rms(opening),width_rms_ms=rms(width),
               angle_rms_deg=rms(e[:,0]),rate_rms_deg_s=rms(e[:,1]),
               peak_angle_error_deg=max(abs(e[:,0])),offset_1s_deg=e[199,0],
               early_angle_rms_deg=rms(e[:2001,0]),late_angle_rms_deg=rms(e[-2001:,0]))
    return stats,opening,width


def summarize(cases=CASES):
    report,detail=[],[]
    for s,m in cases:
        for step,trip in [(1000,.2),(500,.2),(250,.02),(125,.02)]:
            suffix='' if step==1000 else f'_{step}_{trip}_102'
            rfile=WORK/f'ti{s}ref{suffix}.raw'
            if not complete(rfile): continue
            ref=read(rfile,s)
            for key in ['bare','onepole' if m else 'original','tuned']:
                name='ti'+tag(s,m)+key+suffix
                path=WORK/(name+'.raw')
                if not complete(path):
                    continue
                stats,op,width=compare(ref,read(path,s),s)
                board=tag(s,m)
                desc=dict(name=board,S=s,case=key,limit_us=step,trip_us=trip)
                report.append(dict(**desc,**stats))
                for j,x in enumerate(op):
                    detail.append(dict(**desc,firing=j+1,ref_s=ref[0][2*j],opening_ms=x,
                                       width_ms=width[j] if j<229 else np.nan))
                print(board,key,step,'final, RMS, width, angle',*[f'{stats[k]:.6g}' for k in
                      ['last_ms','opening_rms_ms','width_rms_ms','angle_rms_deg']])
    if report:
        save(HERE/'closed_loop.csv',report)
        save(HERE/'events.csv',detail)
    return report


if __name__=='__main__':
    summarize()
