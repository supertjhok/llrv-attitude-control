"""Second-generation two-plate bridge and complementary switch test harness."""
import os, sys, subprocess
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
RUN=HERE/'runs'
sys.path.insert(0,str(HERE.parent))
from circuit import raw, save

def deck(speed=200, n=2000, mode='bridge', value=1, cycles=12, cp=.2,
         edge_ns=2, advance=.012, dummy=0, skew_ns=0, mismatch=0, width=1.,
         amp='828', fine=False, local=False, read=False, **opts):
    # advance > 0 means the reference switch opens first
    assert -.025<advance<.025 and mode in ('bridge','chain','loop')
    assert n>0 and speed>0 and edge_ns*1e-9*speed*n < .009
    inc='../../' if local else '../../../'
    lines=['LLRV differential SC bridge / '+mode,
           f'.param S={speed} N={n} T={{1/(S*N)}} tr={edge_ns}n',
           '.temp 25', '.options threads=1 numdgt=15 plotwinsize=0 method=gear '
           +('reltol=1e-5 vntol=100n abstol=100f' if fine else 'reltol=3e-5 vntol=100n abstol=100f'),
           'Vdd dd 0 5','Vss ss 0 -5',
           '.model rst SW(Ron=1 Roff=1e16 Vt=.5)',
           'Vinit init 0 PWL(0 1 {0.04*T} 1 {0.04*T+tr} 0)',
           '* Illustrative MOS parameters, no device or process qualification',
           '.model nn NMOS(level=1 Vto=.8 Kp=110u Gamma=.4 Phi=.7 Lambda=.02 Tox=20n CGSO=0.16n CGDO=0.16n CJ=0.2m CJSW=.2n)',
           '.model pp PMOS(level=1 Vto=-.8 Kp=52u Gamma=.43 Phi=.7 Lambda=.02 Tox=20n CGSO=0.16n CGDO=0.16n CJ=0.2m CJSW=.2n)']
    add=lines.append
    if amp!='ideal':
        lines.extend([f'.include {inc}ti/vendor/OPAx{amp}.LIB','Vcc vp 0 15','Vee vm 0 -15'])
    def op(label,neg,out,pos='0'):
        add(f'E{label} {out} 0 {pos} {neg} 1e9' if amp=='ideal' else f'X{label} {pos} {neg} vp vm {out} OPAx{amp}')
    def clk(name,a,b):
        add(f'V{name} {name} 0 PULSE(-5 5 {{{a:.12g}*T-tr/2}} {{tr}} {{tr}} {{({b-a:.12g})*T-tr}} {{T}})')
        if skew_ns:
            add(f'V{name}i {name}i 0 PULSE(5 -5 {{{a:.12g}*T-tr/2+{skew_ns}n}} {{tr}} {{tr}} {{({b-a:.12g})*T-tr}} {{T}})')
        else:add(f'E{name}i {name}i 0 {name} 0 -1')
    def tg(name,x,y,g,w,inv=False):
        for typ,body,gate,size in [('n','ss',g+'i' if inv else g,6*w),('p','dd',g if inv else g+'i',12*w)]:
            size*=2
            add(f'M{name}{typ} {x} {gate} {y} {body} {typ*2} L=2u W={size:.10g}u '
                f'AD={size:.10g}p AS={size:.10g}p PD={2*(size+1):.10g}u PS={2*(size+1):.10g}u')
    if mode=='loop':
        ct=(HERE.parents[1]/'candidate_200.cir').read_text()
        pilot=ct[ct.index('Vstep'):ct.index('.subckt')].strip()
        add(pilot.replace('1/S} 0 {1.0000001/S}','0.010000000/S} 0 {0.010000100/S}'))
    else:
        add(f'Vtest cmd 0 PWL(0 0 {{.055*T}} 0 {{.07*T}} {1.6*value:.12g})')
    # A standalone ramp bench uses identical clocks and MOS models.
    if read=='probe':
        from readout import probe
        return probe(lines,tg,clk,op,speed,n,**opts)
    saved=['q','y','qcm','ycm']
    for j,d,cf,ratio in [('5',0,4,2.5),('1',.5,10,1.8/np.pi)]:
        for ph,a,b in [('ref',.09,.50),('in',.10,.50+advance),('sum',.54,.94),('zero',.56,.96)]:
            clk(ph+j,a+d,b+d)
            saved.append(ph+j)
        for side,sign in [('a',1),('b',-1)]:
            key=j+side
            p,r,t,out='p'+key,'r'+key,'n'+key,'o'+key
            w=width*(1+sign*mismatch/2)
            if j=='5':
                src='drive'+key
                add(f'E{src} {src} 0 cmd 0 {sign*.5}')
            elif mode=='bridge':
                src='drive'+key
                add(f'E{src} {src} 0 cmd 0 {sign*1.25}')
            else:
                src='link'+side
                add(f'Riso{side} o5{side} {src} 100')
            if mode!='bridge':
                # Physical off-state paths keep the two floating plates referenced.
                for x in (p,r):add(f'Roff{x} {x} 0 100G')
            add(f'* A{key} input plate {p}, reference plate {r}, virtual ground {t}')
            tg('i'+key,p,src,'in'+j,w)
            tg('r'+key,r,'0','ref'+j,w)
            tg('s'+key,t,r,'sum'+j,w)
            tg('z'+key,p,'0','zero'+j,w)
            if dummy:
                tg('dr'+key,r,r,'ref'+j,w*dummy,True)
                tg('ds'+key,t,t,'sum'+j,w*dummy,True)
            add(f'Cs{key} {p} {r} {{{ratio*cf:.14g}n/N}}')
            for plate in (p,r):
                add(f'C{plate} {plate} 0 {max(1e-8,cp):.12g}p')
            if mode=='chain' and opts.get('initial'):
                # Shift the signal delivered to the next stage and readout.
                # The TI integrator itself still starts at zero.
                init=opts['initial'][0 if j=='5' else 1]
                voltage=sign*init/(.5 if j=='5' else np.pi/3.6)
                add(f'Vbias{key} {out} core{key} {voltage:.12g}')
                out='core'+key
            add(f'Cf{key} {t} {out} {cf}n')
            add(f'Rl{key} {t} {out} {1e4/(cf*1e-9):g}')
            add(f'Sr{key} {t} {out} init 0 rst')
            op(key,t,out)
            if side=='a':saved.extend([p,r,t])
    lines+=['Eq q 0 o5a o5b .25','Ey y 0 o1a o1b {pi/7.2}',
            'Bqcm qcm 0 V=(V(o5a)+V(o5b))/2','Bycm ycm 0 V=(V(o1a)+V(o1b))/2']
    if read or mode=='loop':
        from readout import add_readout
        opts.pop('initial',None)
        saved+=add_readout(add,tg,clk,op,speed,n,**opts)
        for h in ('hqa','hqb','hya','hyb'):
            add(f'Sreset{h} {h} 0 init 0 rst')
    if mode=='loop':saved=['switched','rate','attitude','q','y','qcm','ycm']
    end=f'{cycles+.48}*T'
    lines+=['.save '+' '.join(f'V({v})' for v in saved),
            '.tran 0 {'+end+'} 0 {T/'+('128' if fine else '48')+'}', '.end','']
    return '\n'.join(lines)

