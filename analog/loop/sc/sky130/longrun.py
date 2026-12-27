from pair import *
def long(job):
    s,sz=job
    p=probe(dict(selected(s),cycles=sz))
    q,y=p['q'],p['y']
    i=np.arange(1,len(q)+1)
    return [dict(S=s,k=k,q=q[k-1],q_error=q[k-1]-k/2000,y=y[k-1],
                 y_error=y[k-1]-k*(k+1)/8e6,qcm=p['qcm'][k-1],ycm=p['ycm'][k-1],
                 power_uW=p['power']) for k in i]
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        write('extended.csv',[r for runs in pool.map(long,[(200,256),(500,256)]) for r in runs])
