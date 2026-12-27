"""Revision 3 calibration macro. All lengths in microns, time in seconds."""
import csv,sys
from pathlib import Path
from dataclasses import dataclass,replace
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from calibrate import level_deck
from final import final,bench,pair_deck,mos,width,cap,spice,F,PDK,pick,coupling,tt,cold,hot
from probes400 import settled
from chip import head,control

def save(name,rows):
    with (HERE/name).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader()
        w.writerows(rows)

def read(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))

def inv(a,key,i,o,rail='dv',w=.55):
    a.extend([mos(key+'n','n',o,i,'0',w,.15),mos(key+'p','p',o,i,rail,2*w,.15,rail)])

def tg(a,key,x,y,hi,lo,w=.5,lvt=True):
    n=mos(key+'n','n',x,hi,y,w,.15)
    a.extend([n.replace('01v8 ','01v8_lvt ') if lvt else n,mos(key+'p','p',x,lo,y,2*w,.15)])

@dataclass(frozen=True)
class Code:
    bank:int=146
    dac:int=512
    def bits(self):
        assert abs(self.bank)<=511 and 0<=self.dac<=1023
        return {**{f'd{i}':self.dac>>i&1 for i in range(10)},
                **{f'b{i}':abs(self.bank)>>i&1 for i in range(9)},
                'straight':int(self.bank>0),'crossed':int(self.bank<0),'park':int(self.bank==0)}

def rails(c,v,t):
    a=head(c,t)
    a[4:6]=[f'Vsup vdd 0 {v}',f'Vcm vc 0 {v/2}']
    return a

def registers(a,code,v,hold=True,flip=False):
    # Write while reset is asserted. Data can move once the input TG opens.
    if hold:
        a.append(f'Vloadreg loadreg 0 PWL(0 {v} 45n {v} 47n 0)')
        inv(a,'we','loadreg','wel','dv',4)
        inv(a,'wen','wel','weh','dv',8)
    for key,bit in code.bits().items():
        hi,lo='q'+key,'qb'+key
        inp='data'+key
        val=bit*v
        src=f'PWL(0 {val} 95n {val} 97n {v-val})' if flip else str(val)
        a.append('Vdat'+key+' '+inp+' 0 '+src)
        if hold:
            a.append(f'.nodeset v(l{key})={val} v({hi})={val} v({lo})={v-val}')
            tg(a,'load'+key,'l'+key,inp,'weh','wel',.5,False)
            tg(a,'keep'+key,'l'+key,hi,'wel','weh',.5,False)
            inv(a,'la'+key,'l'+key,lo)
        else:inv(a,'la'+key,inp,lo)
        inv(a,'lb'+key,lo,hi)

def ladder(a):
    # Two complementary 10-bit voltage ladders. Both return to VC.
    def res(k,x,y,L):
        a.append(f'Xrd{k} {x} {y} 0 sky130_fd_pr__res_high_po_0p35 w=.35 l={L}')
    for s in 'pm':
        for i in range(10):
            node=f'lad{s}{i}'
            inv(a,f'drv{s}{i}',('qbd' if s=='p' else 'qd')+str(i),f'bit{s}{i}','av',6)
            res(f'leg{s}{i}',node,f'bit{s}{i}',140.35)
            if i:res(f'h{s}{i}',node,f'lad{s}{i-1}',70)
            else:res('end'+s,node,'vc',140.5)
        for j in range(6):
            dst=f'tail{s}{j}' if j<5 else 'back'+s
            res(f'out{s}{j}',node,dst,141)
            node=dst
        res('shunt'+s,'back'+s,'vc',1.6)
        a.append(cap('bypass'+s,'back'+s,'vc',width(1000)))

def bank(a,fastbank=False):
    for k,other in [('p','m'),('m','p')]:
        for bit in range(9):
            id=k+str(bit)
            n='bank'+id
            a.append(cap('seg'+id,n,'vc',2.5,1<<bit))
            h,l=f'qb{bit}',f'qbb{bit}'
            tg(a,'sel'+id,n,'mid'+k,h,l)
            if fastbank:
                # Size the p path to keep the largest four segments below 250 ns at SS.
                w=max(1,2**(bit-6))
                a[-1]=mos('sel'+id+'p','p',n,l,'mid'+k,w,.35).replace('01v8 ','01v8_lvt ')
            tg(a,'park'+id,n,'vc',l,h)
        for ctl,src in [('straight','tap'+k),('crossed','tap'+other),('park','vc')]:
            tg(a,'pol'+ctl+k,'pick'+k,src,'q'+ctl,'qb'+ctl)

