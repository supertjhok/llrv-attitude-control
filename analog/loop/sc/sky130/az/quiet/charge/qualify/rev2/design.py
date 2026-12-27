"""Drive and transfer experiments for the 400 kHz SKY130 integrator."""
import sys,csv
from pathlib import Path
from dataclasses import dataclass,replace,asdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from screen import trial,bench,spice,cfg,convert,cap,width,pair,PDK,ThreadPoolExecutor,np,F
from chip import mos

groups={'packet':('Xswref','Xswsum','Xswsig','Xswdis'),'auto':('Xfix','Xlink','Xautoz','Xnull'),
        'tap':('Xsense','Xret'),'reset':('Xswinit','Xstart')}
@dataclass(frozen=True)
class Design:
    lvt:str=''
    load:float=10
    current:float=20
    early:float=.08
    trim:float | None=.82
    spacing:float=.025
    wide:float=1
    both:bool=False
    offset:float=0
    pfast:str=''
    bank:int=0    # Signed MIM count. With trim=None, zero grounds the return signal at VC.
    def apply(self,deck):
        lines=[]
        for line in deck:
            a=line.split()
            if line.startswith('Iref '):
                line=' '.join(a[:3])+f' {self.current:g}u'
                if self.offset or self.trim is None:
                    lines.extend([f'Vbackp backp vc {self.offset/2:.12g}',f'Vbackm backm vc {-self.offset/2:.12g}'])
            if line.startswith('Xswdis') and (self.offset or self.trim is None):
                a[3]='back'+a[0][-2]
                line=' '.join(a)
            if self.spacing!=.025 and line.startswith(('Vcl','Vnull','Vautoz')):
                # Keep the opening edges, lengthen the AZ period at fixed reconnect.
                delta=(.025-self.spacing)*(1 if line.startswith('Vcl') else 2)
                z=line.rsplit('{',2)
                val=float(z[1].split('*')[0])+delta
                line=z[0]+'{'+f'{val:.12g}*T-1n}} {{T}})'
            if line.startswith(('Xcaplp ','Xcaplm ')):
                line=cap(a[0][4:],*a[1:3],width(1000*self.load))
            if line.startswith('Xcapload'):
                line=(cap(a[0][4:],*a[1:3],cfg.tap,abs(self.bank) or 146) if self.trim is None else
                      cap(a[0][4:],*a[1:3],replace(cfg,trim=self.trim).width))
            if self.trim is None and self.bank<=0 and line.startswith('Xcappick'):
                a[1]='vc' if not self.bank else 'tap'+('m' if a[0].endswith('p') else 'p')
                line=' '.join(a)
            for group in self.lvt.split():
                if line.startswith(groups[group]):
                    use_p=self.both or bool(self.pfast and a[0].startswith(tuple(self.pfast.split())))
                    if self.wide!=1 or use_p:
                        kind=a[0][-1]
                        w=float(a[6][2:])*self.wide
                        length=.35 if kind=='p' and use_p else .15
                        line=mos(a[0][1:],kind,*a[1:4],w,length)
                    line=line.replace('__nfet_01v8 ','__nfet_01v8_lvt ')
                    if use_p:line=line.replace('__pfet_01v8 ','__pfet_01v8_lvt ')
            lines.append(line)
        return lines

def measure(job):
    name,d,c,v,t,par,seed,fine,mode=job
    result=trial((c,v,t,par,seed,fine,mode,d.early),d.apply)
    return dict(name=name,**asdict(d),**result)
def save(file,rows):
    with (ROOT/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
def sweep(file,jobs):
    with ThreadPoolExecutor(10) as pool:rows=list(pool.map(measure,jobs))
    save(file,rows)
    print(file,len(rows),'failed',sum(r['status']!='ok' for r in rows),flush=True)
    return rows

tt=('tt',1.8,27,'base')
cold=('ss',1.62,-40,'base')
hot=('fs',1.98,125,'all')
if __name__=='__main__':
    candidates={'packet':Design('packet'),'auto':Design('auto'),'main':Design('packet auto'),
                'all':Design('packet auto tap reset'),'path':Design('packet auto tap')}
    for name,load,current in [('light',6,20),('strong',10,30),('both',7,26)]:
        candidates[name]=Design('packet auto tap',load,current,.105)
    sweep('selection.csv',[(n,d,*p,1,400,'sparse') for n,d in candidates.items() for p in (cold,hot,tt)])
