from screen import *
from concurrent.futures import ProcessPoolExecutor
def check(job):
    if (ROOT/'runs'/job[0]/f'bdf{job[1] if len(job)>1 else 2}_4.npz').exists():return
    try:grid(*job)
    except Exception as exc:print(job,'FAIL',exc,flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(check,[(n,) for n in [*choices,'base2560','base5120','base10240']]+[('base5120',1)]))
