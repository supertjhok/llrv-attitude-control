from charge400 import *
cand={k:replace(start[k],seed=int(start[k].tap==4),trim=val) for k,val in {
    'ref':2.80,'tap':2.70,'short':1.32,'short8':1.91,'bank5':1.87,'bank6':1.42,'mix':.96,'mid':1.36}.items()}
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        a=[r for r in pool.map(dc,cand.items()) if r]
    save('second.csv',a)
