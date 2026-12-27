from transient import *
if __name__=='__main__':
    with ThreadPoolExecutor(5) as p:
        groups=list(p.map(noise,[(s,mode,b*s*2000,seed,32) for b in [26,104] for seed in [401,433] for s in [200,500] for mode in ['tuned']]))
        if any(groups):save('wide.csv',[r for g in groups for r in g])
        assert all(groups)
