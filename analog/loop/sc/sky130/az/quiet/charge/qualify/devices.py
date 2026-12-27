from models import *
from lab import sim,ROOT

def convert(deck,corner='tt',v=1.8,temp=27,par='base'):
    out=[]
    for l in deck:
        z=l.split()
        if l.startswith('.lib '):l=l.rsplit(' ',1)[0]+' '+corner
        if l.startswith('.temp '):l=f'.temp {temp}'
        if l.startswith('Vcm '):l=f'Vcm vc 0 {v/2:.8g}'
        if l.startswith('Vsup ') or 'PULSE(' in l or l.startswith(('Vrst ','Vrsti ')):
            l=l.replace('1.8 ',f'{v:g} ').replace('1.8)',f'{v:g})')
        if l.startswith('Cf'):l=cap(z[0][1:],*z[1:3],5,2000)
        if l.startswith('Cavg'):l=cap(z[0][1:],*z[1:3],width(2000))
        if l.startswith('Cl'):l=cap(z[0][1:],*z[1:3],width(10000))
        if l.startswith('Rroute') and par in ('route','all'):l=' '.join(z[:-1]+['30'])
        if l.startswith(('Cbottom','Cpar')) and par in ('plate','all'):l=' '.join(z[:-1]+['25f'])
        if l.startswith('Rmid'):
            k=z[0][-1]
            if par in ('bus','all'):out.extend([f'Cbus{k} x{k} 0 1p',f'Cwire{k} o{k} 0 2p'])
            if par in ('feed','all'):out.append(f'Cfeed{k} x{k} track {2 if k=="p" else 1.8}f')
            if par in ('bridge','all'):out.append(f'Cbridge{k} tap{k} bot{k} .1f')
        out.append(l)
    return out

def joint(p,par='base',corner='tt',v=1.8,temp=27):
    a=pair(cfg)
    a=convert(a[:a.index('.control')],corner,v,temp,par)
    a=[l.rsplit(' ',1)[0]+' 0' if l.startswith(('Vup ','Vum ')) else l for l in a]
    a+=[f'.pnoise 400000 3e-5 qp {p} 4 40 2 mode driven qp none lin 1 40000 40000 noisetype=sampled',
        '+ jitterevent p0 measure=timesampled trigger=[qp qm] samplephase=0.9']
    return a+control('run',['p0_sample_psd','p0_sample_rms'])

def portable(deck,name):
    (D/name).write_text('\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))

def dump(p,par='base',**kw):
    deck=joint(p,par,**kw)
    tag='qual_'+par+str(p)+''.join(map(str,kw.values()))
    out=ROOT/'runs'/tag
    if not ((out/'orbit.npz').exists() and (out/'test.cir').read_text()=='\n'.join(deck)):
        sim(tag,deck,dump=True)
    return out
if __name__=='__main__':
    portable(convert(pair(cfg)),'balanced_mim.cir')
    portable(joint(5120),'joint.cir')
    with ThreadPoolExecutor(3) as pool:list(pool.map(dump,[1280,2560,5120]))
