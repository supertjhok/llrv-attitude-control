from refine import *
from itertools import product
from cell import size
final=replace(start,early=.11,wide=2,bank=146,trim=None)
def coupling(bank):
    return np.sign(bank)*1e6*size(cfg.tap)/(cfg.cf*(abs(bank)+2))
def pick(ppm):
    if abs(ppm)<coupling(511)/2:return 0
    return int((1 if ppm>=0 else -1)*np.clip(round(1e6*size(cfg.tap)/(cfg.cf*max(abs(ppm),1e-6))-2),14,511))
def pair_deck(d=final,corner='tt',v=1.8,temp=27,par='base'):
    a=d.apply(convert(pair(replace(cfg,early=d.early)),corner,v,temp,par))
    a.insert(a.index('.control'),'.option sparse')
    j=next(i for i,l in enumerate(a) if l.startswith('tran '))
    a[j]='tran 5n 121.2u 0 5n'
    return a
def portable(a,name):
    (ROOT/name).write_text('\n'.join(a).replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))
def native():
    a=final.apply(convert(replace(cfg,early=final.early).deck(p=1024)))
    j=next(i for i,l in enumerate(a) if l.startswith('.pnoise'))
    a[j]=a[j].replace('lin 1 40000.0 40000.0','dec 2 1.96 196000')
    a.insert(a.index('run'),'set pnoise_separable')
    return a
def decks():
    portable(pair_deck(),'rev2.cir')
    portable(native(),'noise.cir')
if __name__=='__main__':
    decks()
    allp=list(product(('tt','ss','ff','sf','fs'),(1.62,1.8,1.98),(-40,27,125)))
    sweep('corners.csv',[('rev2',final,*p,par,1,500,'sparse') for par in ['base','all'] for p in allp]+
          [('rev2',final,c,1.8,27,'base',1,500,'sparse') for c in ('ll','lh','hl','hh')])
    sweep('draws.csv',[('rev2',final,'tt_mm',1.8,27,'base',i,500,'sparse') for i in range(301,365)])
