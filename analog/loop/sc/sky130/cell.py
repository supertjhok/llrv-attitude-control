"""One state integrator, with switchable autozero and offset storage."""
from scipy.integrate import trapezoid
from chip import *
UNIT=4.0
SCALE=.18
def size(w):
    # fF at the typical R,C corner.
    return 2*(w-.025)**2+.76*(w-.025)

def mim(key,x,y,w):
    return f'Xcap{key} {x} {y} sky130_fd_pr__cap_mim_m3_1 w={w:.11g} l={w:.11g}'

def cell(cds=True,f=400e3,n=2000,cycles=12,level=1,vos=0,cm=True,corner='tt',temp=27,
         fine=False,cp=5,fw=2,az=.5,unit=UNIT,skew=0,pre=0,cmkick=0,
         fbpar=0,variant='equiv',trim=0,read=False,dummy=0,**bias):
    bias.setdefault('top',36.64)
    l=head(corner,temp,fine)+ota(cm,vos,skew,**bias)
    l+= [f'.param T={1/f:.14g}', 'Vrst rst 0 PWL(0 1.8 {0.06*T} 1.8 {0.06*T+1n} 0)',
          'Ersti rsti vc vc rst 1']
    def clk(key,start,end,high=False):
        a,b=(1.8,0) if high else (0,1.8)
        for suffix,v1,v2 in [('',a,b),('i',b,a)]:
            l.append(f'V{key}{suffix} {key}{suffix} 0 PULSE({v1} {v2} {{{start}*T-0.5n}} 1n 1n {{{end-start:.12g}*T-1n}} {{T}})')
    clk('acq',.21,.512)
    clk('dis',.56,.96)
    clk('zero',.17,.5)
    clk('isolate',.12,.54,True)
    clk('connect',.54,.94)
    if read:clk('sample',.29,.47)
    def tg(key,x,y,g,w):
        l.extend([mos('sw'+key+'n','n',x,g,y,w,.15),
                  mos('sw'+key+'p','p',x,g+'i',y,2*w,.15)])
    wfb=.025+(-.76+np.sqrt(.76**2+8*n*size(unit)*(1+trim*1e-6)))/4
    for sign,key in [(1,'p'),(-1,'m')]:
        x,o,h,p,b=[s+key for s in ('x','o','h','plate','bot')]
        src='vin'+key
        l.append(f'V{src} {src} vc {sign*level*SCALE:.12g}')
        tg('init'+key,x,o,'rst',1)
        if cds:
            tg('fb'+key,h,o,'isolate',fw)
            if dummy:
                l.extend([mos('dn'+key,'n',h,'isolatei',h,dummy*fw,.15),
                          mos('dp'+key,'p',h,'isolate',h,2*dummy*fw,.15)])
            tg('az'+key,x,o,'zero',az)
            b=x
        else:
            h=o
            tg('ref'+key,b,'vc','zero',az)
            tg('sum'+key,b,x,'connect',az)
        tg('sig'+key,p,src,'acq',.6)
        tg('dis'+key,p,'vc','dis',.6)
        fb=mim('f'+key,x,'fb'+key,wfb)
        if variant=='array':fb=mim('f'+key,x,'fb'+key,unit)+f' m={n}'
        if variant=='equiv':fb=f'Cf{key} {x} fb{key} {size(unit)*n*(1+trim*1e-6)}f'
        if pre:
            l.append(f'Vpre{key} {x} other{key} PWL(0 0 {{1.63*T}} 0 {{1.80*T}} {-sign*pre*SCALE})')
            fb=fb.replace(' '+x+' ',f' other{key} ')
        l.extend([fb,f'Rroute{key} fb{key} {h} 5',mim('s'+key,p,b,unit),
                  f'Cpar{key} {p} 0 {cp}f',f'Cbottom{key} {b} 0 {cp}f',
                  f'Rleak{key} {x} {o} 1T'])
        if read:
            # Store reset output on a separate MIM. High-Z sense after release.
            out='diff'+key
            l.extend([mim('d'+key,o,out,22),f'Csense{key} {out} 0 10f'])
            tg('clamp'+key,out,'vc','sample',.5)
        if fbpar:l.append(f'Cextra{key} {h} 0 {fbpar}f')
        if cmkick:l.append(f'Icm{key} 0 {o} PULSE(0 {cmkick}u {{2.7*T}} 1n 1n 15n {{100*T}})')
    z=['v(op)','v(om)','v(xp)','v(xm)','v(ctrl)','i(Vsup)','v(platep)']
    if cds:z+=['v(hp)','v(hm)']
    if read:z+=['v(diffp)','v(diffm)']
    if variant=='base':l.append('.option sparse')
    l+=control(f'tran {1/f/100:.12g} {(cycles+.02)/f:.12g} 0 {1/f/(300 if fine else 100):.12g}',z)
    return l
def trace(**opts):
    z=run(cell(**opts),'sc')
    t=z['time']*opts.get('f',400e3)
    assert abs(t[-1]-opts.get('cycles',12)-.02)<1e-6
    return t,(z['v(op)']-z['v(om)'])/(2*SCALE),(z['v(op)']+z['v(om)'])/2,z
def summary(**opts):
    t,d,c,z=trace(**opts)
    i=np.arange(opts.get('cycles',12))+.90
    y=np.interp(i,t,d)
    k=t>=3.
    return y, np.array([np.min(c[k]),np.max(c[k]),np.interp(i[-1],t,c),-1.8e6*trapezoid(z['i(Vsup)'][k],t[k])/(t[-1]-t[k][0])])
if __name__=='__main__':
    for cds in [False,True]:
        for vos in [0,.001]:
            y,c=summary(cds=cds,vos=vos)
            print(cds,vos,np.round(y*2000,5),c)
