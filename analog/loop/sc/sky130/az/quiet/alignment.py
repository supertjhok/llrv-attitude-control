from final400 import *
def aligned(job):
    tag,cfg=job
    sim(tag,lines(cfg,p=5000,m=6,steps=1),True)
    grid(tag)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(aligned,[('base5000',BASE),('opt5000',FINAL)]))
