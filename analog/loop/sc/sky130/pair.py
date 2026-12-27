"""Two matched SKY130 cores clocked a half-period apart."""
from scipy.integrate import trapezoid
import re
from measure import *
def pair(f=400e3,cycles=14,level=1,kind='trim',vos=0,fine=False,corner='tt',load=0,read=False,buf=1,variant='equiv'):
    lines=head(corner,27,fine)+[f'.param T={1/f:.14g}',f'Vup up vc {level*SCALE}',f'Vum um vc {-level*SCALE}']
    for k in ['q','y']:
        design=DESIGNS[k if kind=='trim' else kind]
        one=cell(**design,vos=vos,f=f,fine=fine,read=read,variant=variant)
        lines.append(f'.subckt stage{k} vdd vc vinp vinm op om ctrl'+(' diffp diffm' if read else ''))
        for line in one[one.index('Vcm vc 0 .9')+1:one.index('.control')]:
            if line.startswith(('.param','Vvin','.option')):continue
            if k=='y' and 'PULSE(' in line:
                line=line.replace('*T-0.5n','*T+0.5*T-0.5n')
            lines.append(line)
        lines.append('.ends')
        if load:
            for side in 'pm':lines.append(f'Cload{k}{side} {k}{side} 0 {load}p')
    extra=[]
    if variant!='equiv':lines.append('.option sparse')
    if read:
        lines+=['Xq vdd vc up um qp qm cq dqp dqm stageq',
                'Xy vdd vc iqm_p iqm_m yp ym cy dyp dym stagey',
                f'Ereadp iqm_p vc dqp dqm {buf/2}',f'Ereadm iqm_m vc dqm dqp {buf/2}']
        extra=['v(dqp)','v(dqm)','v(dyp)','v(dym)']
    else:lines+=['Xq vdd vc up um qp qm cq stageq','Xy vdd vc qp qm yp ym cy stagey']
    lines+=control(f'tran {1/f/100:.12g} {(cycles+.48)/f:.12g} 0 {1/f/(300 if fine else 100):.12g}',
                   ['v(qp)','v(qm)','v(yp)','v(ym)','v(cq)','v(cy)','i(Vsup)']+extra)
    return lines

def probe(opts):
    z=run(pair(**opts),'pair')
    t=z['time']*opts.get('f',4e5)
    cycles=opts.get('cycles',14)
    assert abs(t[-1]-cycles-.48)<1e-5
    i=np.arange(cycles)
    result={}
    for k,d in [('q',.9),('y',1.4)]:
        p,m=z[f'v({k}p)'],z[f'v({k}m)']
        if opts.get('read'):
            p,m=z[f'v(d{k}p)'],z[f'v(d{k}m)']
        result[k]=np.interp(i+d,t,(p-m)/(2*SCALE))*opts.get('buf',1)
        result[k+'cm']=np.interp(i+d,t,(p+m)/2)
    use=(t>=3)&(t<cycles)
    result['power']=-1.8e6*trapezoid(z['i(Vsup)'][use],t[use])/(t[use][-1]-t[use][0])
    return result

def measure(job):
    key,opts=job
    p=probe(opts)
    q,y=p['q'],p['y']
    k=np.arange(4,len(q))
    print(key,np.round(q[-1]*2000,6),np.round(y[-1]*4e6,4),p['power'],flush=True)
    return dict(case=key,power_uW=p['power'],last_rate=q[-1],last_angle=y[-1],
        dq=np.mean(np.diff(q)[3:])*2000,dy_error=np.mean(np.diff(y)[3:]*2000-q[k]),
        cm_rate_V=p['qcm'][-1],cm_angle_V=p['ycm'][-1])

def selected(s):
    return dict(f=s*2000,read=True,buf=1.01129)
def jobs():
    for s in [200,500]:
        for key,kw in [('trim',{}),('trimfine',dict(fine=True)),('trimoff',dict(level=0,vos=.001)),
                       ('trimneg',dict(level=-1)),('trimss',dict(corner='ss')),('trimff',dict(corner='ff'))]:
            yield key+str(s),dict(selected(s),**kw)
        for key,kw in [('step',{}),('reverse',dict(level=-1)),('offset',dict(level=0,vos=.001)),
                       ('read',dict(read=True)),('read_offset',dict(read=True,level=0,vos=.001)),
                       ('fine',dict(fine=True)),('load',dict(load=1)),('normal',dict(kind='normal')),
                       ('cds',dict(kind='cds'))]:
            yield key+str(s),dict(f=s*2000,**kw)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p:
        write('pair.csv',list(p.map(measure,jobs())))
