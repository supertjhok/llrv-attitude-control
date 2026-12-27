from bench4 import *
def jobs():
    p=('tt_mm',1.8,27,'base')
    return [dict(label='equalized',seed=302,point=p,init=m,initial=i,clocks=3,boost=4,delay=4,sense=True)
           for m,i in [(True,0),(False,0),(True,-.18),(True,.18)]]
if __name__=='__main__':batch4('equal.csv',jobs(),4)
