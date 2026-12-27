from bench4 import *
if __name__=='__main__':
    p=('tt_mm',1.8,27,'base')
    jobs=[dict(label='direct' if m else 'automatic',seed=302,point=p,init=m) for m in (True,False)]
    jobs+= [dict(label='memory',seed=302,point=p,initial=v,clocks=4) for v in (-.18,.18)]
    jobs+= [dict(label='long',seed=302,point=p,delay=2,clocks=4)]
    jobs+= [dict(label='trim',seed=i,point=p,amp=.6,holdlevel=.7,code=Code(b,d)) for i,b,d in [(301,204,440),(302,201,725)]]
    batch4('reset.csv',jobs,7)
