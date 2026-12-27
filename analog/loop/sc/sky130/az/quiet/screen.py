from timegrid import *
choices={'az44':dict(cz=44),'load2':dict(load=2),'switch':dict(sw=1.65),'pair':dict(pair=64),
         'both':dict(cz=44,sw=1.65),'combined':dict(cz=44,sw=1.65,load=2),
         'wide':dict(cz=56,sw=2.2,load=3)}
def prepare(job):
    tag,cfg,p=job
    try:
        sim(tag,lines(cfg,p=p,m=6,steps=1),True)
    except Exception as e: print(tag,'FAIL',str(e)[-420:],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(prepare,[('base'+str(p),BASE,p) for p in (2560,5120,10240)]+[(k,v,1280) for k,v in choices.items()]))
