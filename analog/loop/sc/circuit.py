"""Build and run the two-phase charge-transfer pitch circuit."""
import csv,os,sys,subprocess,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
RUN=HERE/'runs'
sys.path.insert(0,str(HERE.parent))
from loop import Circuit,compile_kernel
from compare_spice import raw
from sweep import save,DEG,rms

def circuit(S=200,N=1000,amp='189',test='loop',cycles=64,gap=.02,stagger=True,
            scale=.1,ron=1000,cap_pf=0,refine=1,stop=2.2,local=False,
            read='lead',offset=0.,compact=False,rel='1e-5'):
    assert 0<gap<.09 and N>=100 and S>0
    text=[f'LLRV switched capacitor pitch / {test} / {amp}',
          f'.param S={S} N={N} T={{1/(S*N)}} dead={gap} edge={{min(1n,T*dead/5)}}',
          f'.param K={scale} Rs={ron} Cp={cap_pf}p',
          '.temp 25',f'.options threads=1 plotwinsize=0 numdgt=15 reltol={rel} method=gear',
          '.model swc SW(Ron={Rs} Roff=1e15 Vt=0.5 Vh=0)',
          '.model init SW(Ron=1 Roff=1e16 Vt=0.5 Vh=0)',
          'Vreset rst 0 PWL(0 1 {0.04*T} 1 {0.04*T+edge} 0)']
    if amp!='ideal':
        prefix='../' if local else '../../'
        text.extend([f'.include {prefix}ti/vendor/OPAx{amp}.LIB','Vcc p 0 15','Vee m 0 -15'])
    if test=='loop':
        ct=(HERE.parent/'candidate_200.cir').read_text()
        pilot=ct[ct.index('Vstep'):ct.index('.subckt')].strip()
        if offset:
            assert abs(offset*N-round(offset*N))<1e-8 and offset<1
            pilot=pilot.replace('1/S} 0 {1.0000001/S}',f'{1-offset:.9f}/S}} 0 {{{1.0000001-offset:.9f}/S}}')
        text.append(pilot)
        end=f'{stop}/S'
    else:
        # Constant input starts after DC reset. Trapping zero input checks offsets.
        text.append('Vdrive cmd 0 PWL(0 0 {0.06*T} 0 {0.07*T} '+{'zero':'0','step':'1.6','negative':'-1.6'}[test]+')')
        end=f'{cycles+.18}*T'
    for label,delay in [('5',0),('1',.5 if stagger else 0)]:
        for phase,t in [('s',f'{delay+.10:g}'),('x',f'{delay+.50:g}+dead')]:
            text.append(f'V{phase}{label} {phase}{label} 0 PULSE(0 1 {{({t})*T-edge/2}} {{edge}} {{edge}} {{0.40*T-edge}} {{T}})')
    def op(k):
        if amp=='ideal':return f'E{k} a{k} 0 0 n{k} 1e10'
        return f'X{k} 0 n{k} p m a{k} OPAx{amp}'
    for k,src,ri,ci,j,cs,cf in [('10','cmd',6640,5,'5','100p','40n'),('15','a5',3320,10,'1','57.29577951308232p','100n')]:
        text.extend([f'Ri{k} {src} n{k} {ri}',f'Rf{k} a{k} n{k} 3320',f'Ci{k} {src} n{k} {ci}p',f'Cf{k} a{k} n{k} 10p',op(k),
                     f'Ssample{j} a{k} h{j} s{j} 0 swc',f'Stransfer{j} h{j} n{j} x{j} 0 swc',
                     f'Cs{j} h{j} 0 {{{cs}*K*1000/N}}',f'Cstray{j} h{j} 0 {{Cp+1e-20}}',
                     f'Cf{j} a{j} n{j} {{{cf}*K}}',f'Rleak{j} a{j} n{j} {{1e4/({cf}*K)}}',
                     f'Sreset{j} a{j} n{j} rst 0 init',op(j)])
    text+=['Eq q 0 a5 0 .5','Ey y 0 a1 0 {pi/3.6}']
    if read=='raw':
        text+=['Erate rate 0 q 0 1','Eatt attitude 0 y 0 1']
    else:
        assert read in ('hold','lead','ramp') and stagger
        text+=[f'.param L={.3 if read=="lead" else 0}',
               'Bq qbuf 0 V=V(q)+L*V(cmd)/(1.6*N)',
               'By ybuf 0 V=V(y)+L*V(q)/N',
               '.model track SW(Ron=10 Roff=1e16 Vt=.5 Vh=0)']
        for k,t,v in [('q',.8,'rate'),('y',.3,'attitude')]:
            output=v
            if read=='ramp':
                v='base'+k
                source='V(cmd)/1.6' if k=='q' else 'V(q)'
                text+=[f'Bder{k} derivative{k} 0 V={source}',
                       f'Sd{k} derivative{k} slope{k} r{k} 0 track',
                       f'Cd{k} slope{k} 0 1n',f'Sd0{k} slope{k} 0 rst 0 init',
                       f'Vsaw{k} saw{k} 0 PULSE(-.2 .8 {{{t}*T}} {{T-2*edge}} {{edge}} {{edge}} {{T}})',
                       f'Brec{k} {output} 0 V=V({v})+V(saw{k})*V(slope{k})/N']
            text+=[f'Vr{k} r{k} 0 PULSE(0 1 {{{t}*T-edge/2}} {{edge}} {{edge}} {{.1*T-edge}} {{T}})',
                   f'Sr{k} {k}buf {v} r{k} 0 track',f'Ch{k} {v} 0 1n',f'Sr0{k} {v} 0 rst 0 init']
    saved='.save V(rate) V(attitude) V(q) V(y)'
    if not compact:saved+=' V(h5) V(h1) V(a10) V(a15) V(s5) V(x5) V(s1) V(x1) V(cmd)'
    if test=='loop':saved+=' V(switched) V(filt)'
    text.extend([saved,f'.tran 0 {{{end}}} 0 {{T/{32*refine}}}', '.end',''])
    return '\n'.join(text)

