from designs import *
from probes400 import batch
tests={'ref':base,'retime':replace(base,early=.08),'shortR':designs['shortR'],'mixR':designs['mixR'],'bank6R':designs['bank6R']}
if __name__=='__main__':
    batch([(name,v,a,1,9,steps) for steps in (1000,2000) for name,v in tests.items() for a in ['pre','level']],'settling.csv')
