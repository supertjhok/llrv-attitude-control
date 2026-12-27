from measure import *
if __name__=='__main__':
    jobs=[dict(point=p,mode='sparse',flip=True,linear=True) for p in (tt,cold,hot,('ss',1.62,-40,'all'))]
    jobs.extend([dict(linear=True,mode='sparse',wire=125),dict(linear=True,mode='sparse',steps=1000)])
    batch('macro.csv',jobs)