def run(name,**options):
    RUN.mkdir(exist_ok=True)
    path=RUN/(name+'.cir')
    log,out=path.with_suffix('.log'),path.with_suffix('.raw')
    body=circuit(**options)
    def ok():
        if not log.exists() or not out.exists():return False
        t=log.read_text(errors='replace').upper()
        return 'TOTAL ELAPSED TIME:' in t and not any(k in t for k in ['WARNING:','ERROR:','TIME STEP TOO SMALL'])
    if path.exists() and path.read_text()==body and ok():return out
    path.write_text(body,encoding='ascii')
    exe=os.environ.get('LTSPICE_EXE',str(Path(os.environ.get('LOCALAPPDATA','.'))/'Programs/ADI/LTspice/LTspice.exe'))
    p=subprocess.run([exe,'-b',path.name],cwd=RUN,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode or not ok():raise RuntimeError((name,p.returncode,log.read_text(errors='replace')[-650:] if log.exists() else 'no log'))
    print(name,flush=True)
    return out

def sample(path,S,N,cycles):
    a=raw(path)
    t=a['time']*S*N
    assert abs(t[-1]-cycles-.18)<1e-5
    assert all(np.max(np.minimum(a['s'+k],a['x'+k]))<.01 for k in ['1','5'])
    i=np.arange(1,cycles+1)
    q=np.interp(i+.16,t,a['q'])
    y=np.interp(i+.16,t,a['y'])
    return q,y

if __name__=='__main__':
    for a in ('ideal','189','828'):
        p=run('held'+a,amp=a,test='step')
        q,y=sample(p,200,1000,64)
        print(a,len(raw(p)['time']),q[:3],y[:3],q[-1],y[-1])
