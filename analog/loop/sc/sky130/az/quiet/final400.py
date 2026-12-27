from loads import *
FINAL=loads['cap10']
def orbit(p):
    tag=f'opt{p}'
    if not (ROOT/'runs'/tag/'orbit.npz').exists():
        sim(tag,lines(FINAL,p=p,m=6,steps=1),True)
    grid(tag)
    if p==5120:grid(tag,1)
def spectrum(m):
    sim(f'optM{m}',lines(FINAL,m=m))
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        tasks=[pool.submit(orbit,p) for p in [10240,5120,2560]]+[pool.submit(spectrum,m) for m in [26,16]]
        for x in tasks:x.result()
