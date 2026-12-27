"""Portable decks and short waveform excerpts from the measured netlists."""
from pair import *
def export():
    for s in (200,500):
        opts=dict(selected(s),cycles=256)
        lines=pair(**opts)
        z=run(lines,'pair')
        (ROOT/f'pitch_{s}.cir').write_text('\n'.join(lines).replace(str(PDK),'sky130A'))
        t=z['time']*opts['f']
        if s==200:
            i=(t>=250)&(t<252)
            v=lambda k:z[f'v({k})'][i]
            np.savetxt(ROOT/'waveform.csv',np.column_stack([t[i]-250,(v('qp')-v('qm'))/.36,
                (v('dqp')-v('dqm'))/.36*opts['buf'],(v('yp')-v('ym'))/.36,
                (v('dyp')-v('dym'))/.36*opts['buf'],.5*(v('qp')+v('qm'))]),
                delimiter=',',header='cycles,q_core,q_read,y_core,y_read,cm',comments='',fmt='%.11g')
    out=[]
    for cm in (False,True):
        t,d,c,z=trace(**DESIGNS['q'],level=0,cmkick=10,cm=cm,cycles=6)
        grid=np.linspace(2.6,4,1401)
        out.append(np.interp(grid,t,c))
    np.savetxt(ROOT/'common_mode.csv',np.column_stack((grid,*out)),delimiter=',',
        header='cycles,open_V,closed_V',comments='',fmt='%.10g')
    rows=[]
    for corner in ('ss','tt','ff'):
        z=dc(top=36.64,corner=corner)
        slope=(z['v(om)'][19]-z['v(op)'][19])/(-5e-6)
        rows.append(dict(corner=corner,gain=slope,dB=20*np.log10(slope),cm=z['v(op)'][20],
                    current_uA=-z['i(Vsup)'][20]*1e6))
    write('dc.csv',rows)
if __name__=='__main__':export()
