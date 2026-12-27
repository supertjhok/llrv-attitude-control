from design4 import *

def change(a,linear=False,leg=240.0,w=1.5):
    out=[]
    for l in a:
        k=l.split()[0] if l else ''
        if k.startswith('Xdrv'):
            _,d,g,s,b=l.split()[:5]
            l=mos(k[1:],k[-1],d,g,s,w*(2 if k[-1]=='p' else 1),.30,b)
        if k.startswith('Xrd') and not k.startswith('Xrdshunt'):
            name,x,y=l.split()[:3]
            if k.startswith('Xrdout'):
                if k[-1]!='0':continue
                y='back'+k[-2]
                length=59
            elif k.startswith('Xrdleg'):length=leg
            elif k.startswith('Xrdend'):length=240.1
            else:length=120
            l=f'{name} {x} {y} 0 sky130_fd_pr__res_xhigh_po_0p35 w=.35 l={length}'
            if linear:
                R=length*2000/.35+(-46.62/.35**2+331.73/.35+20.576)
                l=f'R{name[1:]} {x} {y} {R:.10g} tc1=-1.47e-3 tc2=2.7e-6'
                out.extend([f'Cw{j}{name} {n} 0 {0.04*(length+4.16):.7g}f' for j,n in enumerate([x,y])])
        out.append(l)
    return linearize(out) if linear else out

def initialize(a,v,delay=1,boost=0,sense=False):
    # Hold phase generator for an integer number of periods, reset op and gp via existing TGs.
    extra=[f'Vprecharge inpc 0 PWL(0 {v} {{({delay}-.25)*T}} {v} {{({delay}-.25)*T+2n}} 0)']
    clock(extra,'pc',35)
    if sense:
        # Equalize sense and the mean of both outputs while all three are clamped.
        for arm in 'pm':
            tg(extra,'clearsense'+arm,'sense','o'+arm,'pc','pci',2)
    for s in 'pm':
        if boost:
            tg(extra,'flush'+s,'x'+s,'o'+s,'pc','pci',boost)
            extra[-1]=mos('flush'+s+'p','p','x'+s,'pci','o'+s,2*boost,.35).replace('01v8 ','01v8_lvt ')
        for name in ('mid','tap','plate','bot','o'):
            tg(extra,'clear'+name+s,name+s,'vc','pc','pci',1 if name!='o' else 4)
    j=next(i for i,l in enumerate(a) if l.startswith(('.control','.pnoise')))
    lines=[]
    for l in a[:j]+extra+a[j:]:
        if 'PULSE(' in l and l.startswith('V'):
            l=l.replace('{','{'+str(delay)+'*T+',1)
        if l.startswith('Vrst '):
            l=f'Vrst inrst 0 PWL(0 {v} {{({delay}+.06)*T}} {v} {{({delay}+.06)*T+1n}} 0)'
        if l.startswith('Vloadreg '):
            l=f'Vloadreg loadreg 0 PWL(0 {v} .4u {v} .402u 0)'
        if l.startswith('Vdat') and 'PWL' in l:
            l=l.replace('95n ','.55u ').replace('97n ','.552u ')
        if l.startswith(('Vvin','Vpre')) and 'PWL' in l and not l.startswith('Vprecharge'):
            h,r=l.split('PWL(')
            z=r[:-1].split()
            for i in range(2,len(z),2):z[i]=f'{float(z[i])+delay/F:.14g}'
            l=h+'PWL('+' '.join(z)+')'
        if l.startswith('tran '):
            z=l.split()
            z[2]=f'{float(z[2])+delay/F:.14g}'
            l=' '.join(z)
        lines.append(l)
    return lines

def cell(point=tt,seed=1,code=Code(),delay=1,low=True,linear=False,init=True,brief=True,amp=1,holdlevel=1,boost=0,sense=False,**kw):
    a=experiment(point,seed,code,500,amp,holdlevel,mode='sparse',transient_op=init,fastbank=True,linear=False,flip=True)
    if brief:a=short(a)
    if low:a=change(a,linear,**kw)
    elif linear:a=linearize(a)
    if delay:a=initialize(a,point[1],delay,boost,sense)
    return a
