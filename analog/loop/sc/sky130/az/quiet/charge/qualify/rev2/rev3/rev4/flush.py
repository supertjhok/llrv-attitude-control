from bench4 import *
if __name__=='__main__':
    jobs=[dict(label='w'+str(w),initial=i,seed=302,point=p,boost=w,delay=n,linear=True,clocks=2)
          for p in [('tt_mm',1.8,27,'base'),cold] for w,n in [(0,16),(4,4),(16,4),(16,12)] for i in (-.18,.18)]
    batch4('flush.csv',jobs,6)
