from bench4 import *
def trials():
    main=[dict(label='r4',point=p,brief=False) for p in (tt,cold,hot,('ss',1.62,-40,'all'))]
    mm=('tt_mm',1.8,27,'base')
    main+=[dict(label='warm',initial=i,point=p,seed=302 if p==mm else 1,clocks=3)
           for p in (mm,cold,hot) for i in (-.18,.18)]
    main+=[dict(label='op',point=mm,seed=302,init=False,clocks=3)]
    main+=[dict(label='train',point=mm,seed=302)]
    return [dict(job,boost=4,delay=4) for job in main]
if __name__=='__main__':batch4('final4.csv',trials(),8)
