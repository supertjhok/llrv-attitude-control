"""Write portable single, paired and noise decks for the chosen design."""
from circuit import *

def pair4(words=(Code(),Code()),cycles=48):
    a=pair_deck()
    out=[]
    i=idx=0
    while i<len(a):
        if a[i].startswith('.subckt stage'):
            end=a.index('.ends',i)
            out.append(a[i])
            body=hardware(a[i+1:end],words[idx],flip=True,linear=False,fastbank=True)
            body=[l for l in body if not l.startswith('.option noopiter')]
            out.extend(initialize(change(body)+['.control'],1.8,4,4,True)[:-1])
            idx+=1
            i=end
        if a[i].startswith('tran '):
            out.append(f'tran 5n {(cycles+4+.48)/F:.12g} 0 5n')
        else:out.append(a[i])
        i+=1
    assert idx==2
    out.insert(out.index('.control'),'.option noopiter gminsteps=0 srcsteps=0')
    out.insert(out.index('.control'),'.save v(qp) v(qm) v(yp) v(ym) i(Vsup)')
    return out

def decks():
    return {'rev4.cir':pair4(),'cell4.cir':cell(delay=4,boost=4,sense=True),
            'noise4.cir':periodic('final',5120),'noise3b.cir':periodic('settled',5120)}

def portable(a):
    return ('\n'.join(a)+'\n').replace(str(PDK)+'/libs.tech','sky130A/libs.tech')

if __name__=='__main__':
    for name,a in decks().items():(D/name).write_text(portable(a))
    if 'smoke' in sys.argv:
        _,z=spice(pair4(cycles=2),timeout=480)
        t=z[:,0]*F-4
        assert t[-1]>2.4
        write('pair.csv',[dict(k=i,rate=np.interp(i-.10,t,z[:,1]-z[:,2])/.36,
                 angle=np.interp(i+.40,t,z[:,3]-z[:,4])/.36) for i in (1,2)])
