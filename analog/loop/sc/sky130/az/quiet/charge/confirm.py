from designs import *
from events import events
def check(k):
    analyze(k,designs[k],10240,4)
    events(k,path(k,5120))
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(check,['mixR','shortR']))