def run(name,**kw):
    RUN.mkdir(exist_ok=True)
    body=deck(**kw)
    path=RUN/(name+'.cir')
    log,out=path.with_suffix('.log'),path.with_suffix('.raw')
    def ok():
        if not log.exists() or not out.exists():return False
        s=log.read_text(errors='replace').upper()
        return 'TOTAL ELAPSED TIME:' in s and not any(x in s for x in ('ERROR:','WARNING:','TIME STEP TOO SMALL'))
    if path.exists() and path.read_text()==body and ok():return out
    path.write_text(body,encoding='ascii')
    exe=os.environ.get('LTSPICE_EXE',str(Path(os.environ.get('LOCALAPPDATA','.'))/'Programs/ADI/LTspice/LTspice.exe'))
    import time
    with subprocess.Popen([exe,'-b',path.name],cwd=RUN,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        start=time.monotonic()
        while proc.poll() is None:
            time.sleep(.25)
            if (time.monotonic()-start>1200 or
                (log.exists() and log.stat().st_size>30000 and
                 'tolerance relaxed' in log.read_text(errors='replace')[-3000:])):
                proc.kill()
                raise RuntimeError(name+' stalled. Inspect the solver log.')
    if proc.returncode or not ok():
        raise RuntimeError((name,proc.returncode,log.read_text(errors='replace')[-1000:] if log.exists() else 'missing log'))
    return out

def measure(file,speed=200,n=2000,cycles=12,**kw):
    z=raw(file)
    t=z['time']*speed*n
    assert abs(t[-1]-cycles-.48)<1e-5
    for k in ('5','1'):
        for f,g in [('ref','sum'),('in','zero')]:
            assert max(np.minimum(z[f+k],z[g+k]))<0
    i=np.arange(3,cycles+1)
    read=np.array([np.interp(i+a,t,z[v]) for v,a in [('q',-.15),('y',.35),('qcm',-.15),('ycm',.35)]])
    return np.mean(np.diff(read,axis=1),axis=1)*n
if __name__=='__main__':
    for i,kw in enumerate([dict(),dict(cp=0),dict(value=0),dict(advance=-.012),dict(mode='chain')]):
        print(i,measure(run('smoke'+str(i),**kw),**kw))
