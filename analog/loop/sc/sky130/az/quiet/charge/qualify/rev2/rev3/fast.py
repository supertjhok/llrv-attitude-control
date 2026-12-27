"""Paired short sequence for the larger transistor-level benches."""
from scipy.integrate import trapezoid
from measure import *
from calibrate import level_deck
from models import spice
import re

def short(deck):
    a=deck.copy()
    for j,l in enumerate(a):
        if l.startswith(('Vvin','Vpre')):
            h,p=l.split('PWL(')
            v=p[:-1].split()[1::2]
            t=[0,1,1.05,4,4.05,7,7.05] if l.startswith('Vvin') else [0,7.63,7.80,12.63,12.8]
            a[j]=h+'PWL('+' '.join(f'{x/F:.12g} {y}' for x,y in zip(t,v))+')'
        if l.startswith('tran '):
            z=l.split()
            z[2]=str(17.02/F)
            a[j]=' '.join(z)
    return a

def result(job):
    opt=job.copy()
    point=opt.pop('point',tt)
    c,v,temp,par=point
    seed=opt.pop('seed',1)
    code=opt.pop('code',Code())
    amp=opt.pop('amp',1)
    holdlevel=opt.pop('holdlevel',1)
    steps=opt.pop('steps',200)
    mode=opt.pop('mode',True)
    ref=opt.pop('ref',False)
    start=perf_counter()
    row=dict(corner=c,V=v,C=temp,par=par,seed=seed,bank=code.bank,dac=code.dac,steps=steps,
             wire=opt.get('wire',35),mode=mode,ref=ref,reduced=False,status='ok')
    try:
        if ref:
            d=opt.pop('design',final)
            a=level_deck(d,amp,holdlevel,bench(c,v,temp,par,seed,steps,mode,d.early))
        else:
            a=experiment(point,seed,code,steps,amp,holdlevel,mode,**opt)
        msg,z=spice(short(a),seed,timeout=540)
        t=z[:,0]*F
        if t[-1]<17:raise ValueError('incomplete')
        x=(z[:,1]-z[:,2])/.36
        y=np.interp(np.arange(17)+.9,t,x)
        pos,neg=np.diff(y[1:4]).mean(),np.diff(y[4:7]).mean()
        plus,minus=np.diff(y[9:12]).mean(),np.diff(y[14:17]).mean()
        d=(y[9:11].mean()-y[14:16].mean())/2
        if not (amp>0 and abs(d)>.5*holdlevel>0):raise ValueError("invalid level or span")
        slope=.5*(plus-minus)/d
        offset=plus-slope*y[9:11].mean()
        s=t>=0
        def power(k):return v*1e6*trapezoid(z[s,k],t[s])/np.ptp(t[s])
        row.update(gain_ppm=((pos-neg)*1000/amp-1)*1e6,zero_uV=(pos+neg)*.18e6,drift_ppm=slope*1e6,
           hold_uV=offset*.36e6,span=d,pre_ppm=max(abs(np.interp(i+.499,t,x)-y[i-1]) for i in (11,16))*1e6,
           restore_ns=np.max([settled(t,x,i,.32,.499,y[i-1],1e-4) for i in (11,16)]),
           packet_ns=np.max([settled(t,x,i,.56,.9,y[i],5e-6) for i in (3,6)]),
           power_uW=-power(6),cs_fF=float(re.search(r'@c.xcapsp.c1\[capacitance\]\s+=\s+(\S+)',msg)[1])*1e15)
        if not ref:
            row.update(clock_uW=power(8),dac_uW=power(9),reg_uW=power(10),back_mV=1e3*np.interp(14.93,t,z[:,11]-z[:,12]))
    except Exception as e:
        row.update(status=str(e)[-185:].replace('\n',' '))
        print('FAIL',point,seed,row['status'],flush=True)
    row['seconds']=perf_counter()-start
    return row
