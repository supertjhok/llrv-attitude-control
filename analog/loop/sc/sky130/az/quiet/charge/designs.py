from study400 import *
# Advance the end of nulling by 0.08 T, giving 375 ns before the hold edge.
designs={k+'R':replace(cases[k],early=.08,seed=0) for k in ['short','mid','mix','bank6','tap','bank5']}
def prepare(k):
    try:orbit(k,designs[k],5120)
    except Exception as e:print(k,'FAIL',str(e)[-400:],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:list(pool.map(prepare,designs))
