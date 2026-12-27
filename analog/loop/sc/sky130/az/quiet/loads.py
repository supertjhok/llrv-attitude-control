from extra import *
loads={'cap'+str(l):dict(options['wide'],load=l,comp=2.80) for l in (10,14,20,28)}
def sweep(k):
    prepare((k,loads[k],1280))
    if (ROOT/'runs'/k/'orbit.npz').exists():grid(k)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        work=[pool.submit(sweep,k) for k in loads]
        batch([(k,v,kind,x,12) for k,v in loads.items() for kind,x in [('pre',1),('pre',.2),('level',1)]],'loads.csv',4)
        for t in work:t.result()