def clock(a,name,wire):
    # Two tapered paths from a single phase input. Load the far end.
    inv(a,'first'+name,'in'+name,'n'+name,'cv',.8)
    inv(a,'pos'+name,'n'+name,'pout'+name,'cv',3)
    inv(a,'pre'+name,'n'+name,'m'+name,'cv',1.25)
    inv(a,'neg'+name,'m'+name,'nout'+name,'cv',3)
    for end,node in [('p',name),('n',name+'i')]:
        a.extend([f'Rclk{end}{name} {end}out{name} {node} 18',f'Cclk{end}{name} {node} 0 {wire}f'])

phases=('rst','zero','acq','dis','connect','track','cl','autoz')
def linearize(lines):
    # Quasistatic ladder surrogate. Preserve each leg, output impedance and driver.
    out=[]
    for l in lines:
        if l.startswith('Xrd'):
            z=l.split()
            length=float(z[-1][2:])
            r=1112.41*length+589.99
            l='R'+z[0][1:]+' '+' '.join(z[1:3])+f' {r:.10g} tc1=0.514e-3 tc2=0.122e-5'
            out.append(f'Cwire{z[0]} {z[1]} 0 {0.075*length:.8g}f')
        out.append(l)
    return out

def hardware(deck,code=Code(),v=1.8,wire=35,hold=True,flip=False,blocks='cbd',linear=True,fastbank=False):
    # Process one cell, optionally inside a stage subcircuit.
    out=[]
    extra=['Vclkrail vdd cv 0','Vdacrail vdd av 0','Vregrail vdd dv 0']
    if 'b' in blocks or 'd' in blocks:registers(extra,code,v,hold,flip)
    if 'd' in blocks:ladder(extra)
    if 'b' in blocks:bank(extra,fastbank)
    for l in deck:
        z=l.split()
        if 'c' in blocks and l.startswith(('V','E')) and len(z)>1:
            n=z[1]
            if n in ('isolate','isolatei') or n in [key+'i' for key in phases]:continue
            if n in phases:
                l=l.replace(' '+n+' ',' in'+n+' ',1)
                clock(extra,n,wire)
        if l.startswith('Vback') and 'd' in blocks:continue
        if 'b' in blocks:
            if l.startswith('Xcapload'):continue
            if l.startswith('Xcappick'):l=l.replace(' tap',' pick')
        out.append(l)
    if not linear and 'd' in blocks:out.append('.option noopiter')
    return out+(linearize(extra) if linear else extra)

def single(deck,**kw):
    a=[l.replace('null','autoz') for l in deck]
    i=next(i for i,l in enumerate(a) if l.startswith(('.control','.pnoise')))
    return hardware(a[:i],**kw)+a[i:]

def experiment(point=tt,seed=1,code=Code(),steps=500,amp=1,holdlevel=1,mode='sparse',transient_op=None,**kw):
    c,v,t,par=point
    a=level_deck(final,amp,holdlevel,bench(c,v,t,par,seed,steps,mode,final.early))
    a=single(a,code=code,v=v,**kw)
    if transient_op is None:transient_op=c.endswith('_mm') and not kw.get('linear',True)
    if transient_op:
        a.insert(a.index('.control'),'.option gminsteps=0 srcsteps=0')
    j=next(i for i,l in enumerate(a) if l.startswith('wrdata '))
    a[j]+=' i(Vclkrail) i(Vdacrail) i(Vregrail) v(backp) v(backm) v(track) v(tracki) v(cl) v(zero) v(connect) v(autoz)'
    a.insert(a.index('.control'),'.save '+' '.join(a[j].split()[2:]))
    return a

def simulate(point=tt,seed=1,code=Code(),steps=500,amp=1,holdlevel=1,mode='sparse',**kw):
    a=experiment(point,seed,code,steps,amp,holdlevel,mode,**kw)
    msg,z=spice(a,seed,timeout=720)
    return z

if __name__=='__main__':
    z=simulate()
    print(z.shape,z[-1],flush=True)
