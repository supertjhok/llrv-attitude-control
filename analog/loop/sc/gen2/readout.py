"""Track, then extrapolate with a Howland current pump. No analog multiplier."""
from bridge import np,run,raw,save,HERE
from concurrent.futures import ThreadPoolExecutor

def channel(add,tg,clk,op,speed,n,k,offset,source,derivative,out,hold_pf=220,
            track=24,cancel=.5,release=1.025,rate_trim=1,gain=1,ratio_ppm=0,load_pf=0,start=.8,
            pole_ns=0,compensate=True):
    # Each arm drives its own hold cap. Vout_pump = 2H + derivative.
    # Current into H = (Vout_pump - 2H)/R. Scale R with the bench speed.
    clk('get'+k,start+offset,release+offset)
    for side,sign in [('a',1),('b',-1)]:
        j=k+side
        h='h'+j
        neg='f'+j
        a='pump'+j
        add(f'Estate{j} state{j} 0 {source} 0 {sign*gain:.12g}')
        add(f'Edot{j} dot{j} 0 {derivative} 0 {-sign:.12g}')
        tg('get'+j,h,'state'+j,'get'+k,track)
        if cancel:tg('comp'+j,h,h,'get'+k,track*cancel,True)
        add(f'Ch{j} {h} 0 {hold_pf:g}p')
        if load_pf:add(f'Cload{j} {h} 0 {load_pf:g}p')
        add(f'Rin{j} dot{j} {neg} 2k')
        add(f'Rfb{j} {a} {neg} 2k')
        add(f'Rsource{j} {a} {h} {{1/({hold_pf:g}p*S*{rate_trim:.12g})}}')
        add(f'Rsink{j} {h} 0 {{{1+ratio_ppm*1e-6:.12g}/({hold_pf:g}p*S*{rate_trim:.12g})}}')
        op('pump'+j,neg,a,h)
    drive='direct'+k if pole_ns else out
    add(f'Eread{k} {drive} 0 h{k}a h{k}b .5')
    if pole_ns:
        # Two independently buffered RC poles and first-order lag correction.
        add(f'Elead{k} lead{k} {drive} {derivative} 0 {2*pole_ns*1e-9*speed if compensate else 0:.12g}')
        add(f'Rlp{k} lead{k} lp{k} 1k')
        add(f'Clp{k} lp{k} 0 {pole_ns}p')
        add(f'Ebuf{k} buf{k} 0 lp{k} 0 1')
        add(f'Rlp2{k} buf{k} {out} 1k')
        add(f'Clp2{k} {out} 0 {pole_ns}p')
    return [out,'h'+k+'a','h'+k+'b','pump'+k+'a','get'+k]+([drive] if pole_ns else [])

def add_readout(add,tg,clk,op,speed,n,**kw):
    add('Ethr u 0 cmd 0 .625')
    return (channel(add,tg,clk,op,speed,n,'q',0,'q','u','rate',**kw)
            +channel(add,tg,clk,op,speed,n,'y',.5,'y','q','attitude',**kw))

# Hold the inputs through two consecutive acquisitions per point.
LEVELS=[(0,0),(.1,0),(.5,0),(1,0),(1.3,0),(-1,0),(0,1),(.5,1),(1,-1),(-1,-1)]
def probe(lines,tg,clk,op,speed,n,**kw):
    for j,key in enumerate(['x','d']):
        wave=['0 0']
        for i,level in enumerate(LEVELS):
            wave.extend([f'{{{2*i+.45}*T}} {LEVELS[i-1][j] if i else 0}',
                         f'{{{2*i+.50}*T}} {level[j]}'])
        lines.append(f'V{key} {key} 0 PWL('+' '.join(wave)+')')
    saved=channel(lines.append,tg,clk,op,speed,n,'q',0,'x','d','rate',**kw)
    lines+=['.save '+' '.join(f'V({v})' for v in saved),
            f'.tran 0 {{{2*len(LEVELS)+.45}*T}} 0 {{T/100}}','.end','']
    return '\n'.join(lines)

CASES={'bare':{},'off':dict(cancel=0),'quarter':dict(cancel=.25),
       'fast':dict(speed=500),'small':dict(track=12),
       'trim200':dict(track=8,rate_trim=1.0445,release=1.03),
       'trim500':dict(speed=500,track=16,rate_trim=1.048,release=1.03),
       'trim200_fine':dict(track=8,rate_trim=1.0445,release=1.03,fine=True),
       'trim500_fine':dict(speed=500,track=16,rate_trim=1.048,release=1.03,fine=True)}
def check(job):
    name,kw=job
    s,n=kw.get('speed',200),kw.get('n',2000)
    z=raw(run('hold_'+name,read='probe',**kw))
    t=z['time']*s*n
    assert abs(t[-1]-(2*len(LEVELS)+.45))<1e-6
    rows=[]
    for i,(x,d) in enumerate(LEVELS):
        # End of second track at 2i+release+1, next input starts at 2i+2.45
        f=np.linspace(.10,.44,120)
        h=np.interp(2*i+2+f,t,z['rate'])
        m,b=np.polyfit(f,h,1)
        rows.append(dict(case=name,S=s,state=x,derivative=d,
            pedestal_uV=(b-x)*1e6,slope=m*n,curve_nV=max(abs(h-b-m*f))*1e9,
            common_mV=1000*np.interp(2*i+2.2,t,(z['hqa']+z['hqb'])*.5)))
    print(name,[(float(round(r['pedestal_uV'],2)),float(round(r['slope'],5))) for r in rows],flush=True)
    return rows
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        save(HERE/'hold.csv',[r for rows in pool.map(check,CASES.items()) for r in rows])
