from sweep_noise import *
from chain import portable
if __name__=='__main__':
    jobs=[(s,'tuned',m,n,4) for s in (200,500) for m,n in [(26,1024),(16,1024)]]
    batch(jobs,'refined.csv')
    for s in (200,500):
        path=HERE/f'runs/tuned_{s}_26_1024_4/test.cir'
        portable(f'noise_{s}.cir',path.read_text().split('\n'))
