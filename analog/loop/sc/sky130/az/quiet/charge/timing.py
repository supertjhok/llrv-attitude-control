from probes400 import *
tests={f'{k}_{i}':replace(cases[k],early=i/100) for k in ('mix','short','mid','bank6') for i in (5,8)}
if __name__=='__main__':
    batch([(k,v,'pre',x,12,False) for k,v in tests.items() for x in (1,.2)],'advance.csv')
