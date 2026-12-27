"""Functional schematic for one arm of each mirrored stage."""
from bridge import HERE
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
ink,teal,red,gray,paper='#142e40','#007e78','#b64624','#506574','#faf9f4'
fig,ax=plt.subplots(figsize=(14,10),facecolor=paper)
fig.subplots_adjust(0,0,1,1)
ax.set(xlim=(0,140),ylim=(0,100))
ax.axis('off')
def text(x,y,s,c=ink,size=11,ha='center',b=False):
    ax.text(x,y,s,color=c,fontsize=size,ha=ha,va='center',weight='bold' if b else 'normal')
def line(*p,c=ink,w=1.4):ax.plot(*zip(*p),color=c,lw=w)
def dot(x,y):ax.plot(x,y,'o',c=ink,ms=4)
def cap(x,y):
    for a in [-.4,.4]:line((x+a,y-1.6),(x+a,y+1.6))
def ground(x,y):
    for j in range(3):
        a=1.1-.35*j
        line((x-a,y-j*.45),(x+a,y-j*.45))
def vc(x,y):
    line((x,y),(x,y-3))
    for a in [3,3.7]:line((x-1.2,y-a),(x+1.2,y-a))
    line((x,y-3.7),(x,y-6))
    ground(x,y-6)
def sw(x,y,label,c):
    for z in [x,x+6]:ax.plot(z,y,'o',ms=4,mfc=paper,mec=c)
    line((x,y),(x+5.5,y+2),c=c)
    text(x+3,y+3.6,label,c,10,b=True)
def amp(x,y,top,bot):
    ax.add_patch(Polygon([(x,y+3),(x,y-7),(x+11,y-2)],fc='#e4edef',ec=ink,lw=1.5))
    text(x+1.4,y,top);text(x+1.4,y-4,bot);text(x+5,y-2,'828',size=10,b=True)
def resistor(x1,x2,y,label):
    x=(x1+x2)/2
    line((x1,y),(x-3,y),*[(x-2.5+j,y+.7*(-1)**j) for j in range(6)],(x+3,y),(x2,y))
    text(x,y+2.3,label,size=10)
def title(x,y,t):text(x,y,t,ink,14,'left',True)
text(4,96,'LLRV    /    Differential charge transfer',ink,21,'left',True)
text(136,96,'SECOND GENERATION    ·    2,000 updates/s',teal,11,'right',True)
text(4,92,'One arm shown. Mirror it with opposite input polarity, then subtract the outputs. All reference symbols are 0 V.',gray,11,'left')
title(4,87,'01    Two-plate integrator')
text(6,75,'Vin')
line((9,75),(13,75));sw(13,75,'IN',teal)
line((19,75),(33.6,75));cap(34,75);line((34.4,75),(50,75))
text(34,78,'Cs',ink,12,b=True)
for x,label in [(25,'P'),(43,'B')]:
    dot(x,75);text(x,77,label,gray)
    vc(x,71)
    line((x,75),(x,71))
    text(x+2,67.6,'Cp',gray,10,'left')
line((25,71),(19,71),(19,65));dot(25,71)
sw(13,65,'ZERO',red);line((13,65),(10,65),(10,63));ground(10,63)
line((43,71),(50,71),(50,65));dot(43,71)
sw(50,65,'REF',teal);line((56,65),(59,65),(59,63));ground(59,63)
sw(50,75,'SUM',red);line((56,75),(65,75));dot(61,75)
amp(65,75,'−','+');line((65,71),(63,71),(63,69));ground(63,69)
line((61,75),(61,81),(70.6,81));cap(71,81);text(71,84,'Cf')
line((71.4,81),(81,81),(81,73));line((76,73),(87,73));dot(81,73)
text(88,73,'Vo',ha='left')
text(71,64,'ΔVo = +Vin Cs / Cf',teal,12,b=True)
for i,(s,col,a,b) in enumerate([('IN',teal,.1,.512),('REF',teal,.09,.50),('SUM',red,.54,.94),('ZERO',red,.56,.96)]):
    y=83-i*5
    text(93,y,s,col,10,'left',True)
    line((102,y),(135,y),w=.6,c=gray)
    ax.add_patch(Rectangle((102+a*33,y-1),(b-a)*33,2,fc=col))
    text(118,y-1.9,f'{a:g} – {b:g} T',gray,9)
text(4,59,'Rate     5 pF / 4 nF     ·     Angle     2.865 pF / 10 nF     ·     The angle clocks lag by ½ T.  Reset, leakage and rails are in the netlist.',gray,11,'left')
line((4,55),(136,55),c='#becaca',w=1)
title(4,51,'02    Track, then extrapolate')
text(5,39,'± state',ha='left')
line((12,39),(15,39));sw(15,39,'TRACK',teal)
line((21,39),(49,39));dot(28,39);vc(28,39)
text(30,35.6,'220 pF',ha='left')
text(27,42,'H',teal,12,b=True)
amp(49,39,'+','−')
line((49,35),(45,35),(45,27));dot(45,35)
resistor(45,65,27,'2 kΩ');line((65,27),(65,37));line((60,37),(69,37))
dot(65,37);text(70,37,'2H + d',ha='left',b=True)
resistor(24,45,27,'2 kΩ');text(23,27,'−d',ha='right')
line((40,39),(40,46));dot(40,39);resistor(40,65,46,'R');line((65,46),(65,37))
line((28,39),(28,46));resistor(11,28,46,'R');line((11,46),(9,46),(9,44));ground(9,44)
text(4,21,'A half-width dummy gate at H opposes the track-switch charge.',gray,10,'left')
text(4,17,'d is the signed local derivative. The held state is sensed at H.',gray,10,'left')
title(83,45,'Current balance at H')
text(83,39,'I = (2H + d − H) / R − H / R',ink,13,'left')
text(83,34,'   = d / R',teal,15,'left',True)
text(83,28,'The hold capacitor supplies the ramp.',gray,11,'left')
text(83,24,'R sets its slope. The read window sets its phase.',gray,11,'left')
text(83,18,'Differential output   →   lead   →   two RC poles',teal,11,'left',True)
line((4,13),(136,13),c='#becaca',w=1)
text(4,8,'OPA828   /   ±15 V     •     Complementary MOS gates   /   ±5 V     •     Each output pole   /   1 kΩ × 30 pF',ink,12,'left',True)
text(4,4,'Functional schematic. The LTspice decks include four integrator amplifiers, four current pumps and ideal interface buffers.',gray,10,'left')
fig.savefig(HERE/'switchgear.png',dpi=145)
