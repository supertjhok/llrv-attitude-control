"""Input autozero with uninterrupted feedback capacitance."""
from pathlib import Path
import sys,csv
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from chip import mos,run,PDK,control
from cell import cell,mim,size,SCALE

def build(az=True,cz=32,sw=.55,wref=.5,shunt=0,comp=0,speed=200,pre=0,early=0,
          cycles=10,level=0,vos=0,corner='tt',fine=False,old=False,seedcm=False,**opt):
    if not 0<=comp<250 or speed<=0:
        raise ValueError("Check the positive clock speed and MIM attenuation")
    f=2000*speed
    base=cell(cds=old,fw=1.03,dummy=.42/1.03,read=old,f=f,pre=pre,cycles=cycles,
              level=level,vos=vos,corner=corner,fine=fine,az=wref,**opt)
    lines=base[:base.index('.control')]
    if seedcm:lines.append('Iseed 0 sense PWL(0 0 2n 0 3n 1u 42n 1u 43n 0)')
    if old or not az:return lines,base[base.index('.control'):]
    # xp,xm stay permanently wired to the feedback bank, not to the gate.
    lines=[l.replace('Verr gate xp','Verr gate gp').replace('Xinm am xm','Xinm am gm') for l in lines]
    def tg(name,x,y,g,w):
        lines.extend([mos(name+'n','n',x,g,y,w,.15),mos(name+'p','p',x,g+'i',y,2*w,.15)])
    # Open gate feedback first. Then disconnect the sampling reference and
    # return the bottom of the autozero capacitor to the summing node.
    for key,start,end,baseval in [('track',.105,.43,1.8),('cl',.13,.395,0),('null',.15,.37,0)]:
        start-=.072
        end-=early
        for suff,v in [('',baseval),('i',1.8-baseval)]:
            lines.append(f'V{key}{suff} {key}{suff} 0 PULSE({v} {1.8-v} {{{start}*T-0.5n}} 1n 1n {{{end-start:.12g}*T-1n}} {{T}})')
    for k in 'pm':
        x,o,b,g='x'+k,'o'+k,'z'+k,'g'+k
        tg('start'+k,g,o,'rst',1)
        tg('link'+k,b,x,'track',sw)
        tg('fix'+k,b,'vc','cl',sw)
        tg('null'+k,g,o,'null',sw)
        lines+=[mim('az'+k,g,b,cz),f'Rbleed{k} {g} {b} 10T']
        if shunt:lines.append(f'Chold{k} {x} vc {shunt}p')
        if comp:
            # Split MIM array injects a small packet proportional to the old output.
            a,r='tap'+k,'mid'+k
            tg('sense'+k,a,o,'acq',.6)
            tg('ret'+k,a,'vc','dis',.6)
            load=size(4)*(1/(.002*comp)-2)
            w=.025+(np.sqrt(.76**2+8*load)-.76)/4
            lines += [mim('pick'+k,a,r,4),mim('inj'+k,r,'bot'+k,4),
                      mim('load'+k,r,'vc',w),f'Rmid{k} {r} vc 1T']
    return lines,base[base.index('.control'):]

def capture(**opts):
    l,end=build(**opts)
    if opts.get('az',True) and not opts.get('old'):
        end[-5]+=' v(gp) v(gm) v(zp) v(zm)'
    z=run(l+end,'az')
    t=z['time']*opts.get('speed',200)*2000
    assert abs(t[-1]-opts.get('cycles',10)-.02)<1e-5
    x=(z['v(op)']-z['v(om)'])/.36
    return t,x,z
