"""Compare actual poly at the same codes, including the major carry."""
from probe4 import test,write,ThreadPoolExecutor
from spot import point
def paired(job):
    c,v,t,i,k=job
    a=point(job)
    b=test((*job,240,1.5))
    if a['status']!='ok' or b['status']!='ok':raise RuntimeError((a,b))
    return dict(corner=c,V=v,C=t,seed=i,code=k,old_uV=a['uV'],new_uV=b['uV'],
        old_uW=a['power_uW'],new_uW=b['power_uW'])
if __name__=='__main__':
    jobs=[(*p,k) for p in [('tt',1.8,27,1),('ss',1.62,-40,1),('fs',1.98,125,1)]
          for k in (0,511,512,683,725,1023)]
    jobs.extend(('tt_mm',1.8,27,i,k) for i in range(301,305) for k in (511,512))
    with ThreadPoolExecutor(3) as pool:write('transfer.csv',list(pool.map(paired,jobs)))
