from select400 import *
from concurrent.futures import ProcessPoolExecutor
variants={'cap5':dict(options['wide'],load=5),'area':dict(options['wide'],pair=64),'large':dict(options['wide'],pair=64,load=5),'cap7':dict(options['wide'],load=7)}
def candidate(k):
    cfg=variants[k]
    prepare((k,cfg,1280))
    if (ROOT/'runs'/k/'orbit.npz').exists():grid(k)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        work=[pool.submit(candidate,k) for k in variants]
        batch([(k,v,'pre',x,12) for k,v in variants.items() for x in (1,.2)],'extra.csv',3)
        for t in work:t.result()
