from designs import *
from probes400 import batch
if __name__=='__main__':
    jobs=[(k,v,kind,x,32,False) for k,v in designs.items() for kind,x in [('pre',1),('pre',.2),('pre',.6),('level',1),('level',-1),('level',0),('vos',.001)]]
    batch(jobs,'holds.csv')
