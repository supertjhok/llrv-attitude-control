"""Draw the nominal two-phase core, clock plan and ramp interface."""
from circuit import HERE
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
import numpy as np
ink,blue,red,gray,paper='#142e40','#007e78','#b64624','#506574','#faf9f4'
fig,ax=plt.subplots(figsize=(14,10),facecolor=paper)
fig.subplots_adjust(0,0,1,1)
ax.set(xlim=(0,140),ylim=(0,100))
ax.axis('off')

def text(x,y,s,c=ink,size=11,align='center',bold=False):
    ax.text(x,y,s,fontsize=size,color=c,ha=align,va='center',weight='bold' if bold else 'normal')
def line(*p,c=ink,w=1.5):
    ax.plot(*zip(*p),lw=w,color=c,solid_capstyle='round')
def dot(x,y):
    ax.plot(x,y,'o',ms=4,c=ink)
def ground(x,y):
    line((x,y),(x,y-1.2))
    for j in range(3):
        a=1.05-.35*j
        line((x-a,y-1.2-.4*j),(x+a,y-1.2-.4*j),w=1.1)
def amp(x,y,name):
    ax.add_patch(Polygon([(x,y-6),(x,y+3),(x+10,y-1.5)],fc='#e4edef',ec=ink,lw=1.5))
    text(x+1,y,'−',size=12)
    text(x+1,y-3,'+',size=12)
    text(x+4.2,y-1.5,name,size=10,bold=True)
    line((x,y-3),(x-2,y-3))
    ground(x-2,y-3)
    line((x+10,y-1.5),(x+13,y-1.5))
def part(x,end,y,label,kind='r',c=ink):
    m=(x+end)/2
    d={'r':3,'c':.37,'s':2.5}[kind]
    line((x,y),(m-d,y),c=c)
    line((m+d,y),(end,y),c=c)
    if kind=='r':
        line((m-3,y),*[(m-2.5+j,y+.7*(-1)**j) for j in range(6)],(m+3,y),c=c)
    if kind=='c':
        for z in [m-d,m+d]:line((z,y-1),(z,y+1),c=c)
    if kind=='s':
        line((m-d,y),(m+2,y+1.6),c=c)
        for z in [m-d,m+d]:ax.plot(z,y,'o',ms=4,mfc=paper,mec=c)
    text(m,y+(2.7 if kind=='s' else 2.1),label,c,10,bold=kind=='s')
text(5,96,'LLRV   /   Two switched-capacitor integrators',size=21,align='left',bold=True)
text(135,96,'200×     /     200 kHz     /     T = 5 µs',blue,13,'right',True)
text(5,92,'OPA828   ·   ±15 V   ·   1 kΩ sampling and transfer switches   ·   1 Ω reset across each feedback capacitor   ·   normalized signal labels',gray,11,'left')
for y,k,j,label,ri,ci,cs,cf,rl,out in [
        (76,'10','5','1.6 u','6.64 kΩ','5 pF','10 pF','4 nF','2.5 TΩ','q = 0.5 V₅'),
        (49,'15','1','V₅','3.32 kΩ','10 pF','5.730 pF','10 nF','1 TΩ','θ = π V₁ / 3.6')]:
    text(5,y,label,ink,12,'left',True)
    line((11,y),(14,y))
    dot(14,y)
    part(14,31,y,ri)
    line((14,y),(14,y+5))
    part(14,31,y+5,ci,'c')
    line((31,y+10),(31,y),(35,y))
    dot(31,y);dot(31,y+5)
    amp(35,y,'A'+k)
    line((48,y-1.5),(48,y+10))
    part(31,48,y+5,'3.32 kΩ')
    part(31,48,y+10,'10 pF','c')
    dot(48,y+5);dot(48,y-1.5)
    part(48,66,y-1.5,'S'+j+'  sample','s',blue)
    part(66,84,y-1.5,'X'+j+'  transfer','s',red)
    dot(66,y-1.5)
    line((66,y-1.5),(66,y-5))
    for a in [5,5.7]:line((64.5,y-a),(67.5,y-a))
    ground(66,y-5.7)
    text(69,y-5.4,cs,blue,11,'left',True)
    line((84,y-1.5),(84,y+10))
    line((84,y-1.5),(90,y-1.5))
    dot(84,y-1.5)
    amp(90,y-1.5,'A'+j)
    line((103,y-3),(108,y-3),(108,y+10))
    part(84,108,y+2,cf,'c',red)
    part(84,108,y+6,rl)
    part(84,108,y+10,'reset','s',gray)
    for xx in (84,108):
        for yy in (y+2,y+6):dot(xx,yy)
    line((108,y-3),(114,y-3));dot(108,y-3)
    text(115,y-3,out,ink,12,'left',True)
    text(115,y+1,'RATE' if j=='5' else 'ANGLE',blue,10,'left',True)
line((5,39),(135,39),c='#bbcdcd',w=1)
text(5,36,'Clock windows',size=14,align='left',bold=True)
text(78,36,'Analog ramp readout',size=14,align='left',bold=True)
for j,(label,st,dt,col) in enumerate([('S5',.1,.4,blue),('X5',.52,.4,red),('Read q',.8,.1,ink),
                                      ('S1',.6,.4,blue),('X1',1.02,.4,red),('Read θ',1.3,.1,ink)]):
    y=31-4.2*j
    text(5,y,label,col,10,'left',True)
    line((14,y),(71,y),w=.7,c='#b2c3cc')
    for i in (-1,0,1):
        a,b=max(0,st+i),min(1.5,st+i+dt)
        if b>a:ax.add_patch(Rectangle((14+a*38,y-1),(b-a)*38,2,fc=col,alpha=1 if i==0 else .25))
for i in [0,.5,1,1.5]:
    text(14+38*i,6,f'{i:g} T',gray,10)
    ax.plot([14+38*i]*2,[8,33],ls=':',lw=.8,c=gray)
text(78,31,'Each read gate tracks two buffered voltages',gray,11,'left')
text(78,27.5,'through 10 Ω onto separate 1 nF capacitors.',gray,11,'left')
text(78,22.5,'Rate      Q = hold(q) + r  · hold(u) / N',ink,12,'left',True)
text(78,18.5,'Angle    Y = hold(θ) + r  · hold(q) / N',ink,12,'left',True)
text(78,13.5,'Each local ramp r rises from −0.2 to +0.8 in one',gray,11,'left')
text(78,10,'period, starting as that channel begins tracking.',gray,11,'left')
text(78,6,'N = 1,000 updates per model second.  u = thrust.',blue,11,'left')
fig.savefig(HERE/'core.png',dpi=150)
