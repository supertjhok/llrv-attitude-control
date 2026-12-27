from designs import *
from probes400 import batch
if __name__=='__main__':
    jobs=[(k,designs[k],a,b,32,True) for k in ('shortR','mixR','bank6R') for a,b in [('pre',1),('pre',.2),('level',1)]]
    jobs += [(k,designs[k],'pre',v,96,False) for k in ('shortR','mixR') for v in (.2,1)]
    batch(jobs,'sensitivity.csv')
