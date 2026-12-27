"""Portable netlists and dual-cell transient."""
from hardware import *

def cascade(words=(Code(),Code()),cycles=48,physical=False):
    a=pair_deck()
    out=[]
    i=0
    idx=0
    while i<len(a):
        if a[i].startswith('.subckt stage'):
            end=a.index('.ends',i)
            out.append(a[i])
            body=hardware(a[i+1:end],words[idx],flip=True,linear=not physical,fastbank=physical)
            out.extend(l for l in body if not l.startswith('.option noopiter'))
            idx+=1
            i=end
        if a[i].startswith('tran '):
            out.append(f'tran 5n {(cycles+.48)/F:.12g} 0 5n')
        else:out.append(a[i])
        i+=1
    assert idx==2
    if physical:out.insert(out.index('.control'),'.option noopiter gminsteps=0 srcsteps=0')
    out.insert(out.index('.control'),'.save v(qp) v(qm) v(yp) v(ym) i(Vsup)')
    return out

def export():
    for name,a in [('rev3',cascade()),('cell3',experiment(flip=True)),
                   ('rev3b',cascade(physical=True)),('cell3b',experiment(flip=True,linear=False,fastbank=True))]:
        (HERE/(name+'.cir')).write_text(('\n'.join(a)+'\n').replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))

def chain(n=8):
    _,z=spice(cascade(cycles=n),timeout=900)
    t=z[:,0]*F
    assert t[-1]>=n+.4
    # Each state at .90 of its own period, as in revision 2.
    rows=[]
    for i in range(1,n+1):
        def state(k):return np.interp(i+(.40 if k==3 else -.10),t,z[:,k]-z[:,k+1])/.36
        rows.append(dict(clock=i,rate=state(1),angle=state(3),ideal_rate=i/2000,
                         ideal_angle=i*(i+1)/2/2000**2))
    save('cascade.csv',rows)
    print(rows[-1])

if __name__=='__main__':
    export()
    chain()
