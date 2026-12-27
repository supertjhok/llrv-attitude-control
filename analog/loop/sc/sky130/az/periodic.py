"""Native driven PSS + sampled voltage PNoise, no isolated device approximation."""
import subprocess
from az import build,HERE,control
from chip import NG
def periodic(m=4,pts=512,speed=200,settle=8,steps=1,phases=(.9,),tol=2,**kw):
    l,_=build(speed=speed,**kw)
    f=speed*2000
    # One-time reset is over before the first PSS period.
    l.insert(4,'.option abstol=1e-11 vntol=1e-6')
    # Precharge the 4 pF CM averager by 40 fC. Zero long before tstab.
    l.insert(5,'Iseed 0 sense PWL(0 0 2n 0 3n 1u 42n 1u 43n 0)')
    plus,minus=('diffp','diffm') if kw.get('old') else ('op','om')
    grid=f'lin 1 {f*.1} {f*.1}' if steps==1 else f'dec {steps} {f*.000049} {f*.49}'
    l.append(f'.pnoise {f} {settle/f:.14g} op {pts} {m+1} 40 {tol} mode driven {plus} none {grid} noisetype=sampled')
    names=[]
    for i,phase in enumerate(phases):
        name=f'p{i}'
        l.append(f'+ jitterevent {name} measure=timesampled trigger=[{plus} {minus}] samplephase={phase}')
        names.extend([name+'_sample_psd',name+'_sample_rms'])
    l+=control('run',names)
    return l

def execute(label,lines,timeout=360):
    folder=HERE/'runs'/label
    folder.mkdir(parents=True,exist_ok=True)
    deck=folder/'test.cir'
    log=folder/'report.log'
    body='\n'.join(lines)
    data=folder/'trace.dat'
    if deck.exists() and deck.read_text()==body and data.exists() and log.exists() and 'done' in log.read_text(errors='ignore'):return folder
    if data.exists():data.unlink()
    deck.write_text(body)
    (folder/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\nset ng_nomodcheck\nset num_threads=1\noption klu\n')
    with log.open('w') as stream:
        proc=subprocess.run([NG,'-b','test.cir'],cwd=folder,timeout=timeout,stdout=stream,stderr=subprocess.STDOUT)
    if proc.returncode:raise RuntimeError(f'ngspice failed, see {log}')
    return folder
