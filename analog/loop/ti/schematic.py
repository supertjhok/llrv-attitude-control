"""Static vector circuit plus a self-contained, local speed selector."""
from var_spice import HERE, TUNED, net, table
import json
from html import escape

def deck(s):
    text=net(s,None,TUNED[s],limit=250,trip=.02,method='gear')
    if s<=100:text=text.replace('.options ','.options noopiter ')
    return text.replace('reltol=1e-6','reltol=1e-4').replace('../vendor/','vendor/').replace('.options ','.options threads=1 ')

def parts(s):
    vals={}
    for line in deck(s).splitlines():
        p=line.split()
        if p and p[0][-1].isdigit() and p[0].startswith(('X','Ri','Rf','Ci','Cf')):
            vals[p[0]]=p[-1]
    return vals

def fmt(x,key):
    if key.startswith('X'):return x.replace('OPAx','OPA')
    if x.endswith('p'):return x[:-1]+' pF'
    x=float(x)
    if key.startswith('R'): return f'{x/1e9:.5g} GΩ' if x>=1e9 else f'{x/1e3:.6g} kΩ'
    return f'{x*1e9:g} nF' if x>=1e-9 else f'{x*1e12:g} pF'

def schematic(s):
    vals=parts(s)
    ink,green,rust,blue='#183648','#00695d','#bb431d','#315aa0'
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 762" role="img" aria-label="Four inverting op amps in two rows. A10 and A5 produce rate. A15 and A1 integrate rate into attitude. All noninverting inputs are grounded.">','<rect width="1180" height="762" rx="14" fill="#fffef9"/>']
    def line(d,c=ink,w=2.2):
        out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
    def dot(x,y):
        out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{ink}"/>')
    def text(x,y,t,c=ink,size=16,align='middle',weight=500):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-family="Segoe UI,Arial,sans-serif" font-size="{size}" fill="{c}" font-weight="{weight}">{escape(t)}</text>')
    def element(x,y,b,key,c):
        mid=(x+b)//2
        if key[0]=='R':
            line(f'M{x} {y}H{mid-32}l4 -7 8 14 8 -14 8 14 8 -14 8 14 8 -14 8 14 4 -7H{b}',c)
        else:
            line(f'M{x} {y}H{mid-5}m0 -13v26M{mid+5} {y-13}v26m0 -13H{b}',c)
        text(mid,y-20,key+'   '+fmt(vals.pop(key),key),c,16,'middle',600)
    def stage(x,y,k,inv):
        # x is input, y is summing node height.
        n=x+180
        o=x+395
        element(x,y,n,'Ri'+k,ink)
        line(f'M{n} {y}h53M{n} {y}v-105M{o} {y+23}V{y-105}')
        dot(n,y)
        element(n,y-52,o,'Rf'+k,ink)
        dot(n,y-52)
        dot(o,y-52)
        element(n,y-105,o,'Cf'+k,green if inv else blue)
        if inv:
            line(f'M{x} {y}v-74M{n} {y-74}h-1',rust)
            element(x,y-74,n,'Ci'+k,rust)
            dot(n,y-74)
            dot(x,y)
        else:
            line(f'M{n} {y-105}v-48h88l36 -17M{n+126} {y-153}H{o}v48',blue)
            dot(n,y-105)
            dot(o,y-105)
            text(n+107,y-178,'RESET',blue,13,'middle',700)
        line(f'M{x+233} {y-30}l121 53 -121 53Z M{x+354} {y+23}H{o+24}')
        text(x+247,y+6,'−',ink,21)
        text(x+247,y+54,'+',ink,20)
        text(x+283,y+30,'A'+k,ink,19,'middle',700)
        text(x+289,y+98,fmt(vals.pop('X'+k),'X'+k),green,16,'middle',700)
        line(f'M{x+233} {y+46}h-27v22m-14 0h28m-23 6h18m-13 6h8')
        dot(o,y+23)
    text(35,38,'LLRV   /   PITCH COMPUTER',green,18,'start',700)
    text(1145,38,f'{s:,}×    ·    ±15 V    ·    25 °C',ink,18,'end',650)
    line('M35 55H1145M35 366H1145M35 680H1145','#cedad5',1.5)
    for i,(k,l,title,src,label) in enumerate([('10','5','01    RATE','CMD','A5'),('15','1','02    ATTITUDE','A5','A1')]):
        y=255+i*313
        text(35,y-162,title,green,19,'start',700)
        text(35,y-138,'1.6 × thrust' if not i else 'from row 01',ink,15,'start')
        text(28,y+6,src,green,17,'start',700)
        line(f'M75 {y}h30')
        stage(105,y,k,True)
        line(f'M524 {y+23}h30v-23h42')
        text(552,y+51,'A'+k,green,15)
        stage(596,y,l,False)
        line(f'M1015 {y+23}h30')
        text(1052,y+29,label,green,18,'start',700)
        text(1140,y+65,'rate = 0.5 A5' if not i else 'angle = π A1 / 3.6',ink,16,'end')
    text(35,712,'Input lead capacitors',rust,17,'start',700)
    text(255,712,'Feedback capacitors',green,17,'start',700)
    text(470,712,'Integration and reset',blue,17,'start',700)
    text(1145,712,'Both switches open for the run.',ink,16,'end')
    text(35,743,'Matching node labels connect across rows. Supply pins are omitted. Rate and angle feed the pilot and valve model.',ink,16,'start')
    assert not vals,vals
    return ''.join(out+['</svg>'])

def main():
    data={}
    summary=table('uncertainty.csv')
    for s in sorted(TUNED):
        row=next(t for t in summary if int(t['S'])==s)
        data[s]=dict(svg=schematic(s),deck=deck(s),stats=row)
    (HERE/'circuit.svg').write_text(data[200]['svg'],encoding='utf8')
    html=(HERE/'view.in').read_text(encoding='utf8').replace('RUN_DATA',json.dumps(data,ensure_ascii=False)).replace('INIT_SVG',data[200]['svg'])
    (HERE/'circuit.html').write_text(html,encoding='utf8')

if __name__=='__main__':main()
