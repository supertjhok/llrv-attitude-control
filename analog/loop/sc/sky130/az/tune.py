"""Recenter the MIM trim for the settled common-mode voltage."""
from bench import *
def selected(s):
    return dict(design(s),comp={200:2.83,500:3.04}[s],seedcm=True)
def cases():
    for s in (200,500):
        for kw in [dict(pre=.2),dict(pre=.6),dict(pre=1),dict(level=0),dict(level=1),dict(level=-1),dict(vos=.001),dict(pre=.2,fine=True),dict(pre=.6,fine=True),dict(pre=1,fine=True)]:
            yield s,'tuned',dict(cycles=32,comp=selected(s)['comp'],seedcm=not kw.get('fine'),**kw)
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        save('tuned.csv',list(pool.map(single,cases())))
